"""Actual libpam client, disposable key, synthetic service directory. No live login changes."""
import asyncio
import importlib.util
import hashlib
import json
import sys
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from contextlib import ExitStack
import unittest
from unittest.mock import patch

try:
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    from fido2.webauthn import AttestedCredentialData
    from fido2.cose import ES256
    from fido2.utils import websafe_encode
except ImportError:
    ec = None

SRC = Path(__file__).resolve().parents[1] / "desk-approve"


def load(name):
    spec = importlib.util.spec_from_file_location(name, SRC / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


relay = load("relay")
manage = load("manage")
screens = load("screens")
LOCK = "omarchy-lock-password"
LOGIN = "omarchy-login"
CODE = "12345678"
HOST = "pc.example.com"
ORIGIN = "https://" + HOST + ":8443"


@unittest.skipUnless(ec and shutil.which("cc") and Path("/usr/include/security/pam_appl.h").exists(),
                     "requires libpam headers, gcc and python-fido2")
class DeskTests(unittest.IsolatedAsyncioTestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.base = Path(cls.tmp.name)
        cls.key = ec.generate_private_key(ec.SECP256R1())
        cls.sock = cls.base / "pam"
        cls.phone = cls.base / "key.pem"
        cls.credential = AttestedCredentialData.create(bytes(16), b"cred",
                                                       ES256.from_cryptography_key(cls.key.public_key()))
        cls.record = json.dumps(dict(host=HOST, user="tester", handle=websafe_encode(b"tester"),
                                     credential=websafe_encode(cls.credential))).encode()
        cls.helper = cls.base / "passkey.py"
        cls.helper.write_text((SRC / "passkey.py").read_text()
                              .replace("/etc/desk-approve/passkey.json", str(cls.phone))
                              .replace("/run/desk-approve/pam", str(cls.sock)))
        cls.module = cls.base / "desk.so"
        flags = ["cc", "-Werror", "-Wall", "-Wextra", "-D_FORTIFY_SOURCE=3", "-O2"]
        subprocess.run([*flags, "-shared", "-fPIC", f'-DDESK_PYTHON="{sys.executable}"',
                        f'-DDESK_VERIFIER="{cls.helper}"', SRC / "pam_desk.c", "-o", cls.module,
                        "-lpam"], check=True)
        subprocess.run([*flags, SRC / "check.c", "-o", cls.base / "check", "-lpam"], check=True)
        for name in (LOGIN, LOCK, "other"):
            (cls.base / name).write_text(f"auth required {cls.module} tester pc.example.com\n")

    async def asyncSetUp(self):
        self.phone.write_bytes(self.record)
        self.policy = self.base / "policy"
        self.policy.mkdir(exist_ok=True)
        (self.base / "pam.d").mkdir(exist_ok=True)
        for name in (LOCK, LOGIN):
            (self.policy / (name + ".managed")).write_text(name)
            (self.base / "pam.d" / name).write_text(name)
        self.relay = relay.Relay(os.getuid(), HOST, self.phone, greeter_uid=953, policy=self.policy)
        self.screen_server = await asyncio.start_unix_server(self.relay.screen, self.base / "screen")
        self.pam = await asyncio.start_unix_server(self.relay.pam, self.sock)
        self.https = await asyncio.start_unix_server(self.relay.http, self.base / "https")

    async def asyncTearDown(self):
        for server in (self.pam, self.https, self.screen_server):
            server.close()
            await server.wait_closed()

    async def send(self, path, data, mime=b"application/json", origin=ORIGIN):
        reader, writer = await asyncio.open_unix_connection(self.base / "https")
        body = json.dumps(data).encode()
        writer.write(b"POST /" + path + b" HTTP/1.1\r\nOrigin: " + origin.encode() +
                     b"\r\nContent-Type: " + mime + b"\r\nContent-Length: " +
                     str(len(body)).encode() + b"\r\n\r\n" + body)
        await writer.drain()
        data = await asyncio.wait_for(reader.read(), 2)
        writer.close()
        await writer.wait_closed()
        return json.loads(data.split(b"\r\n\r\n")[-1]) if data else None

    async def client(self, service=LOCK, user="tester", code=CODE):
        p = await asyncio.create_subprocess_exec(self.base / "check", self.base, service, user,
                                                stdin=subprocess.PIPE, stderr=subprocess.PIPE)
        self.addCleanup(lambda: p.kill() if p.returncode is None else None)
        p.stdin.write(b"phone" + code.encode() + b"\n")
        p.stdin.close()
        return p

    async def begin(self, service=LOCK):
        p = await self.client(service)
        for _ in range(100):
            if CODE in self.relay.pending:
                break
            await asyncio.sleep(.01)
        message = await self.send(b"request", {"code": CODE})
        self.assertIsNotNone(message)
        self.assertEqual(message["action"], service)
        self.assertEqual(message["publicKey"]["userVerification"], "required")
        return p, message

    def proof(self, message, key=None, origin=ORIGIN, flags=5, host=HOST, cross=False, kind="webauthn.get"):
        challenge = message["publicKey"]["challenge"]
        client = json.dumps(dict(type=kind, origin=origin, challenge=challenge, crossOrigin=cross)).encode()
        auth = hashlib.sha256(host.encode()).digest() + bytes([flags]) + bytes(4)
        signature = (key or self.key).sign(auth + hashlib.sha256(client).digest(), ec.ECDSA(hashes.SHA256()))
        response = dict(clientDataJSON=websafe_encode(client), authenticatorData=websafe_encode(auth),
                        signature=websafe_encode(signature), userHandle=websafe_encode(b"tester"))
        return dict(code=CODE, challenge=challenge, credential=dict(rawId=websafe_encode(b"cred"),
                    id=websafe_encode(b"cred"), type="public-key", response=response))

    async def attach_screen(self, uid):
        with patch.object(relay.struct, "unpack", return_value=(100, uid, 0)):
            reader, writer = await asyncio.open_unix_connection(self.base / "screen")
            await asyncio.sleep(.02)
        self.addCleanup(writer.close)
        return reader, writer

    async def test_screen_constraints_and_cancellation(self):
        login = b"owner@example.org"
        self.relay.owner_hash = hashlib.sha256(login).hexdigest()
        start = lambda owner: self.relay.remote(b"/start", {"action": LOCK}, owner)
        self.assertEqual(await start(login), {"error": "screen"})
        reader, writer = await self.attach_screen(os.getuid())
        self.assertEqual(await start(b"other"), {"error": "identity"})
        self.assertEqual(await self.relay.remote(b"/start", {"action": LOGIN}, login), {"error": "screen"})
        other, second = await self.attach_screen(953)
        self.assertEqual(await start(login), {"error": "screen"})
        second.close()
        await asyncio.sleep(.02)
        self.assertEqual(self.relay.available(), LOCK)
        task = asyncio.create_task(start(login))
        code = (await asyncio.wait_for(reader.readline(), 1)).decode().strip()
        self.assertRegex(code, "^[0-9]{8}$")
        self.assertEqual(await start(login), {"error": "busy"})
        proc = await self.client(code=code)
        msg = await task
        self.assertEqual(msg["action"], LOCK)
        self.assertIsNone(await self.send(b"cancel", {"code": code, "challenge": "wrong"}))
        self.assertEqual(await self.send(b"cancel", {"code": code, "challenge": msg["publicKey"]["challenge"]}),
                         {"cancelled": True})
        self.assertEqual(await asyncio.wait_for(proc.wait(), 2), 1)
        (self.base / "pam.d" / LOCK).write_text("stock")
        self.assertIsNone(self.relay.available())
        writer.close()

    async def test_verified_once_and_nonce_replay_denied(self):
        p, msg = await self.begin()
        proof = self.proof(msg)
        self.assertEqual(await self.send(b"approve", proof), {"delivered": True})
        self.assertEqual(await asyncio.wait_for(p.wait(), 3), 0)
        self.assertIsNone(await self.send(b"approve", proof))
        p, fresh = await self.begin()
        self.assertNotEqual(msg, fresh)
        self.assertIsNone(await self.send(b"approve", proof))
        proof["challenge"] = fresh["publicKey"]["challenge"]
        await self.send(b"approve", proof)
        self.assertEqual(await asyncio.wait_for(p.wait(), 3), 1)

    async def test_invalid_passkey_assertions(self):
        for args in [dict(key=ec.generate_private_key(ec.SECP256R1())), dict(flags=1), dict(flags=4),
                     dict(origin="https://" + HOST), dict(host="example.com"), dict(cross=True),
                     dict(kind="webauthn.create")]:
            with self.subTest(args=args):
                p, msg = await self.begin()
                await self.send(b"approve", self.proof(msg, **args))
                self.assertEqual(await asyncio.wait_for(p.wait(), 3), 1)

    async def test_expiry_wrong_code_duplicate_and_malformed(self):
        with patch.object(relay, "TTL", 0.8):
            p, msg = await self.begin()
            other = await self.client()
            self.assertEqual(await asyncio.wait_for(other.wait(), 3), 1)
            self.assertIsNone(await self.send(b"request", {"code": "87654321"}))
            self.assertIsNone(await self.send(b"request", {"code": CODE}, b"text/plain"))
            self.assertIsNone(await self.send(b"request", {"code": CODE}, origin="https://" + HOST))
            self.assertIsNone(await self.send(b"approve", {"code": CODE}))
            self.assertEqual(await asyncio.wait_for(p.wait(), 3), 1)
            self.assertIsNone(await self.send(b"approve", self.proof(msg)))

    @unittest.skipUnless(importlib.util.find_spec("playwright") and shutil.which("chromium"),
                         "optional Chromium virtual authenticator integration")
    async def test_browser_registration_and_both_screens(self):
        from playwright.async_api import async_playwright
        import runpy
        from urllib.parse import urlsplit

        async def transport(route):
            req = route.request
            url = urlsplit(req.url)
            if url.netloc != HOST + ":8443":
                await route.abort()
                return
            reader, writer = await asyncio.open_unix_connection(self.base / "https")
            body = req.post_data_buffer or b""
            headers = [f"{req.method} {url.path} HTTP/1.1", f"Content-Length: {len(body)}"]
            headers.append("Tailscale-User-Login: owner@example.org")
            for name in ("origin", "content-type"):
                if name in req.headers:
                    headers.append(name + ": " + req.headers[name])
            writer.write(("\r\n".join(headers) + "\r\n\r\n").encode() + body)
            await writer.drain()
            output = await reader.read()
            writer.close()
            await writer.wait_closed()
            head, data = output.split(b"\r\n\r\n")
            first, *fields = head.decode().split("\r\n")
            await route.fulfill(status=int(first.split()[1]), body=data,
                                headers=dict(f.split(": ", 1) for f in fields))

        async with async_playwright() as pw:
            browser = await pw.chromium.launch(executable_path=shutil.which("chromium"), headless=True)
            try:
                page = await browser.new_page(viewport={"width": 360, "height": 780})
                page.set_default_timeout(5000)
                await page.route("**/*", transport)
                session = await page.context.new_cdp_session(page)
                await session.send("WebAuthn.enable")
                await session.send("WebAuthn.addVirtualAuthenticator", {"options": {
                    "protocol": "ctap2", "transport": "internal", "hasResidentKey": True,
                    "hasUserVerification": True, "isUserVerified": True,
                    "automaticPresenceSimulation": True}})
                self.phone.unlink()
                await page.goto(ORIGIN + "/")
                await page.get_by_text("Pair your phone first").wait_for()
                self.assertEqual(await page.locator("#value").inner_text(), "./install-desk-approve.sh --pair")
                token = os.urandom(24).hex()
                with patch.object(relay.struct, "unpack", return_value=(100, 0, 0)):
                    enroll = runpy.run_path(str(self.helper))["enroll"]
                    task = asyncio.create_task(asyncio.to_thread(enroll, HOST, "tester", token))
                    for _ in range(100):
                        if token in self.relay.pending or task.done():
                            break
                        await asyncio.sleep(.01)
                if task.done():
                    await task
                self.assertIn(token, self.relay.pending)
                try:
                    await page.goto(ORIGIN + "/#pair=" + token)
                    await page.get_by_text("Check setup").click()
                    await page.get_by_text("Create passkey", exact=True).click()
                    await page.get_by_text("Compare fingerprints").wait_for()
                    key, fingerprint = await task
                    self.assertEqual(await page.locator("#value").inner_text(), fingerprint)
                    self.phone.write_bytes(key)
                finally:
                    if token in self.relay.pending:
                        self.relay.pending[token][1].close()
                for screen, title in [(LOCK, "Unlock the desktop?"), (LOGIN, "Sign in to the PC?")]:
                    await page.goto(ORIGIN + "/")
                    code = (await page.locator("#value").inner_text()).removeprefix("phone")
                    with patch.object(relay.struct, "unpack", return_value=(100, 0, 0)):
                        proc = await self.client(screen, code=code)
                        for _ in range(100):
                            if code in self.relay.pending:
                                break
                            await asyncio.sleep(.01)
                    await page.get_by_text("Check request", exact=True).click()
                    await page.get_by_text(title).wait_for()
                    await page.get_by_text("Approve with passkey", exact=True).click()
                    await page.get_by_text("Response sent").wait_for()
                    self.assertEqual(await asyncio.wait_for(proc.wait(), 3), 0)
                self.relay.owner_hash = hashlib.sha256(b"owner@example.org").hexdigest()
                for screen, title in [(LOCK, "Unlock the desktop?"), (LOGIN, "Sign in to the PC?")]:
                    self.relay.next_start = 0
                    reader, writer = await self.attach_screen(os.getuid() if screen == LOCK else 953)
                    await page.goto(ORIGIN + "/")
                    await page.get_by_text(title).wait_for()
                    self.assertFalse(await page.locator("#value").is_visible())
                    await page.get_by_text("Approve with passkey", exact=True).click()
                    code = (await asyncio.wait_for(reader.readline(), 2)).decode().strip()
                    with patch.object(relay.struct, "unpack", return_value=(100, 0, 0)):
                        proc = await self.client(screen, code=code)
                        for _ in range(100):
                            if code in self.relay.pending:
                                break
                            await asyncio.sleep(.01)
                    await page.get_by_text("Response sent").wait_for()
                    self.assertEqual(await asyncio.wait_for(proc.wait(), 3), 0)
                    writer.close()
                    await asyncio.sleep(.02)
            finally:
                await browser.close()

    async def test_normal_password_passed_to_fallback_module_only(self):
        # Stand in for pam_unix and use a dummy token. No system user is queried.
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            fixture = d / "fixture.c"
            fixture.write_text("""
                #include <security/pam_modules.h>
                #include <string.h>
                int pam_sm_authenticate(pam_handle_t *p, int f, int n, const char **a) {
                    const void *token = NULL;
                    return pam_get_item(p, PAM_AUTHTOK, &token) == PAM_SUCCESS &&
                           token && !strcmp(token, "dummy12345678") ? PAM_SUCCESS : PAM_AUTH_ERR;
                }
            """)
            subprocess.run(["cc", "-shared", "-fPIC", fixture, "-lpam", "-o", d / "fixture.so"], check=True)
            (d / "client.c").write_text((SRC / "check.c").read_text().replace('"phone"', '"dummy"'))
            subprocess.run(["cc", d / "client.c", "-lpam", "-o", d / "client"], check=True)
            (d / LOCK).write_text(
                f"auth [success=3 ignore=ignore open_err=ignore default=die] {self.module} tester pc.example.com\n"
                "auth [success=2 default=ignore] pam_deny.so\n"
                f"auth [success=1 default=bad] {d}/fixture.so\n"
                "auth [default=die] pam_deny.so\nauth required pam_permit.so\n")
            for password, expected in ((b"dummy12345678", 0), (b"dummy98765432", 1)):
                result = subprocess.run([d / "client", d, LOCK, "tester"], input=password + b"\n",
                                        capture_output=True, timeout=3)
                self.assertEqual(result.returncode, expected, result.stderr)
                self.assertFalse(self.relay.pending)

    async def test_scope_and_peer_identity(self):
        for service, user in [(LOCK, "another"), ("other", "tester")]:
            p = await self.client(service, user)
            self.assertEqual(await asyncio.wait_for(p.wait(), 2), 1)
        if os.getuid() != 0:
            p = await self.client(LOGIN)
            self.assertEqual(await asyncio.wait_for(p.wait(), 2), 1)
        self.assertFalse(self.relay.pending)

    async def test_login_signature_with_simulated_root_peer(self):
        with patch.object(relay.struct, "unpack", return_value=(100, 0, 0)):
            p, msg = await self.begin(LOGIN)
        await self.send(b"approve", self.proof(msg))
        self.assertEqual(await asyncio.wait_for(p.wait(), 2), 0)


class InstallerTests(unittest.TestCase):
    def test_reviewed_services_retain_security_checks(self):
        if not all((manage.PAM / name).exists() for name in manage.BASE):
            self.skipTest("requires Omarchy's reviewed PAM layout")
        try:
            stacks = manage.stacks("tester", "pc.net.ts.net")
        except SystemExit:
            self.skipTest("not the supported Omarchy version")
        for data in stacks.values():
            self.assertLess(data.index(b"preauth"), data.index(b"pam_desk.so"))
            self.assertLess(data.index(b"pam_desk.so"), data.index(b"pam_unix.so"))
            self.assertLess(data.index(b"authfail"), data.index(b"authsucc"))
            self.assertEqual(data.count(b"pam_desk.so"), 1)
        for expected in (b"pam_shells.so", b"pam_securetty.so", b"pam_nologin.so",
                         b"account   include                     greetd",
                         b"session   include                     greetd"):
            self.assertIn(expected, stacks[LOGIN])

    @unittest.skipUnless(screens.SPLASH.is_dir(), "requires Omarchy's login screen")
    def test_installed_greeter_is_reviewed_and_adapts(self):
        # Fails after an Omarchy update changes the greeter: phone sign-in then
        # falls back to the stock login screen until the change is reviewed.
        with tempfile.TemporaryDirectory() as tmp:
            lib = Path(tmp)
            screens.render(SRC, lib, manage.atomic)
            self.assertIn("/run/desk-approve/screen", (lib / "ui/greeter.qml").read_text())
            self.assertIn(f"quickshell --path {lib}/ui/greeter.qml", (lib / "greeter.lua").read_text())
            self.assertIn(f"--config {lib}/greeter.lua", (lib / "greeter").read_text())
            subprocess.run(["/usr/bin/sha256sum", "--status", "-c", lib / "stock.sha256"], check=True)

    def test_unknown_stack_refused(self):
        with tempfile.TemporaryDirectory() as d, patch.object(manage, "PAM", Path(d)):
            for name in manage.BASE:
                (Path(d) / name).write_text("unreviewed")
            with self.assertRaises(SystemExit):
                manage.stacks("tester", "pc.net.ts.net")

    def test_revocation_restores_only_unchanged_pam_files(self):
        with tempfile.TemporaryDirectory() as tmp, ExitStack() as patches:
            d = Path(tmp)
            for name, path in {"ETC": d, "PAM": d, "KEY": d / "passkey.json", "UNIT": d / "unit"}.items():
                patches.enter_context(patch.object(manage, name, path))
            patches.enter_context(patch.object(manage, "stop_proxy"))
            (d / "managed").touch()
            manage.KEY.touch()
            for name in manage.SERVICES:
                (d / name).write_bytes(manage.MARK)
                (d / (name + ".managed")).write_bytes(manage.MARK)
                (d / (name + ".original")).write_bytes(b"original")
            (d / LOGIN).write_bytes(manage.MARK + b"manual edit")
            with self.assertRaises(SystemExit):
                manage.disable(False)
            self.assertFalse(manage.KEY.exists())
            self.assertEqual((d / LOCK).read_bytes(), b"original")
            self.assertEqual((d / LOGIN).read_bytes(), manage.MARK + b"manual edit")

    def test_pairing_reuses_setup_route(self):
        status = {"TCP": {"8443": {"HTTPS": True}}, "Web": {
            HOST + ":8443": {"Handlers": {"/": {"Proxy": manage.PROXY}}}}}
        with patch.object(manage, "serve", return_value=status), patch.object(manage, "run") as run:
            self.assertFalse(manage.start_proxy())
            status["AllowFunnel"] = {HOST + ":8443": True}
            with self.assertRaises(SystemExit):
                manage.start_proxy()
            run.assert_not_called()

    def test_unrelated_proxy_preserved(self):
        status = {"TCP": {"8443": {"HTTPS": True}}, "Web": {
            "pc.net.ts.net:8443": {"Handlers": {"/": {"Proxy": "http://localhost:3773"}}}}}
        with patch.object(manage, "serve", return_value=status), patch.object(manage, "run") as run:
            with self.assertRaises(SystemExit):
                manage.start_proxy()
            manage.stop_proxy()
            run.assert_not_called()
