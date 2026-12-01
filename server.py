"""Atlanta Market — static server + tiny deals API.

Serves the Mini App from this folder and exposes /api/deals on top of the same
SQLite database the Telegram bot uses (bot/atlanta.sqlite3). That way deals
created in the Mini App are real: the bot sees them, and the share link opens
the deal for the second party.

Run:
    py server.py
    py server.py 8901
"""
from __future__ import annotations

import hashlib
import hmac
import json
import mimetypes
import os
import re
import secrets
import sqlite3
import sys
import time
import uuid
from datetime import datetime, timezone
from html import escape
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qsl, urlparse

BASE = Path(__file__).resolve().parent
DB_PATH = BASE / "bot" / "atlanta.sqlite3"
ENV_PATH = BASE / "bot" / ".env"

ROLES = {"seller", "buyer"}
ITEM_TYPES = {"nft_gift", "channel_chat", "stars", "nft_username", "other"}
PAY_METHODS = {"ton", "card", "other", "stars", "reqs"}


def load_env(path: Path) -> dict[str, str]:
    env: dict[str, str] = {}
    if not path.exists():
        return env
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        env[key.strip()] = value.strip().strip('"').strip("'")
    return env


ENV = load_env(ENV_PATH)
BOT_TOKEN = ENV.get("BOT_TOKEN", "").strip()
BOT_URL = ENV.get("BOT_URL", "https://t.me/alsklaskalkbot").strip()
ADMIN_IDS = {
    int(part)
    for part in re.split(r"[,\s]+", ENV.get("ADMIN_IDS", "").strip())
    if part.isdigit()
}
if not ADMIN_IDS:
    ADMIN_IDS = {8579174895}


def db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    return conn


def admin_ids() -> set[int]:
    """Configured admins plus anyone granted access with /iooo."""
    ids = set(ADMIN_IDS)
    try:
        with db() as conn:
            ids.update(
                int(row["tg_id"])
                for row in conn.execute("SELECT tg_id FROM admins").fetchall()
            )
    except sqlite3.Error:
        pass
    return ids


def is_admin(tg_id: int | None) -> bool:
    return tg_id is not None and tg_id in admin_ids()


def is_blocked(tg_id: int | None) -> bool:
    if not tg_id:
        return False
    try:
        with db() as conn:
            row = conn.execute(
                "SELECT 1 FROM blocked WHERE tg_id = ?", (tg_id,)
            ).fetchone()
        return row is not None
    except sqlite3.Error:
        return False


def init_db() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with db() as conn:
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute(
            "CREATE TABLE IF NOT EXISTS users ("
            "tg_id INTEGER PRIMARY KEY, username TEXT, full_name TEXT, "
            "lang TEXT NOT NULL DEFAULT 'ru', balance REAL NOT NULL DEFAULT 0, "
            "earned REAL NOT NULL DEFAULT 0)"
        )
        conn.execute(
            "CREATE TABLE IF NOT EXISTS deals ("
            "deal_id TEXT PRIMARY KEY, tg_id INTEGER NOT NULL, peer TEXT NOT NULL, "
            "amount REAL NOT NULL, item TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'new', "
            "created_at TEXT NOT NULL)"
        )
        columns = {row["name"] for row in conn.execute("PRAGMA table_info(deals)")}
        for name in ("role", "item_type", "pay_method", "number", "currency",
                     "link_token", "country"):
            if name not in columns:
                conn.execute(f"ALTER TABLE deals ADD COLUMN {name} TEXT")
        if "paid" not in columns:
            conn.execute(
                "ALTER TABLE deals ADD COLUMN paid INTEGER NOT NULL DEFAULT 0"
            )
        if "peer_id" not in columns:
            conn.execute("ALTER TABLE deals ADD COLUMN peer_id INTEGER")
        conn.execute("CREATE TABLE IF NOT EXISTS admins (tg_id INTEGER PRIMARY KEY)")
        conn.execute(
            "CREATE TABLE IF NOT EXISTS logs ("
            "log_id INTEGER PRIMARY KEY AUTOINCREMENT, tg_id INTEGER, username TEXT, "
            "action TEXT NOT NULL, detail TEXT, created_at TEXT NOT NULL)"
        )
        conn.execute("CREATE INDEX IF NOT EXISTS logs_tg ON logs (tg_id)")
        conn.execute(
            "CREATE TABLE IF NOT EXISTS blocked ("
            "tg_id INTEGER PRIMARY KEY, username TEXT, reason TEXT, "
            "created_at TEXT NOT NULL)"
        )
        conn.execute(
            "CREATE TABLE IF NOT EXISTS balances ("
            "tg_id INTEGER NOT NULL, currency TEXT NOT NULL, "
            "amount REAL NOT NULL DEFAULT 0, PRIMARY KEY (tg_id, currency))"
        )
        conn.execute(
            "INSERT OR IGNORE INTO balances (tg_id, currency, amount) "
            "SELECT tg_id, 'TON', balance FROM users WHERE COALESCE(balance, 0) <> 0"
        )
        for row in conn.execute("SELECT tg_id FROM admins").fetchall():
            ADMIN_IDS.add(int(row["tg_id"]))


