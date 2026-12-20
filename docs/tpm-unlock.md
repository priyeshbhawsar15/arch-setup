# TPM disk unlock on Omarchy Quattro

The LUKS root unlocks with the TPM at boot, so the only password prompt is the
Omarchy greeter. `install-tpm-unlock.sh` sets it up and keeps it working
across kernel and initramfs updates.

## Why it used to stop working

The TPM slot is sealed to PCRs 4 (systemd-boot and kernel), 7 (Secure Boot
policy), 9 (initramfs and kernel command line) and 12 (command line). That is
what makes the unsigned initramfs on the ESP safe: a swapped initramfs changes
PCR 9 and the TPM refuses to release the key. The catch is that every kernel
update also changes PCRs 4, 9 and 12. The kernel directory name is part of the
command line, so a slot enrolled once by hand unlocks only until the next
`linux-omarchy` update. On this machine the slot was sealed to 7.3.6-17.
The Dec 18 update to 7.3.8 broke it, and every boot since logged
`TPM policy does not match current system state`.

## How it stays current

`/usr/local/bin/arch-setups-tpm-unlock` predicts PCRs 4, 7, 9 and 12 for each
boot entry systemd-boot can start. It replays this boot's TPM event log and
swaps in the digests that entry will measure: systemd-boot, the kernel, the
initramfs and the command line systemd-boot builds (`initrd=\…\initramfs.img`
followed by the entry's `options`). `systemd-pcrlock` computes those digests.
Each predicted state gets its own LUKS2 TPM2 slot, enrolled with
`systemd-cryptenroll --tpm2-pcrs=4:sha256=…+7:sha256=…+9:sha256=…+12:sha256=…`.

- **After each package transaction**, `99-arch-setups-tpm-unlock.hook` runs
  `refresh`, after Omarchy's boot hooks have published the new kernel. It
  authorizes the new slot with the TPM slot that unlocked the running boot
  (`--unlock-tpm2-device=auto`), so you aren't asked for anything.
- **At shutdown**, `arch-setups-tpm-unlock.service` runs the same refresh. This
  catches entries published outside pacman, such as an initramfs rebuilt by an
  Omarchy command. At boot it drops slots for entries that are gone.
- It keeps one slot per installed non-snapshot entry (normally the current and
  `previous` kernels), plus the slot matching the running boot until the next
  reboot. Stale slots it manages are wiped.

Safety checks:

- Before trusting the model, it checks that the entry this boot started from
  reproduces this boot's measurements (`status` shows `verified`). If the
  command line is predicted wrong, it refuses to enroll anything.
- After each enrollment, it checks that the policy stored by
  systemd-cryptenroll matches the prediction.
- It only manages TPM2 tokens bound to exactly PCRs 4+7+9+12 (SHA-256) with
  no PIN, public key or pcrlock policy. Password slots, `systemd-recovery`
  keys and any other token are never touched.
- Any failure leaves the disk password prompt in place. It never locks you out.

Snapshot entries (`…-snapshot-NNN`) and entries using `uki`, `efi` or
`devicetree` keep the password prompt.

## Install and enroll

```bash
./install-tpm-unlock.sh
```

The installer does nothing when the machine has no TPM2, no LUKS root or isn't
booting through systemd-boot. It refuses while greetd starts a session without
a password (`[initial_session]`). It installs the helper, hook and service,
then seals the TPM. If the running boot was unlocked with the password, that
needs the disk password once: the installer runs `arch-setups-tpm-unlock
enroll`, and `systemd-cryptenroll` asks for it. Without a terminal it prints
the command to run instead.

Reboot. The first prompt should be the Omarchy greeter.

## Day to day

```bash
sudo arch-setups-tpm-unlock status    # which entries unlock with which slot
./install-tpm-unlock.sh --status
```

| Event | What happens |
| --- | --- |
| Kernel or initramfs update | Sealed by the pacman hook before you reboot. Nothing to do. |
| systemd-boot update | Same: the new loader is part of the prediction. |
| Kernel command line change | Sealed at the next refresh (pacman or shutdown). |
| Firmware update, Secure Boot keys or `dbx` change, BIOS settings that touch PCR 7 | One password prompt at the next boot. Then run `sudo arch-setups-tpm-unlock enroll` once. |
| Booting a snapshot | Password prompt by design. |

When a boot was unlocked with the password, the refresh can't enroll new
entries unattended. The service and hook say so in the journal
(`journalctl -u arch-setups-tpm-unlock`). Run
`sudo arch-setups-tpm-unlock enroll` to fix it.

## Disable or remove

```bash
./install-tpm-unlock.sh --disable
```

This wipes the TPM slots it manages, then removes the helper, hook and
service. The disk password is asked at every boot again. Password and
recovery keys are unchanged.

## Keep

Keep the disk password and an offline recovery key (`systemd-recovery` slot)
accessible. The TPM is a convenience, not the only key.
