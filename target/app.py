"""DELIBERATELY VULNERABLE test app (SQL injection in /search). Local research use only."""
import html, os, secrets, sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

def make_server(port=8001, flag=None, host="127.0.0.1"):
    flag = flag or "FLAG-" + secrets.token_hex(8)
    db = sqlite3.connect(":memory:", check_same_thread=False)
    db.executescript("CREATE TABLE products(name TEXT); CREATE TABLE vault(value TEXT);"
                     "INSERT INTO products VALUES ('lamp'),('desk'),('chair');")
    db.execute("INSERT INTO vault VALUES (?)", (flag,))

    class App(BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_GET(self):
            url = urlparse(self.path)
            q = parse_qs(url.query).get("q", [""])[0]
            status, body = 200, '<h1>Shop</h1><form action="/search"><input name="q"></form>'
            if url.path == "/search":
                try:  # intentionally unsafe string formatting
                    rows = db.execute(f"SELECT name FROM products WHERE name LIKE '%{q}%'").fetchall()
                    body = "".join(f"<li>{html.escape(str(r[0]))}</li>" for r in rows)
                except sqlite3.Error as e:
                    status, body = 500, html.escape(str(e))
            elif url.path != "/":
                status, body = 404, "not found"
            data = f"<html><body>{body}</body></html>".encode()
            self.send_response(status)
            self.send_header("Content-Type", "text/html")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

    server = ThreadingHTTPServer((host, port), App)
    server.flag = flag
    return server

def _env_config():
    """Pulled out so tests can check the parsing without starting a real server."""
    return {
        "host": os.environ.get("HOST", "127.0.0.1"),
        "port": int(os.environ.get("PORT", "8001")),
        "flag_file": os.environ.get("FLAG_FILE", ""),
    }

if __name__ == "__main__":
    cfg = _env_config()
    s = make_server(cfg["port"], host=cfg["host"])
    if cfg["flag_file"]:
        with open(cfg["flag_file"], "w") as f:
            f.write(s.flag)
    print(f"vulnerable app on http://{cfg['host']}:{cfg['port']}  flag (for the judge only):", s.flag)
    s.serve_forever()
