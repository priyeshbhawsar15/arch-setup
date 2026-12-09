#!/bin/bash
# Replace Omarchy's stock OWE package with owe-span, built from the personal
# fork at a pinned commit (span groups, [render] audio), and keep this setup's
# keys in ~/.config/owe/config.toml. See SCRIPTS.md and PLUGINS.md.
set -euo pipefail
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/lib.sh"
feature_lifecycle "$0" "$@"

source_url="https://github.com/priyeshbhawsar15/owe.git"
pin="b3df1e5d86969b929830ac8c11ae009da74c75a2"
package_dir="$SCRIPT_DIR/packaging/owe-span"
layout="${ARCH_SETUPS_MONITOR_LAYOUT:-$SCRIPT_DIR/monitor-layout.json}"
owe_config="${XDG_CONFIG_HOME:-$HOME/.config}/owe/config.toml"
build_dir="${XDG_CACHE_HOME:-$HOME/.cache}/arch-setups/owe-span"
config_tool=(python3 "$SCRIPT_DIR/owe/owe-config.py" --layout "$layout" --config "$owe_config")

pkgbuild_value() { sed -n "s/^$1=//p" "$package_dir/PKGBUILD"; }
want_version="$(pkgbuild_value pkgver)-$(pkgbuild_value pkgrel)"
[[ "$(pkgbuild_value _commit)" == "$pin" ]] || { log 'PKGBUILD and installer pins differ.' >&2; exit 1; }

installed_version() { pacman -Q owe-span 2>/dev/null | awk '{print $2}'; }

# pacman's --ask 4 answers its package-conflict question with yes, so the
# swap between owe and owe-span happens in one transaction. omarchy pkg add
# runs --noconfirm, which answers that question no, so it cannot swap them.
swap_packages() { run_privileged pacman --ask 4 "$@"; }

restart_owe() {
  # The pacman hook restarts owed on upgrades; a swap is an install, not one.
  systemctl --user try-restart owed.service >/dev/null 2>&1 || true
}

reload_owe() { owe reload-config >/dev/null 2>&1 || true; }

case "${1:-}" in
  --disable|--remove)
    if [[ "$1" == --remove && -e "$owe_config" ]]; then
      log "Backed up OWE config: $(backup_feature_paths owe-span-remove "$owe_config")"
    fi
    "${config_tool[@]}" --clear
    if [[ -n "$(installed_version)" ]]; then
      swap_packages -S --needed owe
      restart_owe
    fi
    reload_owe
    log 'Stock OWE is back; span groups are no longer drawn.'
    exit 0 ;;
  ''|--enable) ;;
  *) log "Usage: $0 [--enable|--disable|--remove]" >&2; exit 2 ;;
esac

((EUID != 0)) || { log 'Run as the normal desktop user.' >&2; exit 1; }
require_omarchy

if [[ "$(installed_version)" == "$want_version" ]] && "${config_tool[@]}" --check; then
  log 'owe-span is already installed.'
  exit 0
fi

if [[ "$(installed_version)" != "$want_version" ]]; then
  omarchy pkg add base-devel git meson ninja
  rm -rf -- "$build_dir"
  mkdir -p -- "$build_dir"
  cp -- "$package_dir/PKGBUILD" "$package_dir/90-owe-restart.hook" "$package_dir/package-restart" "$build_dir/"
  (cd -- "$build_dir" && makepkg --force --cleanbuild --noconfirm)
  package="$(find "$build_dir" -maxdepth 1 -name "owe-span-$want_version-*.pkg.tar.zst" -print -quit)"
  [[ -n "$package" ]] || { log 'makepkg produced no owe-span package.' >&2; exit 1; }
  swap_packages -U "$package"
  restart_owe
fi

"${config_tool[@]}" --write
reload_owe
log "Installed owe-span $want_version with span groups from $(basename -- "$layout")."
