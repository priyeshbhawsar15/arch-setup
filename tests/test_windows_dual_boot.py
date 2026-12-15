"""Windows dual-boot mirror and installer against scratch ESPs and stubs, never the real ESP or NVRAM."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[1]
HELPER = REPO / 'dual-boot/windows-boot-mirror'
WIN_UUID = 'be46d495-a93c-4195-aa69-71b16dd9a931'
LINUX_UUID = '7f10a7a9-1a97-495f-8957-411bde679f9c'
EFIBOOTMGR = (
    'BootCurrent: 0001\nBootOrder: 0001,0002,0000\n'
    'Boot0000* Omarchy Boot (full path)\tHD(1,GPT,%s,0x800,0x400000)/\\EFI\\systemd\\systemd-bootx64.efi\n'
    'Boot0001* UEFI OS\tHD(1,GPT,%s,0x800,0x400000)/\\EFI\\BOOT\\BOOTX64.EFI0000424f\n'
    'Boot0002* Windows Boot Manager\tHD(1,GPT,%s,0x800,0x64000)/\\EFI\\Microsoft\\Boot\\bootmgfw.efi0000424f\n'
) % (LINUX_UUID, LINUX_UUID, WIN_UUID.upper())


def stub(directory, name, body):
    path = directory / name
    path.write_text('#!/bin/bash\necho "%s $*" >> "$STUB_LOG"\n%s\n' % (name, body))
    path.chmod(0o755)


class Fixture(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='dual-boot-')
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.esp = self.base / 'esp'
        (self.esp / 'EFI/systemd').mkdir(parents=True)
        (self.esp / 'EFI/BOOT').mkdir(parents=True)
        (self.esp / 'EFI/systemd/systemd-bootx64.efi').write_bytes(b'MZ systemd-boot 263 signed')
        (self.esp / 'EFI/BOOT/BOOTX64.EFI').write_bytes(b'MZ systemd-boot 262 signed')
        self.windows = self.base / 'windows-esp'
        boot = self.windows / 'EFI/Microsoft/Boot'
        boot.mkdir(parents=True)
        (boot / 'bootmgfw.efi').write_bytes(b'MZ windows boot manager')
        (boot / 'BCD').write_bytes(b'bcd v1')
        self.root = self.base / 'root'
        self.conf = self.root / 'etc/arch-setups/windows-boot.conf'
        self.conf.parent.mkdir(parents=True)
        self.conf.write_text('WINDOWS_ESP_PARTUUID=%s\n' % WIN_UUID)
        self.bin = self.base / 'bin'
        self.bin.mkdir()
        self.log = self.base / 'calls'
        self.log.write_text('')
        stub(self.bin, 'omarchy-boot-sync', 'exit 0')
        stub(self.bin, 'omarchy-boot-partitions', 'printf "%s\\t%s\\n" "$TEST_ESP" "$TEST_ESP"')
        stub(self.bin, 'omarchy-boot-backend', 'echo systemd-boot')
        stub(self.bin, 'findmnt', 'echo %s' % LINUX_UUID)
        stub(self.bin, 'efibootmgr', 'cat "$TEST_EFIBOOTMGR"')
        stub(self.bin, 'systemctl', '[[ $1 == is-enabled ]] && { [[ -f "$TEST_ENABLED" ]] && echo enabled || echo disabled; exit 0; }\n[[ $1 == enable ]] && touch "$TEST_ENABLED"\n[[ $1 == disable ]] && rm -f "$TEST_ENABLED"\nexit 0')
        stub(self.bin, 'busctl', 'exit 1')
        for name in ('sudo', 'pkexec'):
            stub(self.bin, name, 'exit 99')
        self.efiboot = self.base / 'efibootmgr.txt'
        self.efiboot.write_text(EFIBOOTMGR)
        self.efivars = self.base / 'efivars'
        self.efivars.mkdir()
        (self.efivars / 'SecureBoot-8be4df61-93ca-11d2-aa0d-00e098032b8c').write_bytes(b'\x06\x00\x00\x00\x01')
        (self.efivars / 'db-d719b2cb-3d3a-4596-a3bc-dad00e67656f').write_bytes(b'\x00Microsoft Windows Production PCA 2011\x00')
        self.home = self.base / 'home'
        self.env = dict(os.environ, HOME=str(self.home), XDG_STATE_HOME=str(self.base / 'state'),
                        PATH=str(self.bin) + os.pathsep + os.environ['PATH'], STUB_LOG=str(self.log),
                        ARCH_SETUPS_ESP=str(self.esp), ARCH_SETUPS_WINDOWS_SOURCE=str(self.windows),
                        ARCH_SETUPS_WINDOWS_BOOT_CONF=str(self.conf), ARCH_SETUPS_WINDOWS_BOOT_LOCK=str(self.base / 'lock'),
                        ARCH_SETUPS_ROOT=str(self.root), ARCH_SETUPS_EFIVARS=str(self.efivars), ARCH_SETUPS_AUTOMATED='1',
                        TEST_ESP=str(self.esp), TEST_EFIBOOTMGR=str(self.efiboot), TEST_ENABLED=str(self.base / 'enabled'))

    def helper(self, *args):
        return subprocess.run(['bash', str(HELPER), *args], env=self.env, capture_output=True, text=True)

    def installer(self, *args):
        return subprocess.run(['bash', str(REPO / 'install-windows-dual-boot.sh'), *args], env=self.env, capture_output=True, text=True)

    @property
    def mirror(self):
        return self.esp / 'EFI/Microsoft'


class MirrorTests(Fixture):
    def test_sync_mirrors_windows_and_refreshes_systemd_boot_fallback(self):
        result = self.helper('sync')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((self.mirror / 'Boot/bootmgfw.efi').read_bytes(), b'MZ windows boot manager')
        self.assertTrue((self.mirror / '.arch-setups-windows-mirror').is_file())
        self.assertEqual((self.esp / 'EFI/BOOT/BOOTX64.EFI').read_bytes(), b'MZ systemd-boot 263 signed')
        self.assertIn('omarchy-boot-sync windows', self.log.read_text())
        self.assertEqual(self.helper('status').stdout, 'mirror   ours\nfallback current\n')

    def test_sync_is_idempotent_and_follows_windows_updates(self):
        self.assertEqual(self.helper('sync').returncode, 0)
        again = self.helper('sync')
        self.assertIn('is current', again.stdout)
        (self.windows / 'EFI/Microsoft/Boot/BCD').write_bytes(b'bcd v2')
        (self.windows / 'EFI/Microsoft/Boot/new.efi').write_bytes(b'new')
        updated = self.helper('sync')
        self.assertIn('Mirrored', updated.stdout)
        self.assertEqual((self.mirror / 'Boot/BCD').read_bytes(), b'bcd v2')
        self.assertTrue((self.mirror / 'Boot/new.efi').is_file())
        self.assertEqual(sorted(p.name for p in (self.esp / 'EFI').iterdir()), ['BOOT', 'Microsoft', 'systemd'])

    def test_real_windows_on_the_esp_is_never_replaced(self):
        (self.mirror / 'Boot').mkdir(parents=True)
        (self.mirror / 'Boot/bootmgfw.efi').write_bytes(b'the real one')
        result = self.helper('sync')
        self.assertEqual(result.returncode, 1)
        self.assertIn('refusing', result.stderr)
        self.assertEqual((self.mirror / 'Boot/bootmgfw.efi').read_bytes(), b'the real one')
        self.assertEqual(self.helper('remove').returncode, 0)
        self.assertTrue((self.mirror / 'Boot/bootmgfw.efi').exists())

    def test_foreign_fallback_loader_is_left_alone(self):
        (self.esp / 'EFI/BOOT/BOOTX64.EFI').write_bytes(b'MZ shim or another loader')
        self.assertEqual(self.helper('sync').returncode, 0)
        self.assertEqual((self.esp / 'EFI/BOOT/BOOTX64.EFI').read_bytes(), b'MZ shim or another loader')

    def test_fallback_is_untouched_without_the_mirror(self):
        result = self.helper('fallback')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((self.esp / 'EFI/BOOT/BOOTX64.EFI').read_bytes(), b'MZ systemd-boot 262 signed')

    def test_remove_deletes_only_the_mirror_and_restores_omarchy_menu(self):
        self.assertEqual(self.helper('sync').returncode, 0)
        self.log.write_text('')
        result = self.helper('remove')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(self.mirror.exists())
        self.assertTrue((self.esp / 'EFI/systemd/systemd-bootx64.efi').exists())
        self.assertIn('omarchy-boot-sync windows', self.log.read_text())


class InstallerTests(Fixture):
    def setUp(self):
        super().setUp()
        self.conf.unlink()

    def menu(self):
        return (self.home / '.config/omarchy/extensions/omarchy-menu.jsonc').read_text()

    def test_install_is_complete_and_idempotent(self):
        result = self.installer()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.conf.read_text(), 'WINDOWS_ESP_PARTUUID=%s\n' % WIN_UUID)
        for path in ('usr/local/bin/arch-setups-windows-boot-mirror', 'usr/local/bin/reboot-to-windows'):
            self.assertEqual((self.root / path).stat().st_mode & 0o777, 0o755)
        self.assertTrue((self.root / 'etc/systemd/system/arch-setups-windows-boot-mirror.service').is_file())
        self.assertTrue((self.root / 'etc/pacman.d/hooks/95-arch-setups-windows-boot-fallback.hook').is_file())
        self.assertTrue((self.mirror / '.arch-setups-windows-mirror').is_file())
        self.assertIn('"system.windows"', self.menu())
        self.assertNotRegex(self.log.read_text(), r'(?m)^(sudo|pkexec) ')
        again = self.installer()
        self.assertEqual(again.returncode, 0, again.stderr)
        self.assertIn('already installed', again.stdout)

    def test_no_windows_elsewhere_is_a_no_op(self):
        self.efiboot.write_text(EFIBOOTMGR.replace(WIN_UUID.upper(), LINUX_UUID))
        result = self.installer()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('nothing to do', result.stdout)
        self.assertFalse(self.conf.exists())
        self.assertFalse(self.mirror.exists())

    def test_several_windows_boot_managers_need_a_choice(self):
        other = 'Boot0007* Windows Boot Manager\tHD(1,GPT,0bcfb49c-35df-4676-b426-ebcccc0b35ee,0x800,0x64000)/\\EFI\\Microsoft\\Boot\\bootmgfw.efi\n'
        self.efiboot.write_text(EFIBOOTMGR + other)
        result = self.installer()
        self.assertEqual(result.returncode, 1)
        self.assertIn('ARCH_SETUPS_WINDOWS_ESP_PARTUUID', result.stderr)
        self.assertFalse(self.conf.exists())

    def test_secure_boot_without_windows_ca_is_refused(self):
        (self.efivars / 'db-d719b2cb-3d3a-4596-a3bc-dad00e67656f').write_bytes(b'\x00only my own key\x00')
        result = self.installer()
        self.assertEqual(result.returncode, 1)
        self.assertIn("Microsoft's Windows CA", result.stderr)
        self.assertFalse(self.mirror.exists())

    def test_disable_removes_everything_it_added(self):
        self.assertEqual(self.installer().returncode, 0)
        result = self.installer('--disable')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(self.mirror.exists())
        self.assertFalse(self.conf.exists())
        self.assertEqual([p for p in (self.root / 'usr/local/bin').iterdir()], [])
        self.assertFalse((self.root / 'etc/pacman.d/hooks/95-arch-setups-windows-boot-fallback.hook').exists())
        self.assertFalse((self.base / 'enabled').exists())
        self.assertNotIn('system.windows', self.menu())


if __name__ == '__main__':
    unittest.main()
