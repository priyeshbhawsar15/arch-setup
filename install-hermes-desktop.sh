#!/bin/bash

set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/lib.sh"

# Official Hermes Desktop AppImage, pinned to the v1.0.8 release. The checksum
# matches the sha512 in Nous Research's releases/linux/stable/stable-linux.yml.
# After the first install the app updates itself in place, so an existing
# AppImage is never replaced or downgraded by this script.
hermes_version="1.0.8"
hermes_url="https://hermes-assets.nousresearch.com/releases/tag/rc.1-v${hermes_version}/HermesBundled-${hermes_version}-linux-x86_64.AppImage"
hermes_sha256="18fc300e18feef16305ad5203b8d037f7073311ca215060fb8a71d3f0289b7f0"

data_home="${XDG_DATA_HOME:-$HOME/.local/share}"
appimage="$data_home/hermes-desktop/Hermes.AppImage"
desktop_entry="$data_home/applications/hermes-desktop.desktop"
icon="$data_home/icons/hicolor/512x512/apps/hermes-desktop.png"

if [[ -x "$appimage" && -f "$desktop_entry" && -f "$icon" ]]; then
  log "Hermes Desktop is already installed."
  exit 0
fi

if [[ "$(uname -m)" != x86_64 ]]; then
  log "Hermes Desktop: this installer pins the x86_64 AppImage only."
  exit 1
fi

require_omarchy

# The old Omarchy package's launcher prefers a Hermes Agent checkout in
# ~/.hermes and bootstraps one when absent; replace it with the AppImage.
if pacman -Q hermes-desktop >/dev/null 2>&1; then
  log "Removing the old hermes-desktop package..."
  omarchy pkg drop hermes-desktop
fi

# AppImages mount through FUSE 2.
omarchy pkg add fuse2

if [[ ! -x "$appimage" ]]; then
  log "Downloading Hermes Desktop ${hermes_version}..."
  mkdir -p -- "$(dirname -- "$appimage")"
  partial="$(mktemp "$appimage.XXXXXX")"
  trap 'rm -f -- "$partial"' EXIT
  curl -fL --progress-bar --retry 3 --proto '=https' -o "$partial" "$hermes_url"
  if ! printf '%s  %s\n' "$hermes_sha256" "$partial" | sha256sum --check --status; then
    log "Hermes Desktop download failed its checksum; nothing installed."
    exit 1
  fi
  chmod 0755 "$partial"
  mv -f -- "$partial" "$appimage"
  trap - EXIT
fi

# Take the launcher icon from the AppImage itself.
if [[ ! -f "$icon" ]]; then
  extract_dir="$(mktemp -d)"
  (cd "$extract_dir" && "$appimage" --appimage-extract 'usr/share/icons/hicolor/512x512/apps/*' >/dev/null)
  mkdir -p -- "$(dirname -- "$icon")"
  cp -- "$extract_dir"/squashfs-root/usr/share/icons/hicolor/512x512/apps/*.png "$icon"
  rm -rf -- "$extract_dir"
fi

mkdir -p -- "$(dirname -- "$desktop_entry")"
cat >"$desktop_entry" <<EOF
[Desktop Entry]
Type=Application
Name=Hermes
Comment=Desktop app for Hermes Agent
TryExec=$appimage
Exec=$appimage %U
Icon=hermes-desktop
Terminal=false
Categories=Development;
Keywords=ai;agent;assistant;hermes;nous;
MimeType=x-scheme-handler/hermes;
StartupWMClass=com.nousresearch.hermes-bundled
EOF

update-desktop-database "$data_home/applications" >/dev/null 2>&1 || true
xdg-mime default hermes-desktop.desktop x-scheme-handler/hermes >/dev/null 2>&1 || true
log "Hermes Desktop ${hermes_version} installed. Connect it to your remote Hermes server from inside the app."
