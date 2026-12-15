# Windows and Omarchy dual boot with Secure Boot

`install-windows-dual-boot.sh` puts Windows in the systemd-boot menu when Windows
is installed on another disk with its own EFI system partition (ESP), and adds a
one-shot **Reboot to Windows** command.

## Why Windows is missing from the menu

systemd-boot lists Windows by itself only when `\EFI\Microsoft\Boot\bootmgfw.efi`
is on the ESP systemd-boot started from. It cannot start a program from another
disk's ESP. Omarchy also hides the menu (`timeout 0`) unless Windows is on that
ESP; `omarchy-boot-sync windows` then raises it to 5 seconds.

Secure Boot is not the obstacle. `omarchy-boot-secure` keeps Microsoft's
certificates in `db`, so the Microsoft-signed Windows Boot Manager is trusted.
The installer checks that `db` holds *Microsoft Windows Production PCA 2011* or
*Windows UEFI CA 2023* and refuses otherwise.

## What it does

1. Finds the ESP holding Windows Boot Manager in the firmware's boot entries
   (`efibootmgr`), excluding Omarchy's own ESP, and records its PARTUUID in
   `/etc/arch-setups/windows-boot.conf`. With several Windows boot managers it
   stops; set `ARCH_SETUPS_WINDOWS_ESP_PARTUUID` to choose.
2. Installs `/usr/local/bin/arch-setups-windows-boot-mirror` and enables
   `arch-setups-windows-boot-mirror.service`. At every boot, before
   `omarchy-boot-confirm.service`, it mounts Windows' ESP read-only and copies
   `\EFI\Microsoft` to Omarchy's ESP when it changed. The copy has a
   `.arch-setups-windows-mirror` marker file. A real `\EFI\Microsoft` without
   that marker is never replaced or removed.
3. Omarchy sees Windows on its ESP and shows the menu for 5 seconds. Omarchy
   stays the default entry; the menu shows *Windows Boot Manager* next to it.
4. Omarchy stops updating the firmware fallback loader `\EFI\BOOT\BOOTX64.EFI`
   once `\EFI\Microsoft` exists, because normally that would be Windows'
   fallback. This firmware starts Omarchy through that fallback (`UEFI OS`), so
   the mirror service and the pacman hook
   `/etc/pacman.d/hooks/95-arch-setups-windows-boot-fallback.hook` keep it
   identical to the signed systemd-boot Omarchy publishes. A fallback that is not
   systemd-boot is never touched.
5. Installs `/usr/local/bin/reboot-to-windows` and the Omarchy menu row
   **System > Reboot to Windows** (`system.windows`). It asks logind to boot the
   `auto-windows` entry once (allowed for the active local session without a
   password), then reboots through `omarchy-system reboot`. The boot after that
   returns to Omarchy. The row is shown only when systemd-boot listed Windows
   during the current boot.

## Use

```bash
./install-windows-dual-boot.sh            # install or repair
./install-windows-dual-boot.sh --status   # read-only state
./install-windows-dual-boot.sh --disable  # remove mirror, service, hook, command and menu row
reboot-to-windows                         # start Windows once
```

At power-on, use the arrow keys during the 5 second menu. `--disable` and
`--remove` are the same: they delete only the marked mirror and the files above.
Omarchy then hides the menu again. Nothing personal is stored, so nothing is
backed up. Windows stays reachable from the firmware's boot menu.

## Limits

- The copy can lag behind Windows: an update to Windows' boot files takes effect
  in the Omarchy menu after the next Linux boot. `reboot-to-windows` always uses
  a copy refreshed during the current boot.
- BitLocker: starting Windows through the copied boot manager changes Windows'
  TPM measurements. If you turn on BitLocker, expect a recovery-key prompt.
  Start Windows from the firmware boot menu instead, or disable this feature.
- TPM disk unlock for Omarchy is unaffected: Omarchy's loader and kernel
  path is unchanged. Still check after the first reboot that
  [TPM unlock](tpm-unlock.md) works.
