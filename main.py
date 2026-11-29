"""Единая точка входа для хостинга: Mini App (HTTP) + Telegram-бот.

BotHost и похожие панели запускают один файл. Здесь веб-сервер поднимается
в фоновом потоке на порту из PORT (по умолчанию 3000), а бот работает
long polling в основном потоке. Переменная WEB_ONLY=1 запускает только сайт.

Локальный запуск: python main.py
Только сайт:      WEB_ONLY=1 PORT=3000 python main.py
"""
from __future__ import annotations

import asyncio
import os
import sys
import threading
from pathlib import Path

BASE = Path(__file__).resolve().parent
BOT_DIR = BASE / "bot"
sys.path.insert(0, str(BOT_DIR))

import server  # noqa: E402  (index.html, gifts/, /api/*, /tonconnect-manifest.json)


def run_http() -> None:
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "3000"))
    server.init_db()
    server.mimetypes.add_type("font/woff2", ".woff2")
    server.mimetypes.add_type("image/webp", ".webp")
    handler = server.Handler  # server.Handler сам выставляет directory=str(BASE)
    httpd = server.ThreadingHTTPServer((host, port), handler)
    print(f"Atlanta Market web app on http://{host}:{port}", flush=True)
    httpd.serve_forever()


def run_bot() -> None:
    import bot as bot_app  # импорт здесь: без BOT_TOKEN сайт всё равно поднимется

    asyncio.run(bot_app.main())


def main() -> None:
    if os.getenv("WEB_ONLY", "").strip().lower() in {"1", "true", "yes"}:
        run_http()
        return
    threading.Thread(target=run_http, daemon=True).start()
    run_bot()


if __name__ == "__main__":
    main()
