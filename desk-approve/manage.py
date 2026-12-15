"""Explicit local enrollment. Never enroll from network data or edit global PAM policy."""
import runpy
import secrets
import time
import hashlib
import json
import os
from pathlib import Path
import pwd
import re
import subprocess
import sys
import tempfile

SOURCE = Path(__file__).resolve().parent
LIB = Path("/usr/local/lib/desk-approve")
ETC = Path("/etc/desk-approve")
PAM = Path("/etc/pam.d")
UNIT = Path("/etc/systemd/system/desk-approve.service")
MODULE = LIB / "pam_desk.so"
KEY = ETC / "passkey.json"
ASSETS = ("screens.py", "greeter.inc", "pam_desk.c", "check.c", "relay.py", "manage.py", "passkey.py", "index.html", "desk.js", "desk.css")
PROXY = "unix:/run/desk-approve/https"
SERVICES = ("omarchy-login", "omarchy-lock-password")
# Restrict generation to the reviewed Omarchy and Arch PAM stacks.
BASE = (*SERVICES, "greetd", "system-local-login", "system-login", "system-auth")
BASE_HASH = "a81d41ca85028e787e7520e3348dd04c8a7e71d21b4fceb435d9ea90c9efd9c3"
MARK = b"# Managed by arch-setups Desk Approve\n"


def run(*cmd, **kwargs):
    subprocess.run(cmd, check=True, **kwargs)


def identity(user):
    entry = pwd.getpwnam(user)
    host = json.loads(subprocess.check_output(["tailscale", "status", "--json"]))["Self"]["DNSName"].rstrip(".")
    if not 1000 <= entry.pw_uid < 60000 or not re.fullmatch(r"[a-z_][a-z0-9_-]{0,31}", user):
        raise SystemExit("Need a regular desktop user")
    if not re.fullmatch(r"[a-z0-9-]+\.[a-z0-9-]+\.ts\.net", host):
        raise SystemExit("Enroll this computer in Tailscale first")
    return user, host, entry.pw_uid


def atomic(path, data, mode=0o644):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        f.write(data)
        f.flush()
        os.fchmod(f.fileno(), mode)
        os.fsync(f.fileno())
    os.replace(f.name, path)


def stacks(user, host):
    files = {name: (PAM / name).read_bytes() for name in BASE}
    if hashlib.sha256(b"".join(files.values())).hexdigest() != BASE_HASH:
        raise SystemExit("PAM configuration changed. Review the current stacks before enabling Desk Approve.")
    # Inline only the login auth includes so this cannot affect sudo, sshd or tty login.
    # On phone success skip home, unix and authfail. Keep preauth, env and authsucc.
    def auth(name):
        return b"".join(line for line in files[name].splitlines(True) if line.startswith((b"auth ", b"-auth ")))

    chain = auth("system-auth")
    for name in ("system-login", "system-local-login", "greetd"):
        chain = re.sub(rb"(?m)^auth +include +[^\n]+\n", lambda _: chain, auth(name), count=1)
    files[SERVICES[0]] = files[SERVICES[0]].replace(b"auth      include                     greetd\n", chain)
    rule = f"auth [success=3 ignore=ignore open_err=ignore default=die] {MODULE} {user} {host}\n".encode()
    for name in SERVICES:
        if files[name].count(b"-auth      [success=2") != 1:
            raise SystemExit("Unexpected auth configuration")
        files[name] = MARK + files[name].replace(b"-auth      [success=2", rule + b"-auth      [success=2")
    return {name: files[name] for name in SERVICES}


def serve():
    return json.loads(subprocess.check_output(["tailscale", "serve", "status", "--json"])) or {}


def start_proxy():
    status = serve()
    if any(status.get("AllowFunnel", {}).values()):
        raise SystemExit("Refusing active Funnel.")
    if any(addr.endswith(":8443") and web.get("Handlers") == {"/": {"Proxy": PROXY}}
           for addr, web in status.get("Web", {}).items()):
        return False
    if "8443" in status.get("TCP", {}):
        raise SystemExit("Refusing occupied port 8443 or active Funnel. Existing routes were left intact.")
    run("tailscale", "serve", "--bg", "--https=8443", PROXY)
    return True


def stop_proxy():
    status = serve()
    for addr, web in status.get("Web", {}).items():
        if addr.endswith(":8443") and web.get("Handlers") == {"/": {"Proxy": PROXY}}:
            run("tailscale", "serve", "--https=8443", "off")
            return


