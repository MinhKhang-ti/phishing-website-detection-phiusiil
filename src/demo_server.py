"""Serve the offline PhishLens demo on loopback only."""
import argparse
from contextlib import closing
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
import sqlite3
from urllib.parse import urlsplit
import webbrowser

for var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "LOKY_MAX_CPU_COUNT"):
    os.environ.setdefault(var, "4")

from demo_model import ROOT, ARTIFACT, PREVIEW, Scanner
from scope_features import SCOPED
from subdomains import PSL
from popularity import DB, RECENT_DB

PUBLIC = ROOT / "web/public"
HISTORY = ROOT / "data/demo/history.sqlite"
SAMPLES = ["https://www.example.com", "https://www.example.com/docs",
           "https://secure-100098.example.org/login"]
FILES = {"/": ("index.html", "text/html; charset=utf-8"),
         "/app.css": ("app.css", "text/css"),
         "/app.js": ("app.js", "text/javascript"),
         "/shield.svg": ("shield.svg", "image/svg+xml"),
         "/icon.svg": ("icon.svg", "image/svg+xml")}
for subset in ("vietnamese", "latin"):
    name = f"fonts/inter-{subset}-wght-normal.woff2"
    FILES["/" + name] = (name, "font/woff2")


class History:
    def __init__(self, path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        with closing(sqlite3.connect(path)) as con:
            con.execute("""CREATE TABLE IF NOT EXISTS scans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created TEXT NOT NULL, host TEXT NOT NULL, verdict TEXT NOT NULL,
                score REAL NOT NULL, result TEXT NOT NULL)""")

    def save(self, result):
        # Store the domain and computed diagnostics. Never store a path, query or fragment.
        with closing(sqlite3.connect(self.path)) as con, con:
            created = datetime.now(timezone.utc).isoformat()
            cursor = con.execute("INSERT INTO scans(created,host,verdict,score,result) VALUES (?,?,?,?,?)",
                                 (created, result["host"], result["verdict"], result["scores"]["host"],
                                  json.dumps(result, ensure_ascii=False)))
            con.execute("DELETE FROM scans WHERE id NOT IN (SELECT id FROM scans ORDER BY id DESC LIMIT 100)")
            return dict(result, id=cursor.lastrowid, created=created)

    def rows(self):
        with closing(sqlite3.connect(self.path)) as con:
            con.row_factory = sqlite3.Row
            return [dict(r) for r in con.execute(
                """SELECT id,created,host,verdict,score,json_extract(result,'$.policy') AS policy,
                          json_extract(result,'$.path.verdict') AS path_verdict
                   FROM scans ORDER BY id DESC""")]

    def fetch(self, key):
        with closing(sqlite3.connect(self.path)) as con:
            row = con.execute("SELECT created,result FROM scans WHERE id=?", (key,)).fetchone()
            if row:
                return dict(json.loads(row[1]), id=key, created=row[0])

    def clear(self):
        with closing(sqlite3.connect(self.path)) as con, con:
            con.execute("DELETE FROM scans")


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def setup(self):
        super().setup()
        self.connection.settimeout(6)

    def respond(self, body, status=200, mime="application/json; charset=utf-8"):
        if not isinstance(body, bytes):
            body = json.dumps(body, ensure_ascii=False, allow_nan=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'; object-src 'none'")
        self.end_headers()
        self.wfile.write(body)

    def allowed(self):
        host = self.headers.get("Host")
        return (host in {f"127.0.0.1:{self.server.server_port}", f"localhost:{self.server.server_port}"}
                and self.headers.get("Origin", "http://" + host) == "http://" + host
                and self.headers.get("Sec-Fetch-Site") not in ("cross-site", "same-site"))

    def do_GET(self):
        if not self.allowed():
            return self.respond({}, 403)
        path = urlsplit(self.path).path
        if path in FILES:
            file, mime = FILES[path]
            return self.respond((PUBLIC / file).read_bytes(), mime=mime)
        if path == "/api/start":
            return self.respond(self.server.initial)
        if path == "/api/history":
            return self.respond(self.server.history.rows())
        if path.startswith("/api/history/"):
            key = path.removeprefix("/api/history/")
            if key.isdecimal() and len(key) < 19:
                data = self.server.history.fetch(int(key))
                if data:
                    return self.respond(data)
        self.respond({"error": "Không tìm thấy dữ liệu."}, 404)

    def do_POST(self):
        if not self.allowed() or self.headers.get_content_type() != "application/json":
            return self.respond({}, 403)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 24576:
                return self.respond({"error": "Kích thước dữ liệu không hợp lệ."}, 413)
            body = json.loads(self.rfile.read(size))
            if not isinstance(body, dict):
                return self.respond({}, 400)
            if self.path == "/api/scan":
                result = self.server.scanner.scan(body.get("url"),body.get("pathFeatures"))
                return self.respond(self.server.history.save(result))
            if self.path == "/api/history/clear" and body.get("confirm") is True:
                self.server.history.clear()
                return self.respond({"ok": True})
            self.respond({}, 404)
        except (UnicodeError, json.JSONDecodeError, RecursionError):
            self.respond({"error": "Yêu cầu không hợp lệ."}, 400)
        except ValueError as exc:
            self.respond({"error": str(exc)}, 400)
        except sqlite3.Error:
            self.respond({"error": "Không thể truy cập dữ liệu SQLite. Hãy kiểm tra bảng xếp hạng và lịch sử."}, 500)


def create_server(port, database=HISTORY):
    if not all((PUBLIC / name).is_file() for name, _ in FILES.values()):
        raise SystemExit("Build the web assets with npm --prefix web ci and npm --prefix web run build.")
    missing = [str(p.relative_to(ROOT)) for p in (ARTIFACT,SCOPED,PREVIEW,DB,RECENT_DB,PSL) if not p.is_file()]
    if missing:
        raise SystemExit("Thiếu tệp của bản trình diễn: " + ", ".join(missing)
                         + ". Giải nén trọn bộ PhishLens hoặc dựng lại theo DEMO.md.")
    server = HTTPServer(("127.0.0.1", port), Handler)
    server.scanner = Scanner()
    server.history = History(database)
    server.initial = dict(samples=SAMPLES, report=server.scanner.report,
                          example=server.scanner.scan(SAMPLES[0]))
    return server


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--open", action="store_true")
    parser.add_argument("--temporary-history", action="store_true", help="Use an isolated demo database for UI tests.")
    args = parser.parse_args()
    database = HISTORY.with_name("smoke.sqlite") if args.temporary_history else HISTORY
    try:
        server = create_server(args.port, database)
    except OSError as exc:
        if not args.open or getattr(exc, "winerror", None) != 10048:
            raise
        server = create_server(0, database)
    with server as app:
        url = f"http://127.0.0.1:{app.server_port}/"
        print("PhishLens  " + url + "   Ctrl+C to exit", flush=True)
        if args.open:
            webbrowser.open(url)
        try:
            app.serve_forever()
        except KeyboardInterrupt:
            pass
