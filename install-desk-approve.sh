#!/bin/bash
# Prepare only. A successful interactive phone test is required before activation.
set -euo pipefail
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/lib.sh"
src="$SCRIPT_DIR/desk-approve"
base=/usr/local/lib/desk-approve
unit=/etc/systemd/system/desk-approve.service
action=${1:---enable}
user=$(id -un)
current=true
for file in screens.py greeter.inc check.c pam_desk.c relay.py manage.py passkey.py index.html desk.js desk.css; do
  cmp -s "$src/$file" "$base/$file" || current=false
done
cmp -s "$src/desk-approve.service" "$unit" || current=false
[[ -x $base/check && -f $base/pam_desk.so && -e /etc/desk-approve/managed ]] || current=false
case $action in
  --status)
    log "Desk Approve files current: $current"
    log "Desk Approve web service: $(systemctl is-active desk-approve.service || true)"
    if [[ -e /etc/desk-approve/greetd.managed ]]; then
      log 'Phone requests enabled.'
      # The greeter wrapper makes the same check and starts the stock greeter on a mismatch.
      if ! sha256sum --status -c "$base/stock.sha256" 2>/dev/null; then
        log 'Login screen: phone requests are OFF because Omarchy changed its greeter. Review it, then run ./install-desk-approve.sh --phone.'
      fi
    fi
    for name in omarchy-login omarchy-lock-password; do
      if [[ -f /etc/desk-approve/passkey.json ]] && cmp -s "/etc/desk-approve/$name.managed" "/etc/pam.d/$name"; then
        log "$name: paired and configured"
      else
        log "$name: inactive or changed"
      fi
    done
    exit 0 ;;
  --check|--card) exec /usr/bin/python -I "$src/manage.py" "$action" "$user" ;;
  --disable|--remove|--manual|--phone) ;;
  --enable|--ready|--pair)
    if [[ $action == --enable && $current == true ]]; then
      log 'Desk Approve already installed.'
      exit 0
    fi
    (( EUID != 0 )) || { log 'Run as your desktop user.' >&2; exit 1; }
    for cmd in cc tailscale systemctl; do
      command -v "$cmd" >/dev/null || { log "Missing prerequisite: $cmd" >&2; exit 1; }
    done
    if ! command -v qrencode >/dev/null; then omarchy pkg add qrencode; fi
    if [[ $action == --pair && $current != true ]]; then
      "$SCRIPT_DIR/install-desk-approve.sh" --enable
    fi ;;
  *) log 'Usage: install-desk-approve.sh [--enable|--ready|--pair|--phone|--manual|--check|--status|--card|--disable|--remove]' >&2; exit 2 ;;
esac
run_privileged /usr/bin/python -I "$src/manage.py" "$action" "$user"