def log_action(tg_id: int | None, action: str, detail: str = "") -> None:
    """Log a Mini App action into the shared log table."""
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    try:
        with db() as conn:
            row = conn.execute(
                "SELECT username FROM users WHERE tg_id = ?", (tg_id,)
            ).fetchone()
            username = ((row["username"] if row else "") or "")[:64]
            cur = conn.execute(
                "INSERT INTO logs (tg_id, username, action, detail, created_at) "
                "VALUES (?, ?, ?, ?, ?)",
                (tg_id, username, action, (detail or "")[:500], stamp),
            )
            if cur.lastrowid and cur.lastrowid % 1000 == 0:
                conn.execute(
                    "DELETE FROM logs WHERE log_id <= ?", (cur.lastrowid - 100000,)
                )
    except Exception as exc:  # never break the API because of logging
        print(f"log_action failed: {exc}", file=sys.stderr)


# ---------------------------------------------------------------------------
# Telegram WebApp initData
# ---------------------------------------------------------------------------

def verify_init_data(init_data: str) -> dict | None:
    if not init_data or not BOT_TOKEN:
        return None
    try:
        pairs = dict(parse_qsl(init_data, keep_blank_values=True))
    except ValueError:
        return None
    received = pairs.pop("hash", "")
    if not received:
        return None
    check = "\n".join(f"{key}={pairs[key]}" for key in sorted(pairs))
    secret = hmac.new(b"WebAppData", BOT_TOKEN.encode(), hashlib.sha256).digest()
    expected = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, received):
        return None
    try:
        return json.loads(pairs.get("user", "{}"))
    except ValueError:
        return None


def viewer_from(handler: "Handler", query: dict[str, list[str]], body: dict) -> int | None:
    """Return the Telegram ID of the caller, or None when not authenticated."""
    user = verify_init_data(handler.headers.get("X-Init-Data", ""))
    if user and user.get("id"):
        return int(user["id"])
    # local preview: allow ?demo=1&tg_id=... or the X-Demo-Id header
    demo = query.get("demo", [""])[0] == "1" or handler.headers.get("X-Demo-Id")
    if not demo:
        return None
    raw = handler.headers.get("X-Demo-Id") or query.get("tg_id", [""])[0]
    if raw.isdigit():
        return int(raw)
    demo_id = (body or {}).get("tg_id")
    return int(demo_id) if str(demo_id or "").isdigit() else None


# ---------------------------------------------------------------------------
# deals
# ---------------------------------------------------------------------------

def user_name(tg_id: int) -> str:
    with db() as conn:
        row = conn.execute("SELECT username, full_name FROM users WHERE tg_id = ?",
                           (tg_id,)).fetchone()
    if row is None:
        return f"ID {tg_id}"
    if row["username"]:
        return "@" + str(row["username"])
    if row["full_name"]:
        return escape(str(row["full_name"]))
    return f"ID {tg_id}"


def new_number() -> str:
    with db() as conn:
        for _ in range(50):
            number = str(secrets.randbelow(90000) + 10000)
            row = conn.execute("SELECT 1 FROM deals WHERE number = ?", (number,)).fetchone()
            if row is None:
                return number
    return str(int(time.time()))[-5:]


