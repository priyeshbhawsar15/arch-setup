# One password prompt on Omarchy Quattro

Keep the native greetd password prompt before the user session starts. A lock
requested after automatic login leaves a gap while the desktop starts. Disable
any automatic login before enrolling unattended disk unlock. On this setup
`/etc/greetd/config.toml` has a greeter and no `[initial_session]`.

Enroll locally after installation and a normal boot. Keep the disk password
and an offline recovery key accessible. Check that `sudo omarchy-boot-secure status`
and `sudo omarchy-boot-sync verify` pass. Confirm the running initramfs includes
the systemd TPM2 cryptsetup plugin and that the TPM event log measures the
loader and kernel (PCR 4), Secure Boot policy (7), initramfs (9) and kernel
options (9 and 12). This policy is for the verified Type 1 boot path on this
machine. Recheck measurements when changing hardware or boot layout.

Use `lsblk -f` to identify the crypto_LUKS partition backing root. Substitute
its UUID below. Inspect existing slots before adding a token.

```bash
disk=/dev/disk/by-uuid/REPLACE_WITH_LUKS_UUID
sudo systemd-cryptenroll "$disk"
sudo systemd-cryptenroll "$disk" --tpm2-device=auto --tpm2-pcrs=4:sha256+7:sha256+9:sha256+12:sha256
sudo cryptsetup open --test-passphrase --token-only --token-type systemd-tpm2 "$disk"
```

Reboot normally and confirm the first password prompt is the Omarchy greeter.
If asked for a disk password, use it and check the boot measurements and early
boot token support. Changes to the measured files or settings can require a
manual unlock. Verify the updated boot before enrolling again. To retire an
obsolete slot, confirm its number and type with `sudo systemd-cryptenroll "$disk"`
and test the disk passphrase first. Use `sudo systemd-cryptenroll "$disk" --wipe-slot=NUMBER`
with only the confirmed obsolete TPM slot. Keep password and recovery slots.
