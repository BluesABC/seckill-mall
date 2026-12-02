"""Verify admin enrollment and one-time codes against an isolated HTTPS stack."""
import base64
import hashlib
import hmac
import json
import os
import ssl
import struct
import subprocess
import time
import urllib.error
import urllib.request

BASE = os.environ.get("SHOP_BASE_URL", "https://127.0.0.1:18443")
TLS = ssl.create_default_context(cafile=os.environ.get("SHOP_TEST_CA", "build/wsl/auth-tls/cert.pem"))
CREDS = {"username": os.environ.get("MALL_ADMIN_USERNAME", "admin"),
         "password": os.environ["MALL_ADMIN_PASSWORD"]}


def call(path, body=None, token=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    req = urllib.request.Request(BASE + path, data=None if body is None else json.dumps(body).encode(),
                                 headers=headers)
    try:
        response = urllib.request.urlopen(req, context=TLS, timeout=12)
    except urllib.error.HTTPError as failure:
        return failure.code, json.load(failure)
    with response:
        return response.status, json.load(response)


def login(code=None):
    return call("/api/auth/login", CREDS if code is None else {**CREDS, "mfaCode": code})


def code_at(secret, step):
    digest = hmac.new(base64.b32decode(secret), struct.pack(">Q", step), hashlib.sha1).digest()
    offset = digest[-1] & 15
    value = struct.unpack_from(">I", digest, offset)[0] & 0x7fffffff
    return f"{value % 1000000:06d}"


status, old = login()
assert status == 200, "Run with a fresh isolated administrator"
token = old["token"]
status, result = call("/api/auth/mfa/enroll", {"password": CREDS["password"]}, token)
assert status == 200
secret = result["secret"]
step = int(time.time() / 30)
original = code_at(secret, step)
status, codes = call("/api/auth/mfa/confirm", {"password": CREDS["password"], "code": original}, token)
assert status == 200
assert len(codes["recoveryCodes"]) == 8
assert call("/api/admin/users", token=token)[0] == 401
assert login()[0] == 409
assert login(original)[0] == 401
fresh = code_at(secret, step + 1)
assert login(fresh)[0] == 200
assert login(fresh)[0] == 401
recovery = codes["recoveryCodes"][0]
assert login(recovery)[0] == 200
assert login(recovery)[0] == 401
print("PASS administrator enrollment, TOTP replay denial and one-time recovery code")


subprocess.run(["node", "tests/browser/account-mfa-ui.mjs"], check=True,
               env={**os.environ, "SHOP_BASE_URL": BASE, "TEST_RECOVERY_CODE": codes["recoveryCodes"][1]})
