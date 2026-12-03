"""Serveur HTTP du portail et de ses statistiques, en bibliothèque standard."""
from contextlib import closing
from datetime import datetime, timedelta, timezone
from functools import partial
from hashlib import sha256
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import sqlite3
from urllib.parse import urlsplit


class Compteurs:
    def __init__(self, database, ids):
        self.database = Path(database)
        self.database.parent.mkdir(parents=True, exist_ok=True)
        self.ids = set(ids)
        with closing(self.connect()) as db:
            db.executescript("""
                PRAGMA journal_mode=WAL;
                CREATE TABLE IF NOT EXISTS lancements (
                    activite TEXT NOT NULL, jeton TEXT NOT NULL, jour TEXT NOT NULL,
                    PRIMARY KEY(activite, jeton));
                CREATE INDEX IF NOT EXISTS par_jour ON lancements(jour);
                CREATE TABLE IF NOT EXISTS avis (
                    activite TEXT NOT NULL, jeton TEXT NOT NULL, etoiles INTEGER NOT NULL
                    CHECK(etoiles BETWEEN 1 AND 5), PRIMARY KEY(activite, jeton));
            """)

    def connect(self):
        return sqlite3.connect(self.database, timeout=8)

    @staticmethod
    def dates():
        now = datetime.now(timezone.utc).date()
        return now.isoformat(), (now - timedelta(days=29)).isoformat()

    def enregistrer(self, action, payload):
        if not isinstance(payload, dict):
            raise ValueError("requête")
        ident, token = payload.get("id"), payload.get("token")
        if not isinstance(ident, str) or ident not in self.ids:
            raise ValueError("activité")
        if not isinstance(token, str) or not re.fullmatch(r"[0-9a-f]{36}", token):
            raise ValueError("jeton")
        digest = sha256(f"{ident}/{action}/{token}".encode()).hexdigest()
        today, since = self.dates()
        with closing(self.connect()) as db, db:
            if action == "launch":
                db.execute("DELETE FROM lancements WHERE jour < ?", (since,))
                db.execute("INSERT OR IGNORE INTO lancements VALUES (?, ?, ?)", (ident,digest,today))
            elif action == "rate":
                stars = payload.get("stars")
                if type(stars) is not int or not 1 <= stars <= 5:
                    raise ValueError("étoiles")
                db.execute("""INSERT INTO avis VALUES (?,?,?) ON CONFLICT(activite,jeton)
                              DO UPDATE SET etoiles=excluded.etoiles""", (ident,digest,stars))
            else:
                raise ValueError("action")

    def resume(self):
        result = {i: {"starts":0,"votes":0,"average":None} for i in self.ids}
        with closing(self.connect()) as db:
            for i,n in db.execute("SELECT activite,COUNT(*) FROM lancements WHERE jour >= ? GROUP BY activite",(self.dates()[1],)):
                if i in result:
                    result[i]["starts"] = n
            for i,n,avg in db.execute("SELECT activite,COUNT(*),AVG(etoiles) FROM avis GROUP BY activite"):
                if i in result:
                    result[i].update(votes=n, average=round(avg,2) if n >= 5 else None)
        return {"activities":result}


def serveur(directory, counters, origins, host, port, api_only=False):
    allowed = set(origins)

    class Handler(SimpleHTTPRequestHandler):
        def log_message(self, fmt, *args):
            pass

        def origin_ok(self):
            origin = self.headers.get("Origin")
            return origin is None or origin in allowed

        def end_headers(self):
            origin = self.headers.get("Origin")
            if origin in allowed:
                self.send_header("Access-Control-Allow-Origin", origin)
                self.send_header("Vary", "Origin")
            super().end_headers()

        def json_reply(self, status, data):
            content = json.dumps(data,ensure_ascii=False,separators=(",",":")).encode()
            self.send_response(status)
            self.send_header("Content-Type","application/json; charset=utf-8")
            self.send_header("Cache-Control","no-store")
            self.send_header("Content-Length",str(len(content)))
            self.end_headers()
            self.wfile.write(content)

        def do_GET(self):
            path = urlsplit(self.path).path
            if path == "/api/stats":
                if not self.origin_ok():
                    return self.json_reply(403,{"error":"origin"})
                try:
                    return self.json_reply(200,counters.resume())
                except sqlite3.Error:
                    return self.json_reply(503,{"error":"storage"})
            if api_only or path.startswith("/api/"):
                return self.json_reply(404,{"error":"route"})
            return super().do_GET()

        def do_HEAD(self):
            if api_only:
                self.send_error(405)
            else:
                super().do_HEAD()

        def do_OPTIONS(self):
            if not self.origin_ok() or urlsplit(self.path).path not in ("/api/launch","/api/rate","/api/stats"):
                return self.json_reply(403,{"error":"origin"})
            self.send_response(204)
            self.send_header("Access-Control-Allow-Methods","GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers","Content-Type")
            self.send_header("Content-Length","0")
            self.end_headers()

        def do_POST(self):
            actions = {"/api/launch":"launch","/api/rate":"rate"}
            action = actions.get(urlsplit(self.path).path)
            if not action:
                return self.json_reply(404,{"error":"route"})
            if self.headers.get("Origin") not in allowed:
                return self.json_reply(403,{"error":"origin"})
            if self.headers.get_content_type() != "application/json":
                return self.json_reply(415,{"error":"content-type"})
            try:
                length = int(self.headers.get("Content-Length","0"))
                if not 0 < length <= 1024:
                    return self.json_reply(413,{"error":"size"})
                counters.enregistrer(action,json.loads(self.rfile.read(length)))
            except (ValueError,UnicodeError):
                return self.json_reply(400,{"error":"data"})
            except sqlite3.Error:
                return self.json_reply(503,{"error":"storage"})
            self.json_reply(200,{"ok":True})

    httpd = ThreadingHTTPServer((host,port), partial(Handler,directory=str(directory)))
    actual = httpd.server_address[1]
    if not api_only:
        allowed.update({f"http://localhost:{actual}",f"http://127.0.0.1:{actual}"})
    return httpd
