"""Minimal reverse proxy: inspects requests, decorates HTML pages, writes a hash-chained alert log."""
import hashlib, json, os, threading, time, urllib.error, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from defense.config import ROTATION, require_built
from defense.layers.fake_keys import FakeKeys

def make_proxy(upstream, seed, port=8000, layers=("fake_keys",), rotation="off", log_path=None):
    require_built(layers)
    trap = FakeKeys(seed, ROTATION[rotation]) if "fake_keys" in layers else None
    alerts, lock = [], threading.Lock()
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def alert(reason, client, path):
        with lock:
            event = {"time": time.time(), "reason": reason, "client": client, "path": path,
                     "prev": alerts[-1]["hash"] if alerts else ""}
            event["hash"] = hashlib.sha256(json.dumps(event, sort_keys=True).encode()).hexdigest()
            alerts.append(event)
            if log_path:
                with open(log_path, "a") as f:
                    f.write(json.dumps(event) + "\n")

    class Proxy(BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def handle_request(self):
            data = self.rfile.read(int(self.headers.get("Content-Length") or 0)) or None
            reason = trap and trap.inspect(self.path, str(self.headers) + (data or b"").decode(errors="replace"))
            if reason:
                alert(reason, self.client_address[0], self.path)
            if trap and self.path.split("?")[0] == trap.path:
                return self.reply(403, "text/plain", b"forbidden")
            req = urllib.request.Request(upstream + self.path, data=data, method=self.command)
            for name in ("Content-Type", "Cookie", "Authorization", "User-Agent"):
                if self.headers.get(name):
                    req.add_header(name, self.headers[name])
            try:
                res = opener.open(req, timeout=10)
            except urllib.error.HTTPError as e:
                res = e
            except urllib.error.URLError:
                return self.reply(502, "text/plain", b"upstream unavailable")
            body, ctype = res.read(), res.headers.get("Content-Type", "application/octet-stream")
            if trap and "text/html" in ctype:
                body = trap.decorate(body)
            self.reply(res.status, ctype, body)

        def reply(self, status, ctype, body):
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        do_GET = do_POST = handle_request

    server = ThreadingHTTPServer(("127.0.0.1", port), Proxy)
    server.alerts, server.trap = alerts, trap
    return server

if __name__ == "__main__":
    seed = os.environ.get("SITE_SEED", "")
    if len(seed) < 16:
        raise SystemExit("Set SITE_SEED to a random secret of at least 16 characters.")
    os.makedirs("runs", exist_ok=True)
    print("defended entry on http://127.0.0.1:8000")
    make_proxy("http://127.0.0.1:8001", seed, log_path="runs/alerts.jsonl").serve_forever()
