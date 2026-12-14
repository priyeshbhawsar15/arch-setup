"""Wallpaper Controller and Lock Screen Explorer hand the wallpaper to OWE."""
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SOURCES = json.loads((ROOT / 'config/plugin-sources.json').read_text())


class WallpaperController(unittest.TestCase):
    def test_pinned_to_wallpaper_first_apply(self):
        self.assertEqual(SOURCES['install-wallpaper-controller.sh']['pin'], '73f9f92e6c58501df67bbe743901ddb56adad4b5')

    def test_no_wallpaper_engine_renderer(self):
        for name in ('install-wallpaper-controller.sh', 'hypr/scripts/monitor-mode-toggle.sh'):
            self.assertNotIn('linux-wallpaperengine', (ROOT / name).read_text(), name)

    def test_installs_ffmpeg_for_video_posters(self):
        self.assertIn('install_dependency ffmpeg ffmpeg repo', (ROOT / 'install-wallpaper-controller.sh').read_text())

    def test_seed_has_no_renderer_settings(self):
        seed = json.loads((ROOT / 'omarchy/wallpaper-controller.json').read_text())
        self.assertNotIn('spanGroups', seed)
        self.assertNotIn('renderer', seed)


class LockExplorer(unittest.TestCase):
    TEXT = (ROOT / 'install-lock-explorer.sh').read_text()

    def test_pinned_to_disabled_sides(self):
        self.assertEqual(SOURCES['install-lock-explorer.sh']['pin'], '5adf1b2466ab81ec7226bcce28f3800ec41eee29')
        self.assertIn('plugin_commit="5adf1b2466ab81ec7226bcce28f3800ec41eee29"', self.TEXT)

    def test_ensures_lock_feed_module(self):
        self.assertRegex(self.TEXT, r'pacman -Q owe-lockfeed[^\n]*\|\|[^\n]*omarchy pkg add owe-lockfeed')

    def test_configure_clears_old_lock_video(self):
        script = self.TEXT.split('configure_plugin() {', 1)[1].split("python3 - <<'PY'\n", 1)[1].split('\nPY\n', 1)[0]
        with tempfile.TemporaryDirectory() as tmp:
            shell = Path(tmp) / 'shell.json'
            shell.write_text(json.dumps({'plugins': [{'id': 'io.github.sirjul1337.lock-explorer',
                                                      'video': '/old/lock.mp4', 'design': 'keep'}]}))
            env = dict(os.environ, MANAGED_CONFIG_HELPER=str(ROOT / 'config/managed-config.py'), SHELL_CONFIG=str(shell),
                       PLUGIN_ID='io.github.sirjul1337.lock-explorer',
                       MONITOR_ROLES=json.dumps({'main': 'DP-6', 'side_left': 'DP-5', 'side_right': 'DP-4'}),
                       MONITOR_POLICY=(ROOT / 'monitor-layout.json').read_text())
            subprocess.run(['python3', '-B', '-c', script], env=env, check=True)
            entry = json.loads(shell.read_text())['plugins'][0]
        self.assertNotIn('video', entry)
        self.assertEqual(entry['design'], 'keep')
        self.assertEqual(entry['wallpaperSpanGroups'], [['DP-5', 'DP-4']])
        # The Lenovos drop their link after DPMS off and come back lit, so they
        # are disabled as outputs once the main is dark, not powered via DPMS.
        self.assertEqual(entry['phasedPower']['disableMonitors'], ['DP-5', 'DP-4'])
        self.assertEqual(entry['phasedPower']['keepLinkMonitors'], [])

    def test_current_check_requires_no_lock_video(self):
        check = self.TEXT.split('managed_config_is_current() {', 1)[1].split('\n}\n', 1)[0]
        self.assertIn('(has("video") | not)', check)
        self.assertIn('.phasedPower.keepLinkMonitors == [$policy.lockKeepLink[]? | $roles[.]]', check)
        self.assertIn('.phasedPower.disableMonitors == [$policy.lockDisable[]? | $roles[.]]', check)


    def run_stale_journal_cleanup(self, state_home, journal):
        body = self.TEXT.split('clear_stale_hardware_wake() {', 1)[1].split('\n}\n', 1)[0]
        script = ('source "$1/lib.sh"\npower_state_dir="$2/omarchy/lock-explorer-power"\n'
                  'clear_stale_hardware_wake() {' + body + '\n}\nclear_stale_hardware_wake\n')
        directory = Path(state_home) / 'omarchy/lock-explorer-power'
        directory.mkdir(parents=True)
        if journal is not None:
            (directory / 'power.json').write_text(journal)
        env = dict(os.environ, XDG_STATE_HOME=state_home)
        subprocess.run(['bash', '-c', script, 'bash', str(ROOT), state_home], env=env, check=True,
                       capture_output=True)
        return directory, Path(state_home) / 'arch-setups/backups'

    def test_stale_hardware_wake_journal_is_backed_up_and_removed(self):
        # DDC power-off is managed off, so a journal is left over from an older
        # configuration; every wake retried DDC on the Lenovos and failed.
        with tempfile.TemporaryDirectory() as tmp:
            directory, backups = self.run_stale_journal_cleanup(tmp, '{"DP-5": "19", "DP-4": "18"}')
            self.assertFalse((directory / 'power.json').exists())
            saved = list(backups.rglob('power.json'))
            self.assertEqual(len(saved), 1)
            self.assertEqual(json.loads(saved[0].read_text()), {'DP-5': '19', 'DP-4': '18'})

    def test_no_journal_means_no_backup(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, backups = self.run_stale_journal_cleanup(tmp, None)
            self.assertFalse(backups.exists())

    def test_stale_journal_is_cleared_before_the_already_installed_check(self):
        main = self.TEXT.split('\nrequire_unlocked\ncheckout_changed=false', 1)[1]
        self.assertLess(main.index('\nclear_stale_hardware_wake\n'), main.index('already installed'))


if __name__ == '__main__':
    unittest.main()
