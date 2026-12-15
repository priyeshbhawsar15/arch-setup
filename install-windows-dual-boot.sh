#!/bin/bash
# Show Windows in the systemd-boot menu when Windows lives on another disk with
# its own EFI system partition, and add a one-shot "Reboot to Windows" command
# and Omarchy menu row. See SCRIPTS.md and docs/dual-boot.md.
set -euo pipefail
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/lib.sh"
feature_lifecycle "$0" "$@"

# A scratch root for tests only; empty means the live system.
root="${ARCH_SETUPS_ROOT:-}"
efivars="${ARCH_SETUPS_EFIVARS:-/sys/firmware/efi/efivars}"
source_dir="$SCRIPT_DIR/dual-boot"
helper="$root/usr/local/bin/arch-setups-windows-boot-mirror"
command_path="$root/usr/local/bin/reboot-to-windows"
unit_name=arch-setups-windows-boot-mirror.service
unit="$root/etc/systemd/system/$unit_name"
hook="$root/etc/pacman.d/hooks/95-arch-setups-windows-boot-fallback.hook"
conf="$root/etc/arch-setups/windows-boot.conf"
menu_file="$HOME/.config/omarchy/extensions/omarchy-menu.jsonc"
menu_key=system.windows

as_root() {
  if [[ -n "$root" ]]; then "$@"; else run_privileged "$@"; fi
}

menu_entries() {
  jq -cn '{"system.windows": {icon:"󰖳", label:"Reboot to Windows", description:"Restart once into Windows, then back to Omarchy",
    aliases:["windows","dual boot"], when:"/usr/local/bin/reboot-to-windows --check", action:"/usr/local/bin/reboot-to-windows"}}'
}

esp_path() {
  local esp
  IFS=$'\t' read -r esp _ < <(omarchy-boot-partitions) || return 1
  printf '%s\n' "$esp"
}

# The PARTUUID of the ESP holding Windows Boot Manager, from the firmware's
# boot entries, when it is not the ESP systemd-boot starts from.
windows_partuuid() {
  local esp_uuid found
  if [[ -n "${ARCH_SETUPS_WINDOWS_ESP_PARTUUID:-}" ]]; then
    printf '%s\n' "${ARCH_SETUPS_WINDOWS_ESP_PARTUUID,,}"
    return
  fi
  esp_uuid="$(findmnt -n -o PARTUUID --target "$(esp_path)" | tail -n 1)"
  found="$(efibootmgr | grep -ioE 'HD\([0-9]+,GPT,[0-9a-f-]{36},[^)]*\)/\\EFI\\Microsoft\\Boot\\bootmgfw\.efi' |
    sed -E 's/^HD\([0-9]+,GPT,([0-9a-fA-F-]{36}),.*/\1/' | tr 'A-F' 'a-f' | grep -vxF -- "${esp_uuid,,}" | sort -u || true)"
  if (($(grep -c . <<<"$found") > 1)); then
    log "Several Windows boot managers found: $(tr '\n' ' ' <<<"$found")" >&2
    log "Set ARCH_SETUPS_WINDOWS_ESP_PARTUUID to the one to mirror and rerun." >&2
    return 1
  fi
  printf '%s\n' "$found"
}

# With Secure Boot on, Windows' boot manager needs Microsoft's Windows CA in db.
secure_boot_trusts_windows() {
  local state
  state="$(od -An -tu1 -j4 -N1 "$efivars"/SecureBoot-8be4df61-93ca-11d2-aa0d-00e098032b8c 2>/dev/null | tr -d ' ')"
  [[ "$state" == 1 ]] || return 0
  LC_ALL=C grep -aqE 'Microsoft Windows Production PCA 2011|Windows UEFI CA 2023' \
    "$efivars"/db-d719b2cb-3d3a-4596-a3bc-dad00e67656f 2>/dev/null
}

deployed() {
  cmp -s "$source_dir/windows-boot-mirror" "$helper" && cmp -s "$source_dir/reboot-to-windows" "$command_path" &&
    cmp -s "$source_dir/$unit_name" "$unit" && cmp -s "$source_dir/95-arch-setups-windows-boot-fallback.hook" "$hook" &&
    [[ "$(cat "$conf" 2>/dev/null)" == "WINDOWS_ESP_PARTUUID=$1" ]]
}

mirror_present() {
  local esp
  esp="$(esp_path)" || return 1
  [[ -f "$esp/EFI/Microsoft/.arch-setups-windows-mirror" ]]
}

menu_present() {
  python3 "$SCRIPT_DIR/config/managed-config.py" check-menu "$menu_file" "$(menu_entries)"
}

