#!/bin/bash
# Deploy the ha-screen lock/monitor modes that Home Assistant runs over SSH.
# Needs Lock Explorer's setPowerMode IPC (install-lock-explorer.sh). See SCRIPTS.md.
set -euo pipefail
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/lib.sh"
feature_lifecycle "$0" "$@"

local_bin="$HOME/.local/bin"
source_file="$SCRIPT_DIR/home-assistant/ha-screen"
target="$local_bin/ha-screen"
aliases=(ha-screen-lock ha-screen-off ha-screen-sides)
marker='# Managed by arch-setups: install-ha-screen-control.sh'

is_managed_file() { [[ -f "$1" && ! -L "$1" ]] && grep -Fxq -- "$marker" "$1"; }
is_managed_alias() { [[ -L "$1" && "$(readlink -- "$1")" == ha-screen ]]; }

case "${1:-}" in
  --disable|--remove)
    for name in "${aliases[@]}"; do
      if is_managed_alias "$local_bin/$name"; then rm -f -- "$local_bin/$name"
      elif [[ -e "$local_bin/$name" || -L "$local_bin/$name" ]]; then log "Preserving unmanaged file: $local_bin/$name"; fi
    done
    if is_managed_file "$target"; then
      backup_feature_paths ha-screen "$target" >/dev/null
      rm -f -- "$target"
    elif [[ -e "$target" || -L "$target" ]]; then
      log "Preserving unmanaged file: $target"
    fi
    log "Removed ha-screen; Home Assistant automations that call it will now fail."
    exit 0 ;;
  ''|--enable) ;;
  *) log "Usage: $0 [--enable|--disable|--remove]" >&2; exit 2 ;;
esac

((EUID != 0)) || { log 'Run as the normal desktop user.' >&2; exit 1; }
for cmd in jq flock systemctl; do
  is_command_available "$cmd" || { log "ha-screen: required command missing: $cmd" >&2; exit 1; }
done

current=true
cmp -s "$source_file" "$target" && [[ -x "$target" ]] || current=false
for name in "${aliases[@]}"; do is_managed_alias "$local_bin/$name" || current=false; done
if [[ "$current" == true ]]; then
  log "ha-screen is already installed."
  exit 0
fi

# Refuse to replace anything this installer did not write.
if [[ -e "$target" || -L "$target" ]] && ! is_managed_file "$target"; then
  log "Refusing to replace unmanaged file: $target" >&2
  exit 1
fi
for name in "${aliases[@]}"; do
  path="$local_bin/$name"
  if [[ -e "$path" || -L "$path" ]] && ! is_managed_alias "$path"; then
    log "Refusing to replace unmanaged file: $path" >&2
    exit 1
  fi
done

mkdir -p -- "$local_bin"
if [[ -f "$target" ]] && ! cmp -s "$source_file" "$target"; then
  backup_feature_paths ha-screen "$target" >/dev/null
fi
install -m 0755 -- "$source_file" "$target"
for name in "${aliases[@]}"; do ln -sfn ha-screen "$local_bin/$name"; done
log "Installed ha-screen (lock|off|sides) and ${aliases[*]} in $local_bin."
