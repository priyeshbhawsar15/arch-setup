#!/usr/bin/env python3
# Managed by arch-setups: screen-share picker for xdg-desktop-portal-hyprland (install-hyperhdr.sh).
"""Answer HyperHDR's screen-share requests with the main OLED; show the normal picker for anything else.

xdph runs its picker whenever a screen-cast request carries no usable restore token. HyperHDR loses
its token whenever a capture fails to start (each token is single-use), and then retries every
~14 s, so without this every retry opened a dialog. xdph does not tell the picker who is asking, so
this reads the pending portal requests: the request path names the caller's D-Bus connection, and
the connection's PID identifies the process. Only when HyperHDR is the sole screen-sharing app with a
pending request is the OLED picked automatically; in every other or ambiguous case the regular
picker opens, so browser and call screen sharing stay interactive.
"""
import json
import os
import re
import shutil
import subprocess
import sys

MAIN_MONITOR = "Microstep MAG321UP"
HYPERHDR = "/usr/bin/hyperhdr"
PICKERS = ("hyprland-preview-share-picker", "hyprland-share-picker")
PORTAL = "org.freedesktop.portal.Desktop"
OBJECT = re.compile(r"/org/freedesktop/portal/desktop/(request|session)/(\d+_\d+)/[^/]+")


def run(*cmd):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=2, check=True).stdout


def portal_objects():
    """Senders with a pending request, and senders holding a portal session (screen-sharing apps)."""
    pending, sessions = set(), set()
    for line in run("busctl", "--user", "tree", "--list", PORTAL).split():
        match = OBJECT.fullmatch(line)
        if match:
            (pending if match[1] == "request" else sessions).add(":" + match[2].replace("_", "."))
    return pending, sessions


def is_hyperhdr(sender):
    """True only for the packaged binary running in the user's hyperhdr.service. The process name is
    not checked because any program can set it; the systemd cgroup and the executable path cannot be
    changed by the caller, and a Flatpak app reaches D-Bus through a proxy with another PID."""
    pid = run("busctl", "--user", "call", "org.freedesktop.DBus", "/org/freedesktop/DBus",
              "org.freedesktop.DBus", "GetConnectionUnixProcessID", "s", sender).split()[1]
    with open(f"/proc/{pid}/cgroup") as cgroup:
        in_unit = any(line.rstrip().endswith("/app.slice/hyperhdr.service") for line in cgroup)
    return in_unit and os.readlink(f"/proc/{pid}/exe") == HYPERHDR \
        and not os.path.exists(f"/proc/{pid}/root/.flatpak-info")


def hyperhdr_is_asking():
    pending, sessions = portal_objects()
    asking = {sender for sender in pending if is_hyperhdr(sender)}
    others = {sender for sender in pending - asking if sender in sessions}
    return bool(asking) and not others


def main_output():
    monitors = json.loads(run("hyprctl", "monitors", "-j"))
    return next(m["name"] for m in monitors if m.get("description", "").startswith(MAIN_MONITOR))


def main():
    try:
        if hyperhdr_is_asking():
            # "r" lets xdph issue a restore token, so HyperHDR's next start needs no picker at all.
            print(f"[SELECTION]r/screen:{main_output()}")
            return 0
    except (OSError, ValueError, IndexError, KeyError, StopIteration, subprocess.SubprocessError):
        pass  # anything unexpected: let the user choose
    for picker in PICKERS:
        path = shutil.which(picker)
        if path:
            os.execv(path, [path, *sys.argv[1:]])
    print("[XDPH_PICKER_ERROR] no screen-share picker installed", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
