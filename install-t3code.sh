#!/bin/bash

set -euo pipefail
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/lib.sh"

# Do not replace an explicitly selected nightly or self-updating AppImage installation.
t3code_appimage="${XDG_DATA_HOME:-$HOME/.local/share}/t3code/T3-Code.AppImage"
if is_command_available t3code || is_command_available t3code-nightly || [[ -x "$t3code_appimage" ]]; then
  log "T3 Code is already installed."
else
  require_omarchy
  omarchy pkg add t3code-bin
fi

# Keep both integrations on the same mise-backed commands used by the terminal.
"$SCRIPT_DIR/install-codex.sh"
"$SCRIPT_DIR/install-github-cli.sh"
python3 "$SCRIPT_DIR/t3/configure-codex.py" "${T3CODE_HOME:-$HOME/.t3}/userdata/settings.json"
