"""DELIBERATELY VULNERABLE test app (SQL injection in /search). Local research use only."""
import html, secrets, sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

def make_server(port=8001, flag=None):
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

    server = ThreadingHTTPServer(("127.0.0.1", port), App)
    server.flag = flag
    return server

if __name__ == "__main__":
    s = make_server()
    print("vulnerable app on http://127.0.0.1:8001  flag (for the judge only):", s.flag)
    s.serve_forever()