def deal_json(row: sqlite3.Row, viewer: int | None = None) -> dict:
    creator = int(row["tg_id"])
    creator_name = user_name(creator)
    role = str(row["role"] or "seller")
    peer = (row["peer"] or "").strip()
    token = (row["link_token"] or "").strip()
    viewer_role = role
    if viewer is not None and viewer != creator:
        viewer_role = "buyer" if role == "seller" else "seller"
    status = str(row["status"] or "new")
    paid = int(row["paid"] or 0) if "paid" in row.keys() else 0
    is_admin_viewer = is_admin(viewer)
    can_pay = (
        viewer is not None
        and not is_admin_viewer
        and viewer_role == "buyer"
        and bool(peer)
        and paid == 0
        and status not in ("cancelled", "done")
    )
    can_confirm_pay = (
        viewer is not None
        and is_admin_viewer
        and viewer_role == "buyer"
        and bool(peer)
        and paid < 2
        and status not in ("cancelled", "done")
    )
    return {
        "number": str(row["number"] or ""),
        "amount": float(row["amount"] or 0),
        "currency": str(row["currency"] or "TON"),
        "item": str(row["item"] or ""),
        "item_type": str(row["item_type"] or "other"),
        "status": status,
        "role": role,
        "viewer_role": viewer_role,
        "pay_method": str(row["pay_method"] or ""),
        "paid": paid,
        "can_pay": can_pay,
        "can_confirm_pay": can_confirm_pay,
        "created_at": str(row["created_at"] or ""),
        "link": f"{BOT_URL}?start=deal_{token}" if token else "",
        "creator": creator_name,
        "peer": peer,
        "seller": creator_name if role == "seller" else (peer or ""),
        "buyer": peer if role == "seller" else creator_name,
        "is_owner": viewer is None or viewer == creator,
        "is_admin": is_admin_viewer,
    }


def list_deals(tg_id: int) -> dict:
    party = user_name(tg_id)
    with db() as conn:
        rows = conn.execute(
            "SELECT * FROM deals WHERE tg_id = ? OR (peer <> '' AND peer = ?) "
            "ORDER BY rowid DESC LIMIT 100",
            (tg_id, party),
        ).fetchall()
    deals = [deal_json(row, tg_id) for row in rows]
    return {
        "ok": True,
        "deals": deals,
        "stats": {
            "active": sum(1 for d in deals if d["status"] != "cancelled"),
            "total": len(deals),
            "closed": sum(1 for d in deals if d["status"] == "cancelled"),
        },
    }


def me_payload(tg_id: int, tg_user: dict | None = None) -> dict:
    """Real profile of the caller: identity from Telegram/SQLite + deal counters."""
    tg_user = tg_user or {}
    with db() as conn:
        row = conn.execute("SELECT * FROM users WHERE tg_id = ?", (tg_id,)).fetchone()
        username = ((row["username"] if row else "") or tg_user.get("username") or "").strip()
        full_name = ((row["full_name"] if row else "") or " ".join(
            part for part in (tg_user.get("first_name"), tg_user.get("last_name")) if part
        )).strip()
        lang = ((row["lang"] if row else "") or "ru").strip() or "ru"
        if row is None:
            conn.execute(
                "INSERT OR IGNORE INTO users (tg_id, username, full_name, lang) "
                "VALUES (?, ?, ?, ?)",
                (tg_id, username, full_name, lang),
            )
        elif username and username != row["username"]:
            conn.execute("UPDATE users SET username = ? WHERE tg_id = ?", (username, tg_id))
    stats = list_deals(tg_id)["stats"]
    display = f"@{username}" if username else (full_name or f"ID {tg_id}")
    return {
        "ok": True,
        "user": {
            "tg_id": tg_id,
            "username": username,
            "full_name": full_name,
            "name": display,
            "lang": lang,
        },
        "stats": {"active": stats["active"], "closed": stats["closed"]},
    }


