"""Static passkey page and one-shot routing. No login decision or token storage."""
import asyncio
import hashlib
import secrets
import json
import os
import re
import socket
import struct
import sys
import time
from pathlib import Path

TTL = 30
RUNTIME = Path("/run/desk-approve")
STATIC = {b"/": ("index.html", b"text/html; charset=utf-8"),
          b"/desk.js": ("desk.js", b"text/javascript; charset=utf-8"),
          b"/desk.css": ("desk.css", b"text/css; charset=utf-8")}


def now():
    return time.clock_gettime(time.CLOCK_BOOTTIME)


class Relay:
    def __init__(self, uid, host, key=Path("/etc/desk-approve/passkey.json"),
                 greeter_uid=None, owner_hash=None, policy=Path("/etc/desk-approve")):
        self.key = key
        self.uid = uid
        self.host = host
        self.pending = {}
        self.greeter_uid = greeter_uid
        self.owner_hash = owner_hash
        self.policy = policy
        self.screens = {}
        self.next_start = 0

    def configured(self, action):
        if not self.key.is_file():
            return False
        # A distro update may have restored stock PAM. Do not submit a routing
        # code to a password-only stack, where it could count as a bad password.
        try:
            return ((self.policy / (action + ".managed")).read_bytes() ==
                    (self.policy.parent / "pam.d" / action).read_bytes())
        except OSError:
            return False

    async def screen(self, reader, writer):
        try:
            peer = writer.get_extra_info("socket").getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12)
            _, uid, _ = struct.unpack("3i", peer)
            if uid == self.uid:
                action = "omarchy-lock-password"
            elif uid == self.greeter_uid:
                action = "omarchy-login"
            else:
                return
            self.screens[writer] = action
            await reader.read(1)
        except OSError:
            pass
        finally:
            self.screens.pop(writer, None)
            writer.close()

    def available(self):
        if len(self.screens) != 1:
            return None
        writer, action = next(iter(self.screens.items()))
        if writer.is_closing() or not self.configured(action):
            return None
        return action

    async def remote(self, path, body, login):
        if not self.owner_hash:
            return {"manual": True}
        if not login or hashlib.sha256(login).hexdigest() != self.owner_hash:
            return {"error": "identity"}
        action = self.available()
        if path == b"/screen":
            return {"action": action}
        if not action or body.get("action") != action:
            return {"error": "screen"}
        if now() < self.next_start or self.pending:
            return {"error": "busy"}
        writer = next(iter(self.screens))
        code = f"{secrets.randbelow(100000000):08d}"
        self.next_start = now() + 5
        writer.write(code.encode() + b"\n")
        await writer.drain()
        # Wait for the actual PAM process. The relay cannot issue a challenge.
        for _ in range(60):
            request = self.route(b"/request", {"code": code})
            if request and request["action"] == action:
                return request
            await asyncio.sleep(.05)
        return {"error": "busy"}

    async def pam(self, reader, writer):
        try:
            peer = writer.get_extra_info("socket").getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12)
            _, uid, _ = struct.unpack("3i", peer)
            if uid not in (0, self.uid):
                return
            data = json.loads(await asyncio.wait_for(reader.readuntil(b"\n"), 2))
            action, code = data["action"], data["code"]
            if data["host"] != self.host or action not in ("register", "omarchy-login", "omarchy-lock-password"):
                return
            if action != "omarchy-lock-password" and uid != 0:
                return
            if not re.fullmatch(r"[a-f0-9]{48}" if action == "register" else r"[0-9]{8}", code):
                return
            if code in self.pending or len(self.pending) >= 4:
                return
            ttl = 180 if action == "register" else TTL
            self.pending[code] = (data, writer, now() + ttl)
            try:
                await asyncio.wait_for(reader.read(1), ttl)
            finally:
                del self.pending[code]
        except (OSError, KeyError, ValueError, TypeError, asyncio.IncompleteReadError, asyncio.LimitOverrunError):
            pass
        finally:
            writer.close()

    def route(self, path, body):
        code = body["code"]
        item = self.pending.get(code)
        if not item:
            return None
        request, writer, deadline = item
        if now() >= deadline or writer.is_closing():
            return None
        if path == b"/request":
            return request
        if path == b"/cancel" and body.get("challenge") == request["publicKey"]["challenge"]:
            writer.close()
            return {"cancelled": True}
        if path == b"/approve" and body["challenge"] == request["publicKey"]["challenge"]:
            encoded = json.dumps(body["credential"]).encode() + b"\n"
            if len(encoded) <= 16384:
                writer.write(encoded)
                writer.close()
                return {"delivered": True}
        return None

    async def http(self, reader, writer):
        try:
            async with asyncio.timeout(4):
                head = await reader.readuntil(b"\r\n\r\n")
                request, *headers = head[:-4].split(b"\r\n")
                method, path, version = request.split()
                fields = {}
                for header in headers:
                    key, value = header.split(b":", 1)
                    key = key.lower()
                    if key in fields or not re.fullmatch(rb"[a-z0-9-]+", key):
                        return
                    fields[key] = value.strip()
                if version != b"HTTP/1.1" or b"transfer-encoding" in fields:
                    return
                status = b"200 OK"
                if method == b"GET" and path in STATIC:
                    filename, mime = STATIC[path]
                    answer = Path(__file__).with_name(filename).read_bytes()
                    if path == b"/" and not self.key.is_file():
                        answer = answer.replace(b"<body>", b'<body data-setup="pending">', 1)
                elif (method == b"POST" and fields.get(b"origin") == f"https://{self.host}:8443".encode()
                      and fields.get(b"content-type") == b"application/json"):
                    length = int(fields.get(b"content-length", b"0"))
                    if not 0 < length <= 16384:
                        return
                    body = json.loads(await reader.readexactly(length))
                    if not isinstance(body, dict):
                        return
                    if path in (b"/screen", b"/start"):
                        result = await self.remote(path, body, fields.get(b"tailscale-user-login"))
                    else:
                        result = self.route(path, body)
                    if not result:
                        status = b"404 Not Found"
                    mime = b"application/json"
                    answer = json.dumps(result).encode()
                else:
                    return
                writer.write(b"HTTP/1.1 " + status + b"\r\nContent-Type: " + mime +
                             b"\r\nCache-Control: no-store\r\nConnection: close\r\nReferrer-Policy: no-referrer"
                             b"\r\nX-Content-Type-Options: nosniff\r\nX-Frame-Options: DENY"
                             b"\r\nContent-Security-Policy: default-src 'none'; style-src 'self'; script-src 'self';"
                             b" connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"
                             b"\r\nContent-Length: " + str(len(answer)).encode() + b"\r\n\r\n" + answer)
                await writer.drain()
        except (KeyError, ValueError, TypeError, RecursionError, OSError,
                asyncio.IncompleteReadError, asyncio.LimitOverrunError):
            pass
        finally:
            writer.close()


async def main():
    relay = Relay(int(sys.argv[1]), sys.argv[2],
                  greeter_uid=int(os.environ.get("DESK_GREETER_UID", "-1")),
                  owner_hash=os.environ.get("DESK_OWNER_HASH"))
    servers = []
    for name, callback, mode in [("pam", relay.pam, 0o666), ("https", relay.http, 0o600),
                                 ("screen", relay.screen, 0o666)]:
        path = RUNTIME / name
        servers.append(await asyncio.start_unix_server(callback, path, limit=16384))
        os.chmod(path, mode)
    await asyncio.Event().wait()


if __name__ == "__main__":
    asyncio.run(main())
