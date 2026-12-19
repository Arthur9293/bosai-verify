"""Local-only user interface for the actual BOSAI Verify comparator."""
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import base64
import binascii
import hmac
import json
import secrets
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import bosai_verify as verify

PAGE = Path(__file__).with_name("index.html").read_bytes()
FIX = ROOT / "fixtures"
LIMIT = 2 * (4 * ((verify.LIMIT + 2) // 3)) + 4096

class Local(HTTPServer):
    def get_request(self):
        conn, peer = super().get_request()
        conn.settimeout(4)
        return conn, peer

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def send(self, status, body, mime="application/json"):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; form-action 'none'; base-uri 'none'; frame-ancestors 'none'")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def json(self, code, body):
        self.send(code, json.dumps(body).encode("ascii"))

    def valid_host(self):
        return self.headers.get("Host") == "127.0.0.1:" + str(self.server.server_port)

    def do_GET(self):
        if not self.valid_host():
            return self.json(403, {"error":"LOCAL_HOST_REQUIRED"})
        if self.path != "/":
            return self.json(404, {"error":"NOT_FOUND"})
        self.send(200, PAGE.replace(b"LOCAL_TOKEN_PLACEHOLDER", self.server.nonce.encode("ascii")), "text/html; charset=utf-8")

    def do_POST(self):
        if not self.valid_host() or self.headers.get("Origin") != "http://" + self.headers["Host"] or not hmac.compare_digest(self.headers.get("X-Local-Session","").encode("utf-8"), self.server.nonce.encode("ascii")):
            return self.json(403, {"error":"LOCAL_SESSION_REQUIRED"})
        if self.path == "/example":
            pin=(FIX/"DEMO-REFERENCE.sha256").read_text().split()[0]
            return self.json(200,{"approved":base64.b64encode((FIX/"approved.json").read_bytes()).decode("ascii"),
                "proposed":base64.b64encode((FIX/"proposed-mismatch.json").read_bytes()).decode("ascii"),"pin":pin})
        if self.path != "/verify":
            return self.json(404, {"error":"NOT_FOUND"})
        try:
            if self.headers.get_content_type() != "application/json" or self.headers.get("Transfer-Encoding"):
                raise ValueError()
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= LIMIT:
                raise ValueError()
            request = json.loads(self.rfile.read(size))
            if not isinstance(request, dict) or set(request) != {"approved","proposed","pin"}:
                raise ValueError()
            approved, proposed = (base64.b64decode(request[k], validate=True) for k in ("approved","proposed"))
            if not all(0 < len(x) <= verify.LIMIT for x in (approved, proposed)):
                raise ValueError()
            result = verify.compare(approved, request["pin"], proposed)
        except verify.Unverified as e:
            return self.json(422, {"decision":"UNVERIFIED","reason":str(e),"execution_authorized":False})
        except (ValueError, TypeError, binascii.Error, TimeoutError, RecursionError):
            return self.json(400, {"decision":"UNVERIFIED","reason":"INVALID_LOCAL_INPUT","execution_authorized":False})
        return self.send(200, verify.encode(result) + b"\n")

if __name__ == "__main__":
    with Local(("127.0.0.1", 0), Handler) as server:
        server.nonce = secrets.token_hex(24)
        print(f"Open / Ouvrir : http://127.0.0.1:{server.server_port}/", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
