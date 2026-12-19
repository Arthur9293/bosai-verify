"""Exercise the local HTTP boundary using only synthetic inputs."""
import base64
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from urllib.error import HTTPError
from urllib.request import build_opener, ProxyHandler, Request

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OPENER = build_opener(ProxyHandler({}))

def request(req):
    try:
        with OPENER.open(req, timeout=4) as res:
            return res.status, res.read()
    except HTTPError as exc:
        with exc:
            return exc.code, exc.read()

def check():
    proc = subprocess.Popen([sys.executable, "-IB", str(HERE / "verify_local.py")],
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    try:
        url = re.search(r"http://127\.0\.0\.1:[0-9]+", proc.stdout.readline())[0]
        code, page = request(url + "/")
        if code != 200:
            raise RuntimeError("local page failed")
        token = re.search(rb'name="local-token" content="([a-f0-9]+)"', page)[1].decode()
        def post(path, data, origin=url, tok=token):
            return request(Request(url+path, json.dumps(data).encode(), headers={
                "Content-Type":"application/json","Origin":origin,"X-Local-Session":tok}))
        def expect(condition, case):
            if not condition: raise RuntimeError(case)
            print("PASS", case)
        code, data = post("/example", {})
        expect(code == 200 and json.loads(post("/verify", json.loads(data))[1])["decision"] == "MISMATCH", "synthetic example")
        ref = json.loads((ROOT / "fixtures/approved.json").read_bytes())
        ref["reference"]="local-test-team"
        ref["action"]["target"]="test/my-team"
        proposed = dict(ref["action"])
        approved = json.dumps(ref).encode()
        pin = hashlib.sha256(approved).hexdigest()
        def b64(b): return base64.b64encode(b).decode("ascii")
        body = {"approved":b64(approved),"proposed":b64(json.dumps(proposed).encode()),"pin":pin}
        code, result = post("/verify", body)
        expect(code == 200 and json.loads(result)["decision"] == "MATCH", "own files match")
        proposed["target"]="live/my-team"
        raw = json.dumps(proposed).encode()
        body["proposed"]=b64(raw)
        code, result = post("/verify", body)
        expect(code == 200 and json.loads(result)["decision"] == "MISMATCH" and json.loads(result)["execution_authorized"] is False, "own files mismatch without authorization")
        with tempfile.TemporaryDirectory() as work:
            for name, value in {"a.json":approved,"p.json":raw,"receipt.json":result}.items():
                (Path(work) / name).write_bytes(value)
            data = subprocess.check_output([sys.executable,"-IB",str(ROOT/"bosai_verify.py"),"verify",
                "--approved","a.json","--approved-sha256",pin,"--proposed","p.json","--receipt","receipt.json"],cwd=work)
            expect(json.loads(data)["verification"] == "MATCHES_RECOMPUTATION", "CLI reproduces downloaded receipt")
        expect(post("/verify",{**body,"pin":"0"*64})[0] == 422, "wrong fingerprint refused")
        expect(post("/verify",body,origin="https://example.invalid")[0] == 403, "foreign origin refused")
        expect(post("/verify",body,tok="x")[0] == 403, "missing local session refused")
        expect(post("/verify",{**body,"proposed":"*"})[0] == 400, "malformed payload refused")
    finally:
        proc.terminate()
        proc.wait(timeout=4)

if __name__ == "__main__":
    check()
