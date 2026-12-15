#!/bin/bash
# Power down displays after three idle minutes in Omarchy's greetd session.
set -euo pipefail
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/lib.sh"
if (( EUID != 0 )); then feature_lifecycle "$0" "$@"; fi

unit=arch-greeter-idle.service
base=/etc/arch-setups/greeter-idle
units=/etc/systemd/user
link="$units/default.target.wants/$unit"
files=("$base/idle.qml" "$base/start" "$units/$unit")
action=${1:---enable}
case "$action" in
  --enable|--disable|--remove|--status) ;;
  *) log "Usage: $0 [--enable|--disable|--remove|--status]" >&2; exit 2 ;;
esac

current=true
for target in "${files[@]}"; do
  if [[ -L $target ]] || { [[ -e $target ]] &&
      ! grep -Fq 'Managed by arch-setups/install-greeter-idle.sh' "$target"; }; then
    log "Refusing unmanaged file: $target" >&2
    exit 1
  fi
  cmp -s "$SCRIPT_DIR/greeter/${target##*/}" "$target" || current=false
done
if [[ -L $link || -e $link ]]; then
  [[ -L $link && $(readlink -f "$link") == "$units/$unit" ]] || {
    log "Refusing unmanaged link: $link" >&2
    exit 1
  }
else
  current=false
fi
[[ -x $base/start ]] || current=false
if [[ $action == --status ]]; then
  log "Greeter timeout (180 seconds) installed and enabled: $current"
  exit 0
fi
if [[ $action == --enable ]]; then
  if [[ $current == true ]]; then
    log 'Greeter idle timeout is already installed.'
    exit 0
  fi
  for cmd in quickshell hyprctl jq; do
    command -v "$cmd" >/dev/null || { log "Missing prerequisite: $cmd" >&2; exit 1; }
  done
  getent passwd greeter >/dev/null || { log 'The greetd greeter account is required.' >&2; exit 1; }
fi
if (( EUID != 0 )); then
  run_privileged /usr/bin/bash "$SCRIPT_DIR/install-greeter-idle.sh" "$action"
  exit 0
fi
if [[ $action == --enable ]]; then
  install -Dm644 "$SCRIPT_DIR/greeter/idle.qml" "$base/idle.qml"
  install -Dm755 "$SCRIPT_DIR/greeter/start" "$base/start"
  install -Dm644 "$SCRIPT_DIR/greeter/$unit" "$units/$unit"
  systemctl --global enable "$unit"
  log 'Greeter display timeout enabled for the next login screen.'
else
  rm -f -- "$link" "${files[@]}"
  log 'Greeter display timeout removed for the next login screen.'
fi
