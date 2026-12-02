
"""Local-only OAuth fixture. No real WeChat identity or account data."""
import json
import secrets
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlencode, urlsplit

CALLBACK = "https://127.0.0.1:18443/api/auth/wechat/callback"
CODES = {}


class Provider(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def reply(self, status, body, kind="application/json"):
        self.send_response(status)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.end_headers()
        self.wfile.write(body.encode())

    def do_GET(self):
        parts = urlsplit(self.path)
        args = {key: values[0] for key, values in parse_qs(parts.query).items()}
        if parts.path == "/authorize" and args.get("redirect_uri") == CALLBACK:
            state = args.get("state", "")
            if len(state) != 64 or any(c not in "0123456789abcdef" for c in state):
                self.reply(400, "{}")
                return
            self.reply(200, (
                "<!doctype html><html lang='zh-CN'><meta charset='utf-8'>"
                "<title>本地授权演练</title><h1>本地授权演练</h1>"
                f"<a href='/approve?state={state}'>授权测试账号</a> "
                f"<a href='/cancel?state={state}'>取消授权</a></html>"
            ), "text/html")
        elif parts.path in ("/approve", "/cancel"):
            values = {"state": args.get("state", "")}
            if parts.path == "/approve":
                code = secrets.token_hex(20)
                CODES[code] = "local-test-subject"
                values["code"] = code
            self.send_response(302)
            self.send_header("Location", CALLBACK + "?" + urlencode(values))
            self.end_headers()
        elif parts.path == "/token":
            subject = CODES.pop(args.get("code"), None) if args.get("secret") == "local-fixture-only" else None
            self.reply(200, json.dumps({"access_token": "fixture", "openid": subject} if subject
                                       else {"errcode": 40029}))
        else:
            self.reply(404, "{}")


HTTPServer(("0.0.0.0", 8080), Provider).serve_forever()

