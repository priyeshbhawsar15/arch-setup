"""owe-span: the OWE fork package, its installer, and the managed OWE config."""
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / 'owe/owe-config.py'
INSTALLER = ROOT / 'install-owe-span.sh'
PKGBUILD = ROOT / 'packaging/owe-span/PKGBUILD'
DESK_GROUPS = ('groups = [["Lenovo Group Limited LEN S22e-19 0x01010101", '
               '"Lenovo Group Limited LEN S22e-19 0x59333830"]]')


def pkgbuild_value(name):
    match = re.search(r'^' + name + r'=(\S+)$', PKGBUILD.read_text(), re.M)
    return match.group(1).strip('"\'') if match else None


class OweConfigTool(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.config = Path(tmp.name) / 'owe/config.toml'

    def tool(self, *args, layout=ROOT / 'monitor-layout.json'):
        return subprocess.run(['python3', str(TOOL), '--layout', str(layout), '--config', str(self.config), *args],
                              capture_output=True, text=True)

    def test_config_write_desk(self):
        self.assertEqual(self.tool('--write').returncode, 0)
        text = self.config.read_text()
        self.assertIn('[span]\n', text)
        self.assertIn(DESK_GROUPS + '\n', text)
        self.assertRegex(text, r'\[render\]\n(#[^\n]*\n)?audio = false\n')

    def test_config_preserves_other_keys(self):
        self.config.parent.mkdir(parents=True)
        self.config.write_text('# mine\n[pause]\nfullscreen = false\n\n[render]\nfade_ms = 100\naudio = true\n')
        self.assertEqual(self.tool('--write').returncode, 0)
        text = self.config.read_text()
        self.assertIn('# mine\n[pause]\nfullscreen = false\n', text)
        self.assertIn('fade_ms = 100\n', text)
        self.assertIn('audio = false\n', text)
        self.assertNotIn('audio = true', text)
        self.assertEqual(text.count('[render]'), 1)

    def test_config_idempotent(self):
        self.assertEqual(self.tool('--check').returncode, 1)
        self.tool('--write')
        first = self.config.read_text()
        self.assertEqual(self.tool('--check').returncode, 0)
        self.tool('--write')
        self.assertEqual(self.config.read_text(), first)

    def test_config_laptop_empty_groups(self):
        self.assertEqual(self.tool('--write', layout=ROOT / 'profiles/laptop.json').returncode, 0)
        self.assertIn('groups = []\n', self.config.read_text())

    def test_clear_removes_only_managed(self):
        self.config.parent.mkdir(parents=True)
        original = '# mine\n[render]\nfade_ms = 100\n'
        self.config.write_text(original)
        self.tool('--write')
        self.assertEqual(self.tool('--clear').returncode, 0)
        self.assertEqual(self.config.read_text(), original)


class Registration(unittest.TestCase):
    def test_installer_registered(self):
        text = (ROOT / 'install-all.sh').read_text()
        names = re.findall(r'^\s+(install-[\w-]+\.sh)$', text.split('installers=(')[1].split(')')[0], re.M)
        self.assertLess(names.index('install-owe-span.sh'), names.index('install-wallpaper-controller.sh'))
        self.assertIn('install-owe-span.sh', json.loads((ROOT / 'config/features.json').read_text()))

    def test_pinned_to_background_level_resuspend(self):
        # 51b1f53 re-suspends a restarted shell's background (so a spanned still
        # is not covered by its per-monitor crop) and only for the shell's
        # Background-level layer, so owed no longer blocks on extra shell calls.
        self.assertEqual(pkgbuild_value('_commit'), '51b1f535bf6414d667c19475a6055111c33454fb')
        self.assertTrue(pkgbuild_value('pkgver').endswith('.g' + pkgbuild_value('_commit')[:7]))

    def test_pkgbuild_pin_matches_sources(self):
        source = json.loads((ROOT / 'config/plugin-sources.json').read_text())['install-owe-span.sh']
        self.assertEqual(pkgbuild_value('_commit'), source['pin'])
        self.assertIn(source['source'].removesuffix('.git'), PKGBUILD.read_text())
        self.assertIn('pin="' + source['pin'] + '"', INSTALLER.read_text())
        text = PKGBUILD.read_text()
        self.assertIn('provides=("owe=', text)
        self.assertIn('conflicts=(owe)', text)
        self.assertIn('meson test', text)


class Installer(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix='owe-span-')
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        self.bin = base / 'bin'
        self.bin.mkdir()
        self.log = base / 'calls'
        self.installed = base / 'installed'
        version = pkgbuild_value('pkgver') + '-' + pkgbuild_value('pkgrel')
        self.version = version
        stubs = {
            'pacman': 'if [ "$1" = -Q ] && [ "$2" = owe-span ]; then [ -f "$INSTALLED" ] && echo "owe-span $(cat "$INSTALLED")" && exit 0; exit 1; fi\n'
                      'case " $* " in *" -U "*) echo "$PKGVER" > "$INSTALLED";; *" -S "*) rm -f "$INSTALLED";; esac\nexit 0\n',
            'makepkg': 'mkdir -p "$PWD" && touch "$PWD/owe-span-$PKGVER-x86_64.pkg.tar.zst"\nexit 0\n',
            'omarchy': 'exit 0\n', 'owe': 'exit 0\n', 'systemctl': 'exit 0\n',
            'sudo': '"$@"\n', 'pkexec': '"$@"\n',
        }
        for name, body in stubs.items():
            stub = self.bin / name
            stub.write_text('#!/bin/bash\necho "' + name + ' $*" >> "$STUB_LOG"\n' + body)
            stub.chmod(0o755)
        self.config = base / 'config/owe/config.toml'
        self.env = dict(os.environ, HOME=str(base / 'home'), XDG_CONFIG_HOME=str(base / 'config'),
                        XDG_CACHE_HOME=str(base / 'cache'), XDG_STATE_HOME=str(base / 'state'),
                        ARCH_SETUPS_AUTOMATED='1', ARCH_SETUPS_MONITOR_LAYOUT=str(ROOT / 'monitor-layout.json'),
                        PATH=str(self.bin) + os.pathsep + os.environ['PATH'], STUB_LOG=str(self.log),
                        INSTALLED=str(self.installed), PKGVER=version)

    def run_installer(self, *args):
        return subprocess.run(['bash', str(INSTALLER), *args], env=self.env, capture_output=True, text=True)

    def calls(self):
        return self.log.read_text().splitlines() if self.log.exists() else []

    def test_install_builds_swaps_and_writes_config(self):
        result = self.run_installer()
        self.assertEqual(result.returncode, 0, result.stderr)
        calls = self.calls()
        self.assertTrue(any(c.startswith('makepkg') for c in calls), calls)
        swap = [c for c in calls if c.startswith('pacman') and ' -U ' in c + ' ']
        self.assertEqual(len(swap), 1, calls)
        self.assertIn('--ask 4', swap[0])
        self.assertIn(DESK_GROUPS, self.config.read_text())
        self.assertTrue(any(c == 'owe reload-config' for c in calls), calls)

    def test_already_installed(self):
        self.run_installer()
        self.log.unlink()
        again = self.run_installer()
        self.assertEqual(again.returncode, 0, again.stderr)
        self.assertIn('already installed', again.stdout)
        self.assertFalse(any(c.startswith('makepkg') for c in self.calls()))

    def test_disable_returns_to_stock(self):
        self.run_installer()
        result = self.run_installer('--disable')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn('[span]', self.config.read_text())
        restore = [c for c in self.calls() if c.startswith('pacman') and ' -S ' in c + ' ']
        self.assertTrue(restore and '--ask 4' in restore[-1] and restore[-1].endswith(' owe'), self.calls())

    def test_remove_backs_up_config(self):
        self.run_installer()
        result = self.run_installer('--remove')
        self.assertEqual(result.returncode, 0, result.stderr)
        backups = list((Path(self.env['XDG_STATE_HOME']) / 'arch-setups/backups').glob('owe-span-remove-*'))
        self.assertEqual(len(backups), 1)
        self.assertTrue(any(p.name == 'config.toml' for p in backups[0].rglob('*')))


class Doctor(unittest.TestCase):
    def doctor(self, pacman_body, config_text=None):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            stub = home / 'bin/pacman'
            stub.parent.mkdir()
            stub.write_text('#!/bin/bash\n' + pacman_body)
            stub.chmod(0o755)
            if config_text is not None:
                (home / '.config/owe').mkdir(parents=True)
                (home / '.config/owe/config.toml').write_text(config_text)
            profile = home / 'features.json'
            profile.write_text(json.dumps({'schemaVersion': 1, 'enabledInstallers': ['install-owe-span.sh'],
                                           'disabledInstallers': []}))
            result = subprocess.run(['python3', str(ROOT / 'config/doctor.py'), '--json'], capture_output=True, text=True,
                                    env={**os.environ, 'HOME': tmp, 'XDG_STATE_HOME': str(home / 'state'),
                                         'XDG_CONFIG_HOME': str(home / '.config'), 'ARCH_SETUPS_PROFILE': str(profile),
                                         'PATH': str(stub.parent) + os.pathsep + os.environ['PATH']})
            rows = {row['name']: row for row in json.loads(result.stdout)['checks']}
            return rows

    def test_missing_package_is_an_error(self):
        rows = self.doctor('exit 1\n')
        self.assertEqual(rows['package:owe-span']['status'], 'error')

    def test_current_package_and_config_are_ok(self):
        version = pkgbuild_value('pkgver') + '-' + pkgbuild_value('pkgrel')
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp) / 'config.toml'
            subprocess.run(['python3', str(TOOL), '--layout', str(ROOT / 'monitor-layout.json'),
                            '--config', str(config), '--write'], check=True)
            text = config.read_text()
        rows = self.doctor('[ "$2" = owe-span ] && echo "owe-span ' + version + '" && exit 0\nexit 1\n', text)
        self.assertEqual(rows['package:owe-span']['status'], 'ok', rows['package:owe-span'])
        self.assertEqual(rows['config:owe-span']['status'], 'ok', rows['config:owe-span'])


if __name__ == '__main__':
    unittest.main()
