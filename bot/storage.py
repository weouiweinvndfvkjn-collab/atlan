"""SQLite-backed FSM storage.

Keeps the dialogue state on disk, so a bot restart does not drop the user's
half-finished deal (amount, country, card and so on).
"""
from __future__ import annotations

import asyncio
import json
import sqlite3
import time
from contextlib import closing
from pathlib import Path
from typing import Any, Mapping

from aiogram.fsm.state import State
from aiogram.fsm.storage.base import BaseStorage, StorageKey

TTL_SECONDS = 3 * 24 * 3600


class SQLiteStorage(BaseStorage):
    def __init__(self, path: Path | str) -> None:
        self.path = str(path)
        with closing(self._connect()) as conn, conn:
            conn.execute(
                "CREATE TABLE IF NOT EXISTS fsm ("
                "key TEXT PRIMARY KEY, state TEXT, data TEXT NOT NULL DEFAULT '{}', "
                "updated_at REAL NOT NULL)"
            )

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        return conn

    @staticmethod
    def _key(key: StorageKey) -> str:
        return ":".join([
            str(key.bot_id),
            str(key.chat_id),
            str(key.user_id),
            str(key.thread_id or 0),
            key.business_connection_id or "",
            key.destiny,
            "1" if key.is_guest else "0",
        ])

    def _read(self, key: StorageKey) -> sqlite3.Row | None:
        with closing(self._connect()) as conn, conn:
            row = conn.execute(
                "SELECT state, data, updated_at FROM fsm WHERE key = ?", (self._key(key),)
            ).fetchone()
            if row and time.time() - row["updated_at"] > TTL_SECONDS:
                conn.execute("DELETE FROM fsm WHERE key = ?", (self._key(key),))
                return None
            return row

    async def set_state(self, key: StorageKey, state: State | str | None = None) -> None:
        value = state.state if isinstance(state, State) else state

        def run() -> None:
            with closing(self._connect()) as conn, conn:
                conn.execute(
                    "INSERT INTO fsm (key, state, data, updated_at) VALUES (?, ?, '{}', ?) "
                    "ON CONFLICT(key) DO UPDATE SET state = excluded.state, "
                    "updated_at = excluded.updated_at",
                    (self._key(key), value, time.time()),
                )

        await asyncio.to_thread(run)

    async def get_state(self, key: StorageKey) -> str | None:
        row = await asyncio.to_thread(self._read, key)
        return row["state"] if row else None

    async def set_data(self, key: StorageKey, data: Mapping[str, Any]) -> None:
        payload = json.dumps(dict(data), ensure_ascii=False)

        def run() -> None:
            with closing(self._connect()) as conn, conn:
                conn.execute(
                    "INSERT INTO fsm (key, state, data, updated_at) VALUES (?, NULL, ?, ?) "
                    "ON CONFLICT(key) DO UPDATE SET data = excluded.data, "
                    "updated_at = excluded.updated_at",
                    (self._key(key), payload, time.time()),
                )

        await asyncio.to_thread(run)

    async def get_data(self, key: StorageKey) -> dict[str, Any]:
        row = await asyncio.to_thread(self._read, key)
        if not row:
            return {}
        try:
            value = json.loads(row["data"])
        except (TypeError, ValueError):
            return {}
        return value if isinstance(value, dict) else {}

    async def close(self) -> None:
        return None