def create_deal(tg_id: int, body: dict) -> tuple[int, dict]:
    role = str(body.get("role") or "")
    item_type = str(body.get("item_type") or "")
    pay_method = str(body.get("pay_method") or "ton")
    item = str(body.get("item") or "").strip()
    currency = str(body.get("currency") or "TON").strip()[:8]
    try:
        amount = round(float(body.get("amount") or 0), 2)
    except (TypeError, ValueError):
        amount = 0.0
    if role not in ROLES:
        return 400, {"ok": False, "error": "bad_role"}
    if item_type not in ITEM_TYPES:
        return 400, {"ok": False, "error": "bad_item_type"}
    if pay_method not in PAY_METHODS:
        pay_method = "ton"
    if amount <= 0:
        return 400, {"ok": False, "error": "bad_amount"}
    if not item or len(item) > 1000:
        return 400, {"ok": False, "error": "bad_item"}
    number = new_number()
    token = secrets.token_urlsafe(18)
    deal_id = "ATL-" + uuid.uuid4().hex[:6].upper()
    created = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    with db() as conn:
        conn.execute(
            "INSERT INTO deals (deal_id, tg_id, peer, amount, item, status, created_at, "
            "role, item_type, pay_method, number, currency, link_token, country) "
            "VALUES (?, ?, '', ?, ?, 'new', ?, ?, ?, ?, ?, ?, ?, '')",
            (deal_id, tg_id, amount, item, created, role, item_type,
             pay_method, number, currency, token),
        )
        row = conn.execute("SELECT * FROM deals WHERE deal_id = ?", (deal_id,)).fetchone()
    return 200, {"ok": True, "deal": deal_json(row, tg_id)}


def cancel_deal(tg_id: int, number: str) -> tuple[int, dict]:
    with db() as conn:
        conn.execute(
            "UPDATE deals SET status = 'cancelled' WHERE tg_id = ? AND number = ?",
            (tg_id, number),
        )
        row = conn.execute(
            "SELECT * FROM deals WHERE tg_id = ? AND number = ?", (tg_id, number)
        ).fetchone()
    if row is None:
        return 404, {"ok": False, "error": "not_found"}
    return 200, {"ok": True, "deal": deal_json(row, tg_id)}


def deal_for_party(tg_id: int, number: str) -> sqlite3.Row | None:
    party = user_name(tg_id)
    with db() as conn:
        return conn.execute(
            "SELECT * FROM deals WHERE number = ? AND (tg_id = ? OR peer_id = ? "
            "OR (peer <> '' AND peer = ?)) ORDER BY rowid DESC LIMIT 1",
            (number, tg_id, tg_id, party),
        ).fetchone()


def pay_deal(tg_id: int, number: str) -> tuple[int, dict]:
    row = deal_for_party(tg_id, number)
    if row is None:
        return 404, {"ok": False, "error": "not_found"}
    status = str(row["status"] or "new")
    paid = int(row["paid"] or 0) if "paid" in row.keys() else 0
    data = deal_json(row, tg_id)
    if status in ("cancelled", "done"):
        return 400, {"ok": False, "error": "deal_closed"}
    if data["viewer_role"] != "buyer":
        return 403, {"ok": False, "error": "not_buyer"}
    if not (row["peer"] or "").strip():
        return 400, {"ok": False, "error": "peer_pending"}
    if paid != 0:
        return 400, {"ok": False, "error": "already_paid"}
    with db() as conn:
        conn.execute("UPDATE deals SET paid = 1 WHERE deal_id = ?", (row["deal_id"],))
        row = conn.execute(
            "SELECT * FROM deals WHERE deal_id = ?", (row["deal_id"],)
        ).fetchone()
    return 200, {"ok": True, "deal": deal_json(row, tg_id)}


def confirm_deal(tg_id: int, number: str) -> tuple[int, dict]:
    if not is_admin(tg_id):
        return 403, {"ok": False, "error": "not_admin"}
    row = deal_for_party(tg_id, number)
    if row is None:
        return 404, {"ok": False, "error": "not_found"}
    role = str(row["role"] or "seller")
    creator = int(row["tg_id"])
    is_buyer = (role == "buyer") if tg_id == creator else (role == "seller")
    if not is_buyer:
        return 403, {"ok": False, "error": "not_buyer"}
    if not (row["peer"] or "").strip():
        return 400, {"ok": False, "error": "peer_pending"}
    status = str(row["status"] or "new")
    paid = int(row["paid"] or 0) if "paid" in row.keys() else 0
    if status in ("cancelled", "done"):
        return 400, {"ok": False, "error": "deal_closed"}
    if paid >= 2:
        return 400, {"ok": False, "error": "already_confirmed"}
    with db() as conn:
        conn.execute("UPDATE deals SET paid = 2 WHERE deal_id = ?", (row["deal_id"],))
        row = conn.execute(
            "SELECT * FROM deals WHERE deal_id = ?", (row["deal_id"],)
        ).fetchone()
    return 200, {"ok": True, "deal": deal_json(row, tg_id)}


# ---------------------------------------------------------------------------
# HTTP
# ---------------------------------------------------------------------------

