#!/bin/bash

set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/lib.sh"

# Omarchy's Files and Media Viewer decode HEIC through kimageformats, which
# itself lists libheif only as an optional dependency: name both.
packages=(kimageformats libheif)

if pacman -Q "${packages[@]}" >/dev/null 2>&1; then
  log "HEIC photo support is already installed."
  exit 0
fi

require_omarchy
log "Installing HEIC photo support with Omarchy..."
omarchy pkg add "${packages[@]}"
log "Installed HEIC photo support. Reopen Files and Media Viewer to use it."
