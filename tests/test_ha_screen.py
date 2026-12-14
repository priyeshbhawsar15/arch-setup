"""ha-screen modes and their installer against stub shell/session commands, never a live lock."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]

OMARCHY_SHELL = r'''#!/bin/bash
printf 'omarchy-shell %s\n' "$*" >> "$CALLS"
[[ -n ${OMARCHY_PATH:-} ]] || { echo "OMARCHY_PATH is not set" >&2; exit 1; }
# Like Qt: without a UTF-8 locale, a warning lands on stdout before the reply.
locale="${LC_ALL:-${LC_CTYPE:-${LANG:-}}}"
if [[ ! $locale =~ [Uu][Tt][Ff]-?8 || -n ${NOISY:-} ]]; then
  printf '\e[33m  WARN\e[0m: Detected locale "C" with character encoding "ANSI_X3.4-1968", which is not UTF-8.\n'
  printf 'Qt depends on a UTF-8 locale, and has switched to "C.UTF-8" instead.\n'
fi
case "$1 $2" in
  "lock status") printf '{"requested":%s}\n' "$(cat "$STATE")" ;;
  "lock setPowerMode")
    if [[ -n ${OLD_PLUGIN:-} ]]; then echo "Function not found." >&2; exit 1; fi
    [[ "$(cat "$STATE")" == true ]] && echo ok || echo not-locked ;;
  *) exit 1 ;;
esac
'''
OMARCHY = r'''#!/bin/bash
printf 'omarchy %s\n' "$*" >> "$CALLS"
[[ "$*" == "system lock" && -z ${LOCK_FAILS:-} ]] && echo true > "$STATE"
exit 0
'''
SYSTEMCTL = r'''#!/bin/bash
[[ "$*" == "--user show-environment" ]] || exit 1
printf 'HYPRLAND_INSTANCE_SIGNATURE=from-session\nOMARCHY_PATH=/usr/share/omarchy\nWAYLAND_DISPLAY=wayland-1\n'
[[ -z ${SESSION_LANG-en_US.UTF-8} ]] || printf 'LANG=%s\n' "${SESSION_LANG-en_US.UTF-8}"
'''


class HaScreenTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='ha-screen-')
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.bin = self.base / 'bin'
        self.bin.mkdir()
        for name, body in (('omarchy-shell', OMARCHY_SHELL), ('omarchy', OMARCHY), ('systemctl', SYSTEMCTL)):
            (self.bin / name).write_text(body)
            (self.bin / name).chmod(0o755)
        self.calls = self.base / 'calls'
        self.state = self.base / 'locked'
        self.state.write_text('false\n')
        self.runtime = self.base / 'runtime'
        self.runtime.mkdir()
        self.env = {k: v for k, v in os.environ.items()
                    if k not in ('HYPRLAND_INSTANCE_SIGNATURE', 'OMARCHY_PATH', 'WAYLAND_DISPLAY')
                    and k != 'LANG' and not k.startswith('LC_')}
        self.env.update(PATH=str(self.bin) + os.pathsep + '/usr/bin:/bin', CALLS=str(self.calls),
                        STATE=str(self.state), XDG_RUNTIME_DIR=str(self.runtime))

    def run_screen(self, *args, program=ROOT / 'home-assistant/ha-screen', **extra):
        return subprocess.run([str(program), *args], env=dict(self.env, **extra), capture_output=True, text=True)

    def called(self):
        return self.calls.read_text().splitlines() if self.calls.exists() else []

    def test_lock_from_unlocked_uses_the_normal_lock_only(self):
        result = self.run_screen('lock')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('omarchy system lock', self.called())
        self.assertFalse(any('setPowerMode' in call for call in self.called()))
        self.assertIn('locked (lock)', result.stdout)

    def test_lock_when_locked_switches_back_to_normal(self):
        self.state.write_text('true\n')
        result = self.run_screen('lock')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn('omarchy system lock', self.called())
        self.assertIn('omarchy-shell lock setPowerMode normal', self.called())

    def test_off_locks_first_then_turns_every_monitor_off(self):
        result = self.run_screen('off')
        self.assertEqual(result.returncode, 0, result.stderr)
        calls = self.called()
        self.assertLess(calls.index('omarchy system lock'), calls.index('omarchy-shell lock setPowerMode off'))

    def test_sides_alias_keeps_the_side_monitors_awake(self):
        self.state.write_text('true\n')
        alias = self.base / 'ha-screen-sides'
        alias.symlink_to(ROOT / 'home-assistant/ha-screen')
        result = self.run_screen(program=alias)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('omarchy-shell lock setPowerMode sides-awake', self.called())
        self.assertIn('already locked; switched to sides', result.stdout)

    def test_ssh_session_imports_the_desktop_environment(self):
        # The stub omarchy-shell refuses to answer without OMARCHY_PATH.
        result = self.run_screen('off')
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_old_lock_explorer_reports_the_installer_to_rerun(self):
        result = self.run_screen('off', OLD_PLUGIN='1')
        self.assertEqual(result.returncode, 1)
        self.assertIn('install-lock-explorer.sh', result.stderr)

    def test_failed_lock_is_reported_without_setting_a_mode(self):
        result = self.run_screen('sides', LOCK_FAILS='1')
        self.assertEqual(result.returncode, 1)
        self.assertIn('did not lock', result.stderr)
        self.assertFalse(any('setPowerMode' in call for call in self.called()))

    def test_ssh_without_a_locale_takes_the_desktop_locale(self):
        # Home Assistant's SSH login sets no LANG; Qt's warning would precede
        # the JSON and the reply, so the lock looked missing and the mode unset.
        result = self.run_screen('off')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('omarchy-shell lock setPowerMode off', self.called())
        self.assertIn('locked (off)', result.stdout)

    def test_ssh_with_a_locked_screen_switches_mode_without_relocking(self):
        self.state.write_text('true\n')
        result = self.run_screen('sides')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn('omarchy system lock', self.called())
        self.assertIn('already locked; switched to sides', result.stdout)

    def test_session_without_a_locale_falls_back_to_c_utf8(self):
        result = self.run_screen('off', SESSION_LANG='')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('omarchy-shell lock setPowerMode off', self.called())

    def test_non_utf8_caller_locale_is_replaced(self):
        result = self.run_screen('off', LANG='C')
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_warning_lines_before_a_reply_are_ignored(self):
        self.state.write_text('true\n')
        result = self.run_screen('off', LANG='en_US.UTF-8', NOISY='1')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('already locked; switched to off', result.stdout)

    def test_unknown_mode_is_a_usage_error(self):
        result = self.run_screen('dim')
        self.assertEqual(result.returncode, 2)
        self.assertEqual(self.called(), [])


class HaScreenInstallerTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='ha-screen-install-')
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.repo = self.base / 'repo'
        (self.repo / 'home-assistant').mkdir(parents=True)
        for name in ('install-ha-screen-control.sh', 'lib.sh', 'home-assistant/ha-screen'):
            shutil.copy2(ROOT / name, self.repo / name)
        self.home = self.base / 'home'
        self.home.mkdir()
        self.bin = self.home / '.local/bin'
        self.env = dict(os.environ, HOME=str(self.home), XDG_STATE_HOME=str(self.home / 'state'),
                        ARCH_SETUPS_AUTOMATED='1')

    def install(self, *args):
        return subprocess.run(['bash', str(self.repo / 'install-ha-screen-control.sh'), *args],
                              env=self.env, capture_output=True, text=True)

    def test_install_is_idempotent_and_remove_cleans_up(self):
        result = self.install()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(os.access(self.bin / 'ha-screen', os.X_OK))
        for name in ('ha-screen-lock', 'ha-screen-off', 'ha-screen-sides'):
            self.assertEqual(os.readlink(self.bin / name), 'ha-screen')
        again = self.install()
        self.assertEqual(again.returncode, 0, again.stderr)
        self.assertIn('already installed', again.stdout)
        removed = self.install('--remove')
        self.assertEqual(removed.returncode, 0, removed.stderr)
        self.assertEqual(list(self.bin.iterdir()), [])
        self.assertTrue(list((self.home / 'state/arch-setups/backups').iterdir()))

    def test_unmanaged_command_is_never_replaced_or_removed(self):
        self.bin.mkdir(parents=True)
        (self.bin / 'ha-screen-off').write_text('#!/bin/bash\necho mine\n')
        result = self.install()
        self.assertEqual(result.returncode, 1)
        self.assertFalse((self.bin / 'ha-screen').exists())
        self.install('--remove')
        self.assertEqual((self.bin / 'ha-screen-off').read_text(), '#!/bin/bash\necho mine\n')

    def test_changed_script_is_backed_up_and_replaced(self):
        self.install()
        (self.repo / 'home-assistant/ha-screen').write_text((ROOT / 'home-assistant/ha-screen').read_text() + '# newer\n')
        result = self.install()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((self.bin / 'ha-screen').read_text().endswith('# newer\n'))
        self.assertTrue(list((self.home / 'state/arch-setups/backups').iterdir()))


if __name__ == '__main__':
    unittest.main()
