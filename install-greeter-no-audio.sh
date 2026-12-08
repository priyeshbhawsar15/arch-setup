#!/bin/bash
# Keep the login screen's greeter user from starting its own PipeWire/WirePlumber,
# which otherwise lowers sound-card hardware volume on every boot. See SCRIPTS.md.
set -euo pipefail
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/lib.sh"
feature_lifecycle "$0" "$@"

# Overridable only so tests can use a scratch tree instead of /etc.
unit_root="${ARCH_SETUPS_SYSTEMD_USER_DIR:-/etc/systemd/user}"
source_file="$SCRIPT_DIR/audio/greeter-no-audio.conf"
dropin=90-arch-setups-greeter-no-audio.conf
marker='# Managed by arch-setups/install-greeter-no-audio.sh'
# The sockets are what the portal activates; the services cover direct starts.
units=(pipewire.socket pipewire.service pipewire-pulse.socket pipewire-pulse.service wireplumber.service)

as_root() {
  if [[ -w "$unit_root" ]]; then "$@"; else run_privileged "$@"; fi
}

target_of() { printf '%s/%s.d/%s\n' "$unit_root" "$1" "$dropin"; }

is_managed() {
  [[ -f "$1" && ! -L "$1" ]] && grep -Fxq -- "$marker" "$1"
}

reload_user_manager() {
  # Units read /etc/systemd/user at manager start; reload this session's view too.
  systemctl --user daemon-reload 2>/dev/null || true
}

case "${1:-}" in
  --status)
    for unit in "${units[@]}"; do
      target="$(target_of "$unit")"
      if cmp -s "$source_file" "$target"; then state=installed
      elif [[ -e "$target" || -L "$target" ]]; then state=different
      else state=absent; fi
      printf '%-24s %s\n' "$unit" "$state"
    done
    exit 0 ;;
  --disable|--remove)
    removed=false
    for unit in "${units[@]}"; do
      target="$(target_of "$unit")"
      if is_managed "$target"; then
        as_root rm -f -- "$target"
        as_root rmdir --ignore-fail-on-non-empty -- "$(dirname -- "$target")"
        removed=true
      elif [[ -e "$target" || -L "$target" ]]; then
        log "Preserving unmanaged file: $target"
      fi
    done
    [[ "$removed" == false ]] || reload_user_manager
    log 'The login screen may start PipeWire again; it takes effect from the next boot.'
    exit 0 ;;
  ''|--enable) ;;
  *) log "Usage: $0 [--enable|--disable|--remove|--status]" >&2; exit 2 ;;
esac

((EUID != 0)) || { log 'Run as the normal desktop user.' >&2; exit 1; }

pending=()
for unit in "${units[@]}"; do
  target="$(target_of "$unit")"
  cmp -s "$source_file" "$target" && continue
  if [[ -e "$target" || -L "$target" ]] && ! is_managed "$target"; then
    log "Refusing to replace unmanaged file: $target" >&2
    exit 1
  fi
  pending+=("$unit")
done

if ((${#pending[@]} == 0)); then
  log 'Greeter audio guard is already installed.'
  exit 0
fi

for unit in "${pending[@]}"; do
  as_root install -Dm644 -- "$source_file" "$(target_of "$unit")"
done
reload_user_manager
log 'The login screen will no longer start PipeWire or WirePlumber; it takes effect from the next boot.'
