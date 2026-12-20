#!/bin/bash
# Unlock the LUKS root with the TPM at boot, sealed to PCRs 4+7+9+12, and keep
# it working across kernel and initramfs updates by sealing one TPM slot to
# each installed boot entry before the reboot. See SCRIPTS.md and
# docs/tpm-unlock.md.
set -euo pipefail
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/lib.sh"
feature_lifecycle "$0" "$@"

# A scratch root for tests only; empty means the live system.
root="${ARCH_SETUPS_ROOT:-}"
source_dir="$SCRIPT_DIR/tpm-unlock"
helper_name=arch-setups-tpm-unlock
unit_name=arch-setups-tpm-unlock.service
hook_name=99-arch-setups-tpm-unlock.hook
helper="$root/usr/local/bin/$helper_name"
unit="$root/etc/systemd/system/$unit_name"
hook="$root/etc/pacman.d/hooks/$hook_name"
greetd_conf="${ARCH_SETUPS_GREETD_CONF:-$root/etc/greetd/config.toml}"

as_root() {
  if [[ -n "$root" ]]; then "$@"; else run_privileged "$@"; fi
}

deployed() {
  cmp -s "$source_dir/$helper_name" "$helper" && cmp -s "$source_dir/$unit_name" "$unit" &&
    cmp -s "$source_dir/$hook_name" "$hook"
}

# Root half: one authentication for every file and unit change.
apply_system() {
  set -euo pipefail
  local src=$1 root=$2
  install -Dm755 "$src/arch-setups-tpm-unlock" "$root/usr/local/bin/arch-setups-tpm-unlock"
  install -Dm644 "$src/arch-setups-tpm-unlock.service" "$root/etc/systemd/system/arch-setups-tpm-unlock.service"
  install -Dm644 "$src/99-arch-setups-tpm-unlock.hook" "$root/etc/pacman.d/hooks/99-arch-setups-tpm-unlock.hook"
  systemctl daemon-reload
  systemctl enable arch-setups-tpm-unlock.service
  # Started (a refresh) so its shutdown pass runs this boot too.
  systemctl start arch-setups-tpm-unlock.service
}

remove_system() {
  set -euo pipefail
  local root=$1
  systemctl disable --now arch-setups-tpm-unlock.service 2>/dev/null || true
  if [[ -x "$root/usr/local/bin/arch-setups-tpm-unlock" ]]; then
    "$root/usr/local/bin/arch-setups-tpm-unlock" disable
  fi
  rm -f "$root/etc/systemd/system/arch-setups-tpm-unlock.service" \
    "$root/etc/pacman.d/hooks/99-arch-setups-tpm-unlock.hook" \
    "$root/usr/local/bin/arch-setups-tpm-unlock"
  systemctl daemon-reload
}

case "${1:-}" in
  --status)
    printf 'service  %s\n' "$(systemctl is-enabled "$unit_name" 2>/dev/null || echo absent)"
    if [[ -x "$helper" ]]; then
      as_root "$helper" status
    else
      printf 'helper   absent\n'
    fi
    exit 0 ;;
  --disable|--remove)
    ((EUID != 0)) || { log 'Run as the normal desktop user.' >&2; exit 1; }
    if [[ -e "$unit" || -e "$helper" || -e "$hook" ]]; then
      as_root bash -c "$(declare -f remove_system); remove_system \"\$@\"" remove_system "$root"
    fi
    log 'TPM disk unlock is off: its TPM slots are wiped and the disk password is asked at every boot. Password and recovery keys are unchanged.'
    exit 0 ;;
  ''|--enable) ;;
  *) log "Usage: $0 [--enable|--disable|--remove|--status]" >&2; exit 2 ;;
esac

((EUID != 0)) || { log 'Run as the normal desktop user.' >&2; exit 1; }
for tool in findmnt lsblk systemd-analyze systemd-cryptenroll cryptsetup python3; do
  is_command_available "$tool" || { log "$tool is required." >&2; exit 1; }
done
if [[ "$(omarchy-boot-backend 2>/dev/null || true)" != systemd-boot ]]; then
  log 'Omarchy is not booting through systemd-boot; TPM unlock is only modelled for its Type 1 entries. Nothing to do.'
  exit 0
fi
if ! systemd-analyze has-tpm2 >/dev/null 2>&1; then
  log 'No usable TPM2 (firmware, driver and systemd support are all needed). Nothing to do.'
  exit 0
fi
if [[ -z "$(lsblk -nrpso FSTYPE "$(findmnt -nvo SOURCE /)" 2>/dev/null | grep -x crypto_LUKS || true)" ]]; then
  log 'The root file system is not on LUKS. Nothing to do.'
  exit 0
fi
[[ -x "${ARCH_SETUPS_TPM_PCRLOCK:-/usr/lib/systemd/systemd-pcrlock}" ]] || {
  log 'systemd-pcrlock is missing; it ships with systemd 255 or newer.' >&2; exit 1;
}
# Unattended disk unlock is only acceptable while the login screen still asks
# for the account password.
if grep -qs '^[[:space:]]*\[initial_session\]' "$greetd_conf"; then
  log "greetd starts a session without a password ([initial_session] in $greetd_conf)." >&2
  log 'Turn automatic login off before unlocking the disk with the TPM.' >&2
  exit 1
fi

if deployed && [[ "$(systemctl is-enabled "$unit_name" 2>/dev/null)" == enabled ]] &&
  as_root "$helper" status --check >/dev/null 2>&1; then
  log 'TPM disk unlock is already installed.'
  exit 0
fi

as_root bash -c "$(declare -f apply_system); apply_system \"\$@\"" apply_system "$source_dir" "$root"
if ! as_root "$helper" status --check >/dev/null 2>&1; then
  as_root "$helper" refresh || true
fi
if ! as_root "$helper" status --check >/dev/null 2>&1; then
  if [[ -t 0 ]]; then
    log 'This boot was unlocked with the password, so sealing the TPM needs it once more.'
    log 'Enter the disk (LUKS) password when systemd-cryptenroll asks.'
    as_root "$helper" enroll
  else
    log 'TPM unlock is installed but not enrolled yet; run from a terminal: sudo arch-setups-tpm-unlock enroll'
    exit 0
  fi
fi
as_root "$helper" status
log 'The disk unlocks with the TPM from the next boot. Kernel updates are sealed before you reboot.'
