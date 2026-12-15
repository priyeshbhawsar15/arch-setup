"""Prepare a local greeter with a passkey request listener, preserving the stock launcher."""
from pathlib import Path
import hashlib
import json
import pwd
import subprocess
import tomllib

SPLASH = Path("/usr/share/omarchy/default/splash")
GREETD = Path("/etc/greetd/config.toml")
HASHES = {
    "greeter": "757cc9cf9638491e10bff13a2b578fb920886bdbe6b245f1a78f35d62c5aa82d",
    "greeter.lua": "9e52f7d058907bfb97e4da73f31754eb6be6a1f608d94702771e6340978abf8f",
    "ui/greeter.qml": "7efbf6ad3e183836bee11bfff9a4af5e27350fe0e1422688039e5683ae18092d",
}


def render(src, lib, atomic):
    for name, expected in HASHES.items():
        if hashlib.sha256((SPLASH / name).read_bytes()).hexdigest() != expected:
            raise SystemExit("Greeter version changed. Review the integration before enabling it.")
    template = (SPLASH / "ui/greeter.qml").read_text()
    insert = (src / "greeter.inc").read_text()
    qml = template.replace("  function submit() {", insert + "\n  function submit() {")
    lua = (SPLASH / "greeter.lua").read_text().replace(str(SPLASH / "ui/greeter.qml"), str(lib / "ui/greeter.qml"))
    launcher = (SPLASH / "greeter").read_text().replace(str(SPLASH / "greeter.lua"), str(lib / "greeter.lua"))
    if str(lib / "ui/greeter.qml") not in lua or str(lib / "greeter.lua") not in launcher or insert not in qml:
        raise SystemExit("Unrecognized greeter layout")
    ui = lib / "ui"
    ui.mkdir(exist_ok=True)
    for dep in (SPLASH / "ui").glob("*.qml"):
        if dep.name != "greeter.qml":
            link = ui / dep.name
            if not link.is_symlink():
                link.symlink_to(dep)
    atomic(ui / "greeter.qml", qml.encode())
    atomic(lib / "greeter.lua", lua.encode())
    checks = "".join(f"{digest}  {SPLASH / name}\n" for name, digest in HASHES.items())
    atomic(lib / "stock.sha256", checks.encode())
    guard = f"""#!/bin/bash
if ! /usr/bin/sha256sum --status -c {lib}/stock.sha256 || ! test -f /etc/desk-approve/passkey.json; then
    exec {SPLASH}/greeter "$@"
fi
"""
    atomic(lib / "greeter", (guard + launcher).encode(), 0o755)
    subprocess.run(["/usr/bin/bash", "-n", lib / "greeter"], check=True)


def enable(src, lib, etc, atomic, user, host, uid):
    original = GREETD.read_bytes()
    stock = f"{SPLASH}/greeter {user}"
    command = f"{lib}/greeter {user}"
    if (etc / "greetd.managed").exists() and original == (etc / "greetd.managed").read_bytes():
        original = (etc / "greetd.original").read_bytes()
    conf = tomllib.loads(original.decode())
    if ("initial_session" in conf or conf.get("general", {}).get("service") != "omarchy-login"
            or conf.get("default_session") != {"command": stock, "user": "greeter"}
            or original.count(stock.encode()) != 1):
        raise SystemExit("Unrecognized greetd configuration. Existing configuration preserved.")
    managed = original.replace(stock.encode(), command.encode())
    if GREETD.read_bytes() not in (original, managed):
        raise SystemExit("Greeter edited during setup")
    state = json.loads(subprocess.check_output(["tailscale", "status", "--json"]))
    owner = state["User"][str(state["Self"]["UserID"])]["LoginName"]
    if not owner or state["Self"].get("Tags"):
        raise SystemExit("A user-owned Tailscale device is required")
    owner_hash = hashlib.sha256(owner.encode()).hexdigest()
    greeter = pwd.getpwnam("greeter").pw_uid
    env = f"DESK_UID={uid}\nDESK_HOST={host}\nDESK_GREETER_UID={greeter}\nDESK_OWNER_HASH={owner_hash}\n"
    render(src, lib, atomic)
    atomic(etc / "greetd.original", original)
    atomic(etc / "greetd.managed", managed)
    atomic(etc / "relay.env", env.encode())
    atomic(GREETD, managed)


def restore(etc, lib):
    saved = etc / "greetd.managed"
    if not saved.exists():
        return
    current = GREETD.read_bytes()
    if current == saved.read_bytes():
        (etc / "greetd.original").replace(GREETD)
    elif str(lib / "greeter").encode() in current:
        raise SystemExit("Greeter manually edited. Review /etc/desk-approve/greetd.original before removal.")
    saved.unlink()
    (etc / "greetd.original").unlink(missing_ok=True)
