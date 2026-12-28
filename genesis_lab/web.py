"""Loopback-only group conversation, independent of the research workers."""

import json
import sqlite3
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

from . import group_chat as chat
from . import insights, lab, personal, wake
from .settings import STATE, config

HOST, PORT = "127.0.0.1", 18690
URL = f"http://{HOST}:{PORT}"
UI = chat.BASE / "static"
FILES = {
    "/": ("index.html", "text/html"),
    "/chat": ("group.html", "text/html"),
    "/insights": ("insights.html", "text/html"),
    "/insights.css": ("insights.css", "text/css"),
    "/insights.js": ("insights.js", "text/javascript"),
    "/home.js": ("home.js", "text/javascript"),
    "/home.css": ("home.css", "text/css"),
    "/group.js": ("group.js", "text/javascript"),
    "/art.js": ("art.js", "text/javascript"),
    "/journal.js": ("journal.js", "text/javascript"),
    "/journal.css": ("journal.css", "text/css"),
    "/group.css": ("group.css", "text/css"),
    "/lab.css": ("lab.css", "text/css"),
}
signal = threading.Event()


class Handler(BaseHTTPRequestHandler):
    def reply(self, obj, code=200, mime="application/json"):
        raw = (
            obj
            if isinstance(obj, bytes)
            else json.dumps(obj, ensure_ascii=False).encode()
        )
        self.send_response(code)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'none'; script-src 'self'; connect-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'",
        )
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        if self.headers.get("Host") != f"{HOST}:{PORT}":
            return self.reply({}, 403)
        target = urlsplit(self.path)
        if target.path in FILES:
            fn, mime = FILES[target.path]
            return self.reply((UI / fn).read_bytes(), mime=mime)
        if target.path == "/state":
            return self.reply(lab.snapshot())
        if target.path == "/insights/data":
            if (self.headers.get("X-Genesis-View") != "insights"
                    or self.headers.get("Sec-Fetch-Site", "same-origin") != "same-origin"):
                return self.reply({}, 403)
            try:
                return self.reply(insights.build(STATE))
            except (OSError, ValueError):
                return self.reply({}, 503)
        if target.path.startswith("/journal/"):
            who = target.path.removeprefix("/journal/")
            if who not in chat.MEMBERS:
                return self.reply({}, 404)
            if (self.headers.get("X-Genesis-View") != "journal"
                    or self.headers.get("Sec-Fetch-Site", "same-origin") != "same-origin"):
                return self.reply({}, 403)
            try:
                entries = list(personal.journal(STATE, who))
            except (OSError, ValueError, KeyError, TypeError):
                return self.reply({}, 503)
            return self.reply(dict(entries=entries))
        if target.path != "/messages":
            return self.reply({}, 404)
        try:
            before = int(parse_qs(target.query).get("before", ["0"])[0])
            if not 0 <= before < 2**63:
                raise ValueError()
            with chat.db(self.server.store) as c:
                rows = chat.history(c, before, 51)
                statuses = (
                    [
                        dict(x)
                        for x in c.execute(
                            """
                        SELECT n.message,n.recipient,n.status,
                            CASE WHEN n.recipient IN ('strategy','review') THEN 'isolated'
                                 WHEN r.last_id>=CASE WHEN n.status='answered' THEN a.id ELSE n.message END
                                 THEN 'synced' ELSE 'pending' END AS work
                        FROM notices n LEFT JOIN read_positions r ON r.member=n.recipient AND r.lane='work'
                        LEFT JOIN messages a ON a.sender=n.recipient AND a.nonce='reply-'||n.message
                        WHERE n.message BETWEEN ? AND ?""",
                            (rows[0]["id"], rows[-1]["id"]),
                        )
                    ]
                    if rows
                    else []
                )
            return self.reply(
                dict(
                    messages=rows[-50:],
                    older=len(rows) > 50,
                    notices=statuses,
                    members=chat.MEMBERS,
                    live=self.server.live,
                    paused=wake.PAUSE.exists(),
                    ac=wake.on_power(),
                )
            )
        except ValueError:
            return self.reply({}, 400)
        except sqlite3.Error:
            return self.reply({}, 503)

    def do_POST(self):
        if (
            self.headers.get("Host") != f"{HOST}:{PORT}"
            or self.headers.get("Origin") != URL
            or self.headers.get("Content-Type") != "application/json"
        ):
            return self.reply({}, 403)
        if self.path in ("/pause", "/resume"):
            wake.pause(self.path == "/pause")
            return self.reply(dict(paused=wake.PAUSE.exists()))
        if self.path != "/messages":
            return self.reply({}, 404)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 25000:
                raise ValueError("消息过长")
            obj = json.loads(self.rfile.read(size))
            if not isinstance(obj, dict) or set(obj) - {"body", "reply", "nonce"}:
                raise ValueError("无效消息")
            with chat.db(self.server.store) as c:
                mid = chat.post(
                    c, "owner", obj.get("body"), obj.get("reply"), obj.get("nonce")
                )
            signal.set()
            return self.reply({"id": mid})
        except (ValueError, UnicodeError, OverflowError):
            return self.reply({"error": "检查消息长度和引用后重试"}, 400)
        except sqlite3.Error:
            return self.reply({"error": "群消息暂时无法保存"}, 503)

    def log_message(self, *args):
        pass


def listener():
    while True:
        try:
            if chat.deliver():
                continue
        except (sqlite3.Error, OSError):
            pass
        signal.wait(2)
        signal.clear()


def serve(port, live=False):
    global PORT, URL
    PORT = port
    URL = f"http://{HOST}:{PORT}"
    with wake.lease(STATE / "web.lock"):
        with ThreadingHTTPServer((HOST, PORT), Handler) as server:
            server.store = chat.STORE
            server.live = live and config()["backend"] == "codex"
            with chat.db() as c:
                c.execute("UPDATE notices SET status='failed' WHERE status='reading'")
            if live and config()["backend"] == "codex":
                threading.Thread(target=listener, daemon=True).start()
            print(URL, flush=True)
            server.serve_forever()