# Root half: one authentication for every system change.
apply_system() {
  set -euo pipefail
  local src=$1 root=$2 uuid=$3
  install -Dm755 "$src/windows-boot-mirror" "$root/usr/local/bin/arch-setups-windows-boot-mirror"
  install -Dm755 "$src/reboot-to-windows" "$root/usr/local/bin/reboot-to-windows"
  install -Dm644 "$src/arch-setups-windows-boot-mirror.service" "$root/etc/systemd/system/arch-setups-windows-boot-mirror.service"
  install -Dm644 "$src/95-arch-setups-windows-boot-fallback.hook" "$root/etc/pacman.d/hooks/95-arch-setups-windows-boot-fallback.hook"
  mkdir -p "$root/etc/arch-setups"
  printf 'WINDOWS_ESP_PARTUUID=%s\n' "$uuid" >"$root/etc/arch-setups/windows-boot.conf.new"
  chmod 644 "$root/etc/arch-setups/windows-boot.conf.new"
  mv -f "$root/etc/arch-setups/windows-boot.conf.new" "$root/etc/arch-setups/windows-boot.conf"
  systemctl daemon-reload
  systemctl enable arch-setups-windows-boot-mirror.service
  ARCH_SETUPS_WINDOWS_BOOT_CONF="$root/etc/arch-setups/windows-boot.conf" "$root/usr/local/bin/arch-setups-windows-boot-mirror" sync
}

remove_system() {
  set -euo pipefail
  local root=$1
  if [[ -x "$root/usr/local/bin/arch-setups-windows-boot-mirror" ]]; then
    "$root/usr/local/bin/arch-setups-windows-boot-mirror" remove
  fi
  systemctl disable arch-setups-windows-boot-mirror.service 2>/dev/null || true
  rm -f "$root/etc/systemd/system/arch-setups-windows-boot-mirror.service" \
    "$root/etc/pacman.d/hooks/95-arch-setups-windows-boot-fallback.hook" \
    "$root/usr/local/bin/arch-setups-windows-boot-mirror" "$root/usr/local/bin/reboot-to-windows" \
    "$root/etc/arch-setups/windows-boot.conf"
  rmdir --ignore-fail-on-non-empty "$root/etc/arch-setups" 2>/dev/null || true
  systemctl daemon-reload
}

case "${1:-}" in
  --status)
    printf 'config   %s\n' "$(cat "$conf" 2>/dev/null || echo absent)"
    printf 'service  %s\n' "$(systemctl is-enabled "$unit_name" 2>/dev/null || echo absent)"
    if [[ -x "$helper" ]]; then
      ARCH_SETUPS_WINDOWS_BOOT_CONF="$conf" "$helper" status
    else
      printf 'mirror   absent\n'
    fi
    if [[ -x "$command_path" ]] && "$command_path" --check; then
      printf 'boot menu lists Windows this boot\n'
    else
      printf 'boot menu does not list Windows this boot\n'
    fi
    exit 0 ;;
  --disable|--remove)
    ((EUID != 0)) || { log 'Run as the normal desktop user.' >&2; exit 1; }
    if [[ -f "$menu_file" ]]; then
      python3 "$SCRIPT_DIR/config/managed-config.py" remove-menu "$menu_file" "$menu_key"
    fi
    if [[ -e "$unit" || -e "$helper" || -e "$conf" || -e "$hook" || -e "$command_path" ]]; then
      as_root bash -c "$(declare -f remove_system); remove_system \"\$@\"" remove_system "$root"
    fi
    log 'Windows is no longer mirrored into the boot menu; Omarchy hides the menu again. Windows stays reachable from the firmware boot menu.'
    exit 0 ;;
  ''|--enable) ;;
  *) log "Usage: $0 [--enable|--disable|--remove|--status]" >&2; exit 2 ;;
esac

((EUID != 0)) || { log 'Run as the normal desktop user.' >&2; exit 1; }
for tool in efibootmgr omarchy-boot-partitions findmnt jq; do
  is_command_available "$tool" || { log "$tool is required." >&2; exit 1; }
done
if [[ "$(omarchy-boot-backend 2>/dev/null || true)" != systemd-boot ]]; then
  log 'Omarchy is not booting through systemd-boot; nothing to do (the boot menu needs it).'
  exit 0
fi

uuid="$(windows_partuuid)"
if [[ -z "$uuid" ]]; then
  log 'No Windows Boot Manager on another EFI partition; nothing to do.'
  exit 0
fi
secure_boot_trusts_windows || {
  log "Secure Boot is on, but its db lacks Microsoft's Windows CA, so Windows Boot Manager would not start." >&2
  log 'Enroll the Microsoft certificates (omarchy-boot-secure keeps them by default), then rerun.' >&2
  exit 1
}

if deployed "$uuid" && [[ "$(systemctl is-enabled "$unit_name" 2>/dev/null)" == enabled ]] && mirror_present && menu_present; then
  log 'Windows dual-boot entry is already installed.'
  exit 0
fi

as_root bash -c "$(declare -f apply_system); apply_system \"\$@\"" apply_system "$source_dir" "$root" "$uuid"
python3 "$SCRIPT_DIR/config/managed-config.py" merge-menu "$menu_file" "$(menu_entries)"
log 'Windows is in the systemd-boot menu from the next boot (5 s, Omarchy is the default).'
log 'Use System > Reboot to Windows, or reboot-to-windows, to start Windows once.'
