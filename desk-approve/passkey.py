"""Verifier run by PAM in isolated Python. The web relay never decides authentication."""
import hashlib
import inspect
import json
import os
from pathlib import Path
import secrets
import socket
import sys
import time

from fido2 import server
from fido2.utils import websafe_decode, websafe_encode
from fido2.webauthn import (
    AttestedCredentialData, AuthenticationResponse, PublicKeyCredentialRpEntity,
    PublicKeyCredentialUserEntity, RegistrationResponse, ResidentKeyRequirement,
    UserVerificationRequirement,
)

SOCKET = "/run/desk-approve/pam"
KEY = Path("/etc/desk-approve/passkey.json")
UV = UserVerificationRequirement.REQUIRED
LIMIT = 16384


def now():
    return time.clock_gettime(time.CLOCK_BOOTTIME)


def relying_party(host):
    origin = f"https://{host}:8443"
    # Arch ships both 2.2 and newer versions. Also check raw client data below.
    extra = {}
    if "verify_top_origin" in inspect.signature(server.Fido2Server).parameters:
        extra["verify_top_origin"] = server.reject_cross_origin
    rp = server.Fido2Server(PublicKeyCredentialRpEntity(id=host, name="Desk Approve"),
                            verify_origin=lambda value: value == origin, **extra)
    rp.allowed_algorithms = [param for param in rp.allowed_algorithms if param.alg == -7]
    return rp


def exchange(request, seconds):
    deadline = now() + seconds
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as stream:
        stream.settimeout(2)
        stream.connect(SOCKET)
        stream.sendall(json.dumps(request).encode() + b"\n")
        stream.settimeout(max(0, deadline - now()))
        with stream.makefile("rb") as source:
            line = source.readline(LIMIT + 1)
    if len(line) > LIMIT or not line.endswith(b"\n") or now() >= deadline:
        raise ValueError("Expired or incomplete response")
    return json.loads(line)


def check_client(response):
    data = json.loads(bytes(response.response.client_data))
    if data.get("crossOrigin", False) is not False or "topOrigin" in data:
        raise ValueError("Cross-origin ceremony")
    flags = (response.response.authenticator_data if isinstance(response, AuthenticationResponse)
             else response.response.attestation_object.auth_data).flags
    if flags & 16 and not flags & 8:
        raise ValueError("Invalid backup flags")


def enroll(host, user, code):
    rp = relying_party(host)
    handle = secrets.token_bytes(32)
    options, state = rp.register_begin(
        PublicKeyCredentialUserEntity(id=handle, name=user, display_name=user),
        user_verification=UV, resident_key_requirement=ResidentKeyRequirement.REQUIRED)
    response = RegistrationResponse.from_dict(exchange(
        dict(options, code=code, action="register", user=user, host=host), 180))
    check_client(response)
    data = rp.register_complete(state, response).credential_data
    if not data or data.credential_id != response.raw_id or data.public_key[3] != -7:
        raise ValueError("Unexpected registration")
    fingerprint = hashlib.sha256(response.response.attestation_object).hexdigest()
    record = dict(host=host, user=user, handle=websafe_encode(handle), credential=websafe_encode(data))
    return json.dumps(record).encode(), fingerprint


def authenticate(host, user, action, code):
    initial = KEY.read_bytes()
    record = json.loads(initial)
    if (record["host"], record["user"]) != (host, user):
        raise ValueError("Unexpected account")
    credential = AttestedCredentialData(websafe_decode(record["credential"]))
    rp = relying_party(host)
    context = json.dumps([host, user, action, code]).encode()
    nonce = hashlib.sha256(b"desk-v2" + context + secrets.token_bytes(32)).digest()
    options, state = rp.authenticate_begin([credential], user_verification=UV, challenge=nonce)
    deadline = now() + 30
    response = AuthenticationResponse.from_dict(exchange(
        dict(options, code=code, action=action, user=user, host=host), 30))
    check_client(response)
    if response.response.user_handle not in (None, websafe_decode(record["handle"])):
        raise ValueError("Incorrect user handle")
    rp.authenticate_complete(state, [credential], response)
    if now() >= deadline or KEY.read_bytes() != initial:
        raise ValueError("Expired or revoked")


if __name__ == "__main__":
    try:
        host, user, action = sys.argv[1:]
        code = sys.stdin.buffer.read(8)
        if len(code) != 8 or not code.isdigit() or action not in ("omarchy-login", "omarchy-lock-password"):
            raise ValueError("Invalid transaction")
        authenticate(host, user, action, code.decode())
    except Exception:
        sys.exit(1)
    os.write(1, b"verified")