def stage(user, host, uid):
    if not (ETC / "managed").exists():
        if any(p.exists() or p.is_symlink() for p in (ETC, LIB, UNIT)):
            raise SystemExit("Unmanaged Desk Approve paths already exist")
        ETC.mkdir(mode=0o755)
        atomic(ETC / "managed", MARK)
    if KEY.exists() or any(MARK in (PAM / name).read_bytes() for name in SERVICES):
        raise SystemExit("Already paired or pending recovery. Disable first.")
    stacks(user, host)
    LIB.mkdir(mode=0o755, parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=LIB) as d:
        common = ["cc", "-Wall", "-Wextra", "-Werror", "-O2", "-D_FORTIFY_SOURCE=3",
                  "-fstack-protector-strong", "-Wl,-z,defs,-z,relro,-z,now"]
        run(*common, "-shared", "-fPIC", SOURCE / "pam_desk.c", "-lpam", "-o", Path(d) / MODULE.name)
        run(*common, SOURCE / "check.c", "-lpam", "-o", Path(d) / "check")
        for name in (MODULE.name, "check"):
            atomic(LIB / name, (Path(d) / name).read_bytes(), 0o755)
    for name in ASSETS:
        atomic(LIB / name, (SOURCE / name).read_bytes())
    atomic(UNIT, (SOURCE / UNIT.name).read_bytes())
    atomic(ETC / "relay.env", f"DESK_UID={uid}\nDESK_HOST={host}\n".encode())
    run("systemctl", "daemon-reload")
    print("Staged. Pair locally before using the login screens.")


def enrollment_key(host, user):
    verifier = runpy.run_path(str(LIB / "passkey.py"))
    for _ in range(100):
        if Path(verifier["SOCKET"]).is_socket():
            break
        time.sleep(.05)
    token = secrets.token_hex(24)
    url = f"https://{host}:8443/#pair={token}"
    print("Scan this private QR code in Chrome on your phone within three minutes.", flush=True)
    run("qrencode", "-t", "ANSIUTF8", input=url.encode())
    print(url, flush=True)
    key, fingerprint = verifier["enroll"](host, user, token)
    print("Compare the full SHA-256 with the phone\n" + fingerprint)
    if input("Type the final 12 characters from the phone to confirm > ").strip() != fingerprint[-12:]:
        raise SystemExit("Fingerprint mismatch")
    return key


def ready(user, host, uid):
    if KEY.exists():
        raise SystemExit("Already enrolled. Use --status to inspect the service.")
    stage(user, host, uid)
    created = start_proxy()
    try:
        run("systemctl", "enable", UNIT.name)
        run("systemctl", "restart", UNIT.name)
    except BaseException:
        if created:
            stop_proxy()
        raise
    print(f"Setup page available at https://{host}:8443/ — use --pair to enroll locally.")


def pair(user, host, uid):
    if not sys.stdin.isatty() or KEY.exists() or not (ETC / "managed").exists():
        raise SystemExit("Pair locally after staging, with no existing key")
    if (ETC / "relay.env").read_text() != f"DESK_UID={uid}\nDESK_HOST={host}\n":
        raise SystemExit("Restage for this account first")
    generated = stacks(user, host)
    originals = {name: (PAM / name).read_bytes() for name in SERVICES}
    for name in SERVICES:
        atomic(ETC / (name + ".original"), originals[name])
        atomic(ETC / (name + ".managed"), generated[name])
    running = subprocess.run(["systemctl", "is-active", "--quiet", UNIT.name]).returncode == 0
    started = start_proxy()
    try:
        run("systemctl", "enable", "--now", UNIT.name)
        atomic(KEY, enrollment_key(host, user))
        print(f"Open https://{host}:8443/ on the phone for the two test requests.")
        with tempfile.TemporaryDirectory() as d:
            for name in SERVICES:
                (Path(d) / name).write_text(f"auth required {MODULE} {user} {host}\n")
                print(f"Test {name} — type the complete phone code here, press Enter, then check and approve in Chrome.")
                run(LIB / "check", d, name, user)
        if input("Both signatures verified. Type ENABLE to activate both screens > ") != "ENABLE":
            raise SystemExit("Cancelled")
        if stacks(user, host) != generated:
            raise SystemExit("PAM changed during pairing")
        for name in SERVICES:
            atomic(PAM / name, generated[name])
    except BaseException:
        KEY.unlink(missing_ok=True)
        for name in SERVICES:
            if (PAM / name).read_bytes() == generated[name]:
                atomic(PAM / name, originals[name])
        if not running:
            run("systemctl", "disable", "--now", UNIT.name)
        if started:
            stop_proxy()
        raise
    print("Enabled. Keep this session open until password fallback and phone approval are tested.")