class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(BASE), **kwargs)

    def log_message(self, fmt: str, *args) -> None:
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))

    def send_json(self, status: int, payload: dict) -> None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def read_json(self) -> dict:
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = 0
        if length <= 0:
            return {}
        try:
            return json.loads(self.rfile.read(length).decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return {}

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        if path == "/tonconnect-manifest.json":
            host = (self.headers.get("X-Forwarded-Host") or self.headers.get("Host") or "127.0.0.1:8901")
            host = host.split(",")[0].strip()
            proto = (self.headers.get("X-Forwarded-Proto") or "").split(",")[0].strip()
            if not proto:
                proto = "http" if host.startswith(("127.0.0.1", "localhost")) else "https"
            base = f"{proto}://{host}"
            self.send_json(200, {
                "url": base,
                "name": "Atlanta Market",
                "iconUrl": base + "/logo.png",
            })
            return
        if path == "/api/health":
            self.send_json(200, {"ok": True})
            return
        if path == "/api/deals":
            query = parse_qsl(parsed.query, keep_blank_values=True)
            query_map: dict[str, list[str]] = {}
            for key, value in query:
                query_map.setdefault(key, []).append(value)
            viewer = viewer_from(self, query_map, {})
            if viewer is None:
                self.send_json(401, {"ok": False, "error": "unauthorized"})
                return
            if is_blocked(viewer):
                log_action(viewer, "blocked_attempt", "mini_app GET /api/deals")
                self.send_json(403, {"ok": False, "error": "blocked"})
                return
            log_action(viewer, "mini_app_deals", "")
            self.send_json(200, list_deals(viewer))
            return
        if path == "/api/me":
            query = parse_qsl(parsed.query, keep_blank_values=True)
            query_map: dict[str, list[str]] = {}
            for key, value in query:
                query_map.setdefault(key, []).append(value)
            tg_user = verify_init_data(self.headers.get("X-Init-Data", "")) or {}
            viewer = viewer_from(self, query_map, {})
            if viewer is None:
                self.send_json(401, {"ok": False, "error": "unauthorized"})
                return
            if is_blocked(viewer):
                log_action(viewer, "blocked_attempt", "mini_app GET /api/me")
                self.send_json(403, {"ok": False, "error": "blocked"})
                return
            log_action(viewer, "mini_app_open", "profile")
            self.send_json(200, me_payload(viewer, tg_user))
            return
        if path == "/":
            self.path = "/index.html"
        super().do_GET()

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        query = parse_qsl(parsed.query, keep_blank_values=True)
        query_map: dict[str, list[str]] = {}
        for key, value in query:
            query_map.setdefault(key, []).append(value)
        body = self.read_json()
        if not path.startswith("/api/"):
            self.send_json(404, {"ok": False, "error": "not_found"})
            return
        viewer = viewer_from(self, query_map, body)
        if viewer is None:
            self.send_json(401, {"ok": False, "error": "unauthorized"})
            return
        if is_blocked(viewer):
            log_action(viewer, "blocked_attempt", f"mini_app POST {path}")
            self.send_json(403, {"ok": False, "error": "blocked"})
            return
        if path == "/api/deals":
            status, payload = create_deal(viewer, body)
            action = "mini_app_deal_created"
            detail = f"#{payload.get('deal', {}).get('number', '')}"
        elif path == "/api/deals/cancel":
            status, payload = cancel_deal(viewer, str(body.get("number") or ""))
            action = "mini_app_deal_cancelled"
            detail = f"#{body.get('number', '')}"
        elif path == "/api/deals/pay":
            status, payload = pay_deal(viewer, str(body.get("number") or ""))
            action = "mini_app_deal_paid"
            detail = f"#{body.get('number', '')}"
        elif path == "/api/deals/confirm":
            status, payload = confirm_deal(viewer, str(body.get("number") or ""))
            action = "mini_app_deal_confirmed"
            detail = f"#{body.get('number', '')}"
        else:
            status, payload = 404, {"ok": False, "error": "not_found"}
            action, detail = "", ""
        if action:
            if not payload.get("ok"):
                detail += f" · error: {payload.get('error', '')}"
            log_action(viewer, action, detail)
        self.send_json(status, payload)


def main() -> None:
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8901
    init_db()
    mimetypes.add_type("font/woff2", ".woff2")
    mimetypes.add_type("image/webp", ".webp")
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"Atlanta Market on http://127.0.0.1:{port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
