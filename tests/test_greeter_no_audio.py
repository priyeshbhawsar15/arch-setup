"""Greeter audio guard lifecycle against a scratch systemd user-unit tree, never /etc."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[1]
DROPIN = '90-arch-setups-greeter-no-audio.conf'
UNITS = ('pipewire.socket', 'pipewire.service', 'pipewire-pulse.socket', 'pipewire-pulse.service', 'wireplumber.service')


class GreeterNoAudioTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='greeter-audio-')
        self.addCleanup(temp.cleanup)
        base = Path(temp.name)
        self.units = base / 'etc/systemd/user'
        self.units.mkdir(parents=True)
        self.bin = base / 'bin'
        self.bin.mkdir()
        for name in ('systemctl', 'sudo', 'pkexec'):
            stub = self.bin / name
            stub.write_text('#!/bin/sh\necho "$0 $*" >> "$STUB_LOG"\n' + ('exit 0\n' if name == 'systemctl' else 'exit 99\n'))
            stub.chmod(0o755)
        self.log = base / 'calls'
        self.env = dict(os.environ, HOME=str(base / 'home'), XDG_STATE_HOME=str(base / 'state'),
                        ARCH_SETUPS_AUTOMATED='1', ARCH_SETUPS_SYSTEMD_USER_DIR=str(self.units),
                        PATH=str(self.bin) + os.pathsep + os.environ['PATH'], STUB_LOG=str(self.log))
        self.guard = (REPO / 'audio/greeter-no-audio.conf').read_bytes()

    def run_installer(self, *args):
        return subprocess.run(['bash', str(REPO / 'install-greeter-no-audio.sh'), *args],
                              env=self.env, capture_output=True, text=True)

    def target(self, unit):
        return self.units / (unit + '.d') / DROPIN

    def test_guard_only_excludes_the_greeter_user(self):
        self.assertIn(b'\n[Unit]\nConditionUser=!greeter\n', self.guard)

    def test_install_is_complete_and_idempotent(self):
        result = self.run_installer()
        self.assertEqual(result.returncode, 0, result.stderr)
        for unit in UNITS:
            self.assertEqual(self.target(unit).read_bytes(), self.guard)
            self.assertEqual(self.target(unit).stat().st_mode & 0o777, 0o644)
        self.assertNotIn('sudo', self.log.read_text())
        again = self.run_installer()
        self.assertEqual(again.returncode, 0, again.stderr)
        self.assertIn('already installed', again.stdout)

    def test_unmanaged_dropin_is_never_replaced(self):
        foreign = self.target('wireplumber.service')
        foreign.parent.mkdir(parents=True)
        foreign.write_text('[Unit]\nDescription=mine\n')
        result = self.run_installer()
        self.assertEqual(result.returncode, 1)
        self.assertIn('Refusing', result.stderr)
        self.assertEqual(foreign.read_text(), '[Unit]\nDescription=mine\n')

    def test_disable_removes_only_managed_files(self):
        self.assertEqual(self.run_installer().returncode, 0)
        sibling = self.units / 'pipewire.service.d/50-local.conf'
        sibling.write_text('[Service]\nNice=-5\n')
        result = self.run_installer('--disable')
        self.assertEqual(result.returncode, 0, result.stderr)
        for unit in UNITS:
            self.assertFalse(self.target(unit).exists())
        self.assertEqual(sibling.read_text(), '[Service]\nNice=-5\n')
        self.assertFalse((self.units / 'wireplumber.service.d').exists())
        status = self.run_installer('--status')
        self.assertEqual(status.stdout.count('absent'), len(UNITS))


if __name__ == '__main__':
    unittest.main()