def phone(user, host, uid):
    record = json.loads(KEY.read_bytes())
    if (record["user"], record["host"]) != (user, host):
        raise SystemExit("Pair the current account and PC first")
    for name in SERVICES:
        if (PAM / name).read_bytes() != (ETC / (name + ".managed")).read_bytes():
            raise SystemExit("PAM configuration changed. Review before enabling phone requests.")
    for name in ("pam_desk.c", "passkey.py", "check.c"):
        if (LIB / name).read_bytes() != (SOURCE / name).read_bytes():
            raise SystemExit("Verifier version changed. Review the active pairing before upgrading.")
    assets = [name for name in ASSETS if name not in ("pam_desk.c", "passkey.py", "check.c")]
    targets = [LIB / name for name in assets] + [ETC / "relay.env"]
    backup = {path: path.read_bytes() if path.exists() else None for path in targets}
    hooks = runpy.run_path(str(SOURCE / "screens.py"))
    previous = (ETC / "greetd.managed").exists()
    try:
        for name in assets:
            atomic(LIB / name, (SOURCE / name).read_bytes())
        hooks["enable"](SOURCE, LIB, ETC, atomic, user, host, uid)
        run("systemctl", "restart", UNIT.name)
        for _ in range(100):
            if Path("/run/desk-approve/screen").is_socket():
                print("Phone requests enabled. Greeter changes apply on the next login screen.")
                return
            time.sleep(.05)
        raise SystemExit("No screen socket after service restart")
    except BaseException:
        if not previous:
            hooks["restore"](ETC, LIB)
        for path, data in backup.items():
            if data is None:
                path.unlink(missing_ok=True)
            else:
                atomic(path, data)
        run("systemctl", "restart", UNIT.name)
        raise


def restore_greeter():
    if (ETC / "greetd.managed").exists():
        runpy.run_path(str(SOURCE / "screens.py"))["restore"](ETC, LIB)


def disable(remove):
    if not (ETC / "managed").exists():
        print("Desk Approve is not installed.")
        return
    KEY.unlink(missing_ok=True)
    conflicts = []
    for name in SERVICES:
        current = (PAM / name).read_bytes()
        if MARK in current or str(MODULE).encode() in current:
            if current != (ETC / (name + ".managed")).read_bytes():
                conflicts.append(name)
            else:
                atomic(PAM / name, (ETC / (name + ".original")).read_bytes())
    if UNIT.exists():
        run("systemctl", "disable", "--now", UNIT.name)
    stop_proxy()
    if conflicts:
        raise SystemExit(f"Key revoked. Manually review edited PAM files {conflicts}. Backups in {ETC}.")
    restore_greeter()
    if remove:
        ui = LIB / "ui"
        if ui.is_dir():
            for entry in ui.glob("*.qml"):
                if entry.is_symlink() or entry.name == "greeter.qml":
                    entry.unlink()
            ui.rmdir()
        for name in ("greeter", "greeter.lua", "stock.sha256", *ASSETS, "check", MODULE.name):
            (LIB / name).unlink(missing_ok=True)
        UNIT.unlink(missing_ok=True)
        for name in SERVICES:
            for suffix in (".original", ".managed"):
                (ETC / (name + suffix)).unlink(missing_ok=True)
        (ETC / "relay.env").unlink(missing_ok=True)
        (ETC / "managed").unlink()
        for directory in (LIB, ETC):
            if directory.exists() and not any(directory.iterdir()):
                directory.rmdir()
        run("systemctl", "daemon-reload")
    print("Phone approvals revoked.")


def main():
    action, user = sys.argv[1:]
    if action == "--card":
        host = identity(user)[1]
        template = (SOURCE / "home-assistant.yaml").read_text()
        print(template.replace("pc.example.invalid", host), end="")
        return
    if action == "--check":
        stacks(*identity(user)[:2])
        print("Current PAM layout supported.")
        return
    if os.geteuid() != 0:
        raise SystemExit("Administrator privileges required")
    os.umask(0o022)
    if action in ("--disable", "--remove"):
        disable(action == "--remove")
    elif action in ("--enable", "--ready"):
        if subprocess.run(["/usr/bin/python", "-I", "-c", "from fido2.server import Fido2Server"],
                          stderr=subprocess.DEVNULL).returncode:
            run("/usr/bin/omarchy", "pkg", "add", "python-fido2", "python-cryptography")
        run("/usr/bin/python", "-I", "-c", "from fido2.server import Fido2Server")
        (ready if action == "--ready" else stage)(*identity(user))
    elif action == "--phone":
        phone(*identity(user))
    elif action == "--manual":
        restore_greeter()
        user, host, uid = identity(user)
        atomic(ETC / "relay.env", f"DESK_UID={uid}\nDESK_HOST={host}\n".encode())
        run("systemctl", "restart", UNIT.name)
    elif action == "--pair":
        pair(*identity(user))
    else:
        raise SystemExit("Unknown action")


if __name__ == "__main__":
    main()
