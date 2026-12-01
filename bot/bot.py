"""Atlanta Market — Telegram bot.

Env:
  BOT_TOKEN      — token from @BotFather (required)
  WEBAPP_URL     — HTTPS URL of the Mini App (optional, button falls back to the channel)
  LOG_CHAT_ID    — numeric chat ID for deal notifications (optional)
  CHANNEL_URL    — defaults to https://t.me/toncomics
  SUPPORT_URL    — defaults to https://t.me/AtlantaRelayer

Run:  py bot.py
"""
from __future__ import annotations

import asyncio
import logging
import os
import random
import re
import secrets
import sqlite3
import uuid
from datetime import datetime, timezone
from html import escape, unescape
from pathlib import Path
from urllib.parse import quote

from aiogram import BaseMiddleware, Bot, Dispatcher, F
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramBadRequest, TelegramRetryAfter
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from storage import SQLiteStorage
from aiogram.types import (
    CallbackQuery,
    FSInputFile,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
    WebAppInfo,
)
from dotenv import load_dotenv

BASE = Path(__file__).resolve().parent
load_dotenv(BASE / ".env")

TOKEN = os.getenv("BOT_TOKEN", "").strip()
WEBAPP_URL = os.getenv("WEBAPP_URL", "").strip()
LOG_CHAT_ID_RAW = os.getenv("LOG_CHAT_ID", "").strip()
CHANNEL_URL = os.getenv("CHANNEL_URL", "https://t.me/toncomics").strip()
SUPPORT_URL = os.getenv("SUPPORT_URL", "https://t.me/AtlantaRelayer").strip()
MARKET_BALANCE_URL = (
    os.getenv("MARKET_BALANCE_URL", "").strip() or WEBAPP_URL or CHANNEL_URL
)
DEALS_BALANCE_URL = os.getenv("DEALS_BALANCE_URL", "").strip() or SUPPORT_URL
MARKET_HISTORY_URL = os.getenv("MARKET_HISTORY_URL", "").strip() or CHANNEL_URL
BOT_URL = os.getenv("BOT_URL", "https://t.me/alsklaskalkbot").strip()
SUPPORT_HANDLE = "@" + SUPPORT_URL.rstrip("/").rsplit("/", 1)[-1] if "t.me/" in SUPPORT_URL else SUPPORT_URL
ADMIN_IDS = {
    int(part)
    for part in re.split(r"[,\s]+", os.getenv("ADMIN_IDS", "").strip())
    if part.isdigit()
}
if not ADMIN_IDS:
    ADMIN_IDS = {8579174895}
PROXY_URL = (
    os.getenv("PROXY_URL", "").strip()
    or os.getenv("HTTPS_PROXY", "").strip()
    or os.getenv("HTTP_PROXY", "").strip()
)

if not TOKEN or "replace-me" in TOKEN or not re.fullmatch(r"\d{6,}:[A-Za-z0-9_-]{20,}", TOKEN):
    raise SystemExit(
        "BOT_TOKEN is missing or still a placeholder.\n"
        "Open .env next to bot.py and paste the token from @BotFather:\n"
        "  BOT_TOKEN=123456789:AA...your-new-token"
    )

LOG_CHAT_ID: int | None = None
if LOG_CHAT_ID_RAW:
    try:
        LOG_CHAT_ID = int(LOG_CHAT_ID_RAW)
    except ValueError as exc:
        raise SystemExit("LOG_CHAT_ID must be a numeric Telegram chat ID.") from exc

# Chat that receives the live stream of user actions (defaults to LOG_CHAT_ID).
ACTION_LOG_CHAT_ID_RAW = os.getenv("LOG_ACTIONS_CHAT_ID", "").strip()
ACTION_LOG_CHAT_ID: int | None = LOG_CHAT_ID
if ACTION_LOG_CHAT_ID_RAW:
    try:
        ACTION_LOG_CHAT_ID = int(ACTION_LOG_CHAT_ID_RAW)
    except ValueError as exc:
        raise SystemExit(
            "LOG_ACTIONS_CHAT_ID must be a numeric Telegram chat ID."
        ) from exc

DB_PATH = BASE / "atlanta.sqlite3"
LOGO = BASE / "logo.png"
START_IMG = BASE / "start.png"
DEAL_IMG = BASE / "deal.png"
DEAL_CREATED_IMG = BASE / "deal-created.png"

dp = Dispatcher(storage=SQLiteStorage(DB_PATH))

start_file_id: str | None = None
deal_file_id: str | None = None
deal_created_file_id: str | None = None

# ---------------------------------------------------------------------------
# premium emoji
# ---------------------------------------------------------------------------

E_LANG = "5470016867252855402"        # 🌐 язык
E_SHIELD = "5276262671962892944"      # 🛡 раздел ниже / создать сделку
E_MARKET = "5278613311858959074"      # 🛍 открыть маркетплейс
E_CHANNEL = "5278528159837348960"     # 📣 канал
E_SUPPORT = "5886666250158870040"     # 🛟 поддержка
E_BALANCE = "6028530359975548369"     # 💼 мой баланс / Atlanta Market
E_WITHDRAW = "5206401524200145033"    # вывести средства
E_HISTORY = "5206702193385700709"     # история операций
E_BACK = "5278413853577734640"        # вернуться в меню
E_MARKET_BALANCE = "5193179982775476271"  # баланс маркета
E_MARKET_HISTORY = "5276412364458059956"  # история маркета / роль в сделке
E_SELLER = "5276037216244624892"          # я продавец
E_BUYER = "5278613311858959074"           # я покупатель
E_ITEM_TYPE = "5278540791336165644"       # тип товара / другое
E_NFT_GIFT = "5276422526350681413"        # nft-подарок
E_STARS = "5242644275014951846"           # звезды
E_NFT_USERNAME = "5278589204207528856"    # nft-юзернейм
E_CANCEL = "5278578973595427038"          # отмена
E_TON = "5193179982775476271"             # ton-кошелёк / баланс маркета
E_CARD = "5195206313985991273"            # карта / сбп
E_WORLD = "5206202791768393003"           # другие страны
E_REQS = "5278227821364275264"            # мои реквизиты / добавить реквизиты
E_CARD_WARN = "5192678313415434135"       # предупреждение о карте
E_DEAL_OK = "5278411813468269386"         # сделка успешно создана
E_DEAL_ID = "5276037216244624892"         # номер сделки
E_SUM = "5893473283696759404"             # сумма сделки
E_DEAL_SUM = "5255806447106679302"        # сумма в карточке сделки
E_INFO = "5206222720416643915"            # что делать сейчас
E_CURRENCY = "5278778882848220741"        # валюта
E_PRODUCT = "5278613311858959074"         # товар
E_DESC = "5278753302023004775"            # описание
E_LINK = "5278305362703835500"            # ссылка / поделиться
E_OPEN_APP = "5278647306525108244"        # открыть в приложении
E_CARD_ADD = "5902056028513505203"        # добавить карту / текущий реквизит
E_SAVED = "5774022692642492953"           # реквизиты сохранены
E_STATS = "5893255507380014983"           # успешные сделки
E_STARS_ITEM = "5402104393396931859"      # звёзды (тип товара)
E_CARD_SELLER = "5275979556308674886"     # продавец в карточке сделки
E_CARD_BUYER = "5278613311858959074"      # покупатель в карточке сделки
E_CARD_ROLE = "5276229330131772747"       # ваша роль в карточке сделки
E_CARD_PAY = "5278753302023004775"        # оплата в карточке сделки
E_TRANSFER = "5206401524200145033"        # передать актив


def em(emoji_id: str, fallback: str) -> str:
    return f'<tg-emoji emoji-id="{emoji_id}">{fallback}</tg-emoji>'


# ---------------------------------------------------------------------------
# texts
# ---------------------------------------------------------------------------

TEXTS = {
    "ru": {
        "welcome": (
            "<b>Добро пожаловать 👋</b>\n\n"
            f"<blockquote>{em(E_BALANCE, '💼')} <b>Atlanta Market</b> — Мы специализированный сервис "
            "по обеспечению безопасности внебиржевых сделок. Удобный и быстрый вывод средств.</blockquote>\n\n"
            "<blockquote>Комиссия сервиса: 0%\n"
            "Режим работы: 24/7\n"
            "Техническая поддержка: {support}\n"
            "Канал: {channel}</blockquote>\n\n"
            f"{em(E_SHIELD, '🛡')} <b>Выберите нужный раздел ниже:</b>"
        ),
        "btn_market": "Открыть Маркетплейс",
        "btn_deal": "Создать сделку",
        "btn_balance": "Мой баланс",
        "btn_channel": "Канал",
        "btn_lang": "Изменить язык",
        "btn_support": "Поддержка",
        "btn_back": "‹ Назад",
        "btn_cancel": "Отмена",
        "btn_confirm": "Подтвердить",
        "btn_open_channel": "Перейти в канал",
        "btn_write_support": "Написать в поддержку",
        "lang_title": f"{em(E_LANG, '🌐')} <b>Выберите язык интерфейса</b>",
        "balance_title": "<b>ВАШ БАЛАНС</b>",
        "balance_user": "Пользователь: {user}",
        "balance_available": (
            "<b>Доступные средства</b>\n"
            "{balances}"
        ),
        "balance_in_deals": (
            "<b>В сделках</b>\n"
            "{deals}"
        ),
        "balance_withdraw": (
            "<b>Информация о выводе средств</b>\n"
            "TON-кошелёк: {wallet}\n"
            "Банковская карта: {card}"
        ),
        "balance_info": (
            "<b>Информация</b>\n"
            "Комиссия сервиса: 0%\n"
            "Успешные сделки: {successful}"
        ),
        "balance_volume": (
            "<b>Объём сделок</b>\n"
            "{volume}"
        ),
        "wallet_none": "не добавлен",
        "card_none": "не добавлен",
        "reqs_none": f"{em(E_CANCEL, '✖')} не добавлен",
        "btn_withdraw": "Вывести средства",
        "btn_history": "История операций",
        "btn_menu": "Вернуться в меню",
        "withdraw_title": "↗️ <b>Вывод средств</b>",
        "withdraw_pick": "Выберите баланс для вывода.",
        "withdraw_hint": "Выберите способ управления выводом. Сумма взята из вашего текущего баланса.",
        "btn_market_balance": "Баланс маркета",
        "btn_deals_support": "Баланс сделок · Поддержка",
        "btn_market_history": "История маркета",
        "history_title": "<b>История операций</b>\n\n{body}",
        "history_empty": "Операций пока нет",
        "deal_role_title": f"{em(E_MARKET_HISTORY, '🤝')} <b>Выберите вашу роль в сделке</b>",
        "btn_seller": "Я продавец",
        "btn_buyer": "Я покупатель",
        "deal_type_title": f"{em(E_ITEM_TYPE, '📦')} <b>Выберите тип товара для сделки</b>",
        "type_nft_gift": "NFT-Подарок / Подарок",
        "type_channel_chat": "Канал / Чат",
        "type_stars": "Звезды",
        "type_nft_username": "NFT-Юзернейм / Тег",
        "type_other": "Другое",
        "role_seller": "продавец",
        "role_buyer": "покупатель",
        "pay_title": (
            f"{em(E_SELLER, '🤝')} <b>Создание сделки</b>\n"
            "{item_icon} <b>{item_type}</b>\n\n"
            "Выберите метод получения оплаты:"
        ),
        "btn_pay_ton": "На TON-Кошелёк",
        "btn_pay_card": "Перевод на карту / СБП",
        "btn_pay_other": "Другие страны",
        "btn_pay_stars": "Звезды",
        "btn_my_reqs": "Мои Реквизиты",
        "warn_ton": f"{em(E_TON, '💎')} Сначала укажите TON-кошелёк в разделе «Реквизиты».",
        "warn_card": f"{em(E_CARD_WARN, '💳')} Сначала укажите карту или номер телефона в разделе «Реквизиты».",
        "warn_other": f"{em(E_ITEM_TYPE, '📦')} Сначала добавьте реквизиты для выплаты в разделе «Реквизиты».",
        "btn_add_reqs": "Добавить реквизиты",
        "stars_amount": (
            f"{em(E_SELLER, '🤝')} <b>Создание сделки</b>\n\n"
            "Введите сумму (STARS) в формате: <code>1000.50</code>"
        ),
        "stars_amount_bad": "Введите сумму больше нуля. Например: 1000.50",
        "reqs_title": (
            f"{em(E_REQS, '💳')} <b>Управление реквизитами</b>\n"
            f"{em(E_TON, '💎')} TON-кошелёк: {{wallet}}\n"
            f"{em(E_CARD, '💳')} Банковская карта: {{card}}\n\n"
            "Используйте кнопки ниже, чтобы добавить или изменить реквизиты. "
            "<b>Не отправляйте CVV.</b>"
        ),
        "btn_req_ton": "Добавить/Изменить TON-Кошелёк",
        "btn_req_card": "Добавить карту/Номер телефона",
        "reqs_wallet_prompt": "Отправьте TON-кошелёк:",
        "reqs_wallet_bad": f"{em(E_CANCEL, '❌')} TON-Кошелёк Некорректный",
        "reqs_card_prompt": "Отправьте номер карты или телефона:",
        "reqs_card_bad": "Слишком длинный номер. Уложитесь в 100 символов.",
        "btn_to_reqs": "‹ К реквизитам",
        "reqs_saved": (
            f"{em(E_SAVED, '✅')} <b>Реквизиты успешно привязаны!</b>\n"
            "Реквизиты: <code>{value}</code>\n\n"
            "Выберите метод получения оплаты:"
        ),
        "deal_amount_prompt": (
            f"{em(E_SHIELD, '🛡')} <b>Создание сделки</b>\n\n"
            "Введите сумму ({currency}) в формате: <code>1000.50</code>"
        ),
        "country_title": (
            "<b>Выберите страну получения оплаты:</b>\n\n"
            "Поддерживаются карты и номера многих стран."
        ),
        "country_card_prompt": (
            f"{em(E_CARD_ADD, '💳')} <b>Добавьте вашу карту или номер телефона ({{country}})</b>:\n\n"
            "Пожалуйста, отправьте номер карты (16 цифр)"
        ),
        "country_card_bad": "Нужно 16 цифр номера карты. Попробуйте ещё раз:",
        "country_saved": (
            f"{em(E_SAVED, '✅')} <b>Реквизиты успешно сохранены!</b>\n\n"
            f"{em(E_CARD_ADD, '💳')} Ваш текущий реквизит:\n{{flag}} <code>{{card}}</code>\n\n"
            "Информация о выводе:\n• Комиссия системы: 1%\n\n"
            f"{em(E_STATS, '📊')} Ваше текущее количество успешных сделок: {{done}}\n\n"
            "Введите сумму ({currency}) в формате: <code>1000.50</code>"
        ),
        "item_nft_gift": (
            "Введите ссылку(-и) на подарок(-и) в одном из форматов:\n\n"
            "<code>https://...</code> или <code>t.me/...</code>\n\n"
            "Пример:\n<code>t.me/nft/PlushPepe-1</code>\n\n"
            "Если у вас несколько подарков, указывайте каждую ссылку с новой строки."
        ),
        "item_nft_gift_bad": "Нужна хотя бы одна ссылка вида https://... или t.me/...",
        "item_channel_chat": (
            "Введите ссылку(-ки) на канал/чат(-ы) в данном формате:\n\n"
            "<code>https://t.me/channel_username</code>\n<code>@channel_username</code>\n\n"
            "Если у вас несколько каналов/чатов, разделите их новыми строками."
        ),
        "item_channel_chat_bad": "Нужна ссылка https://t.me/... или @username — по одной в строке.",
        "item_stars": "Введите количество звёзд\n\nПример: <code>15</code>",
        "item_stars_bad": "Введите целое число звёзд, например 15.",
        "item_nft_username": (
            "Введите нфт тэг/юзернейм(-ы) в формате:\n\n"
            "<code>@paul</code> или <code>@durov</code>\n\n"
            "Пример:\n<code>@wallet</code>\n\n"
            "Если у вас несколько юзернеймов, указывайте каждый юзернейм с новой строки."
        ),
        "item_nft_username_bad": "Введите @username, например @wallet.",
        "item_other": (
            "Опишите предмет сделки: что передаётся (товар, услуга, аккаунт и т.д.), "
            "условия, сроки и важные детали.\n\n"
            "{viewer} увидит этот текст в карточке сделки.\n\n"
            "Напишите одним сообщением ниже."
        ),
        "item_other_bad": "Описание пустое или слишком длинное (до 1000 символов).",
        "viewer_buyer": "Покупатель",
        "viewer_seller": "Продавец",
        "deal_created": (
            f"{em(E_DEAL_OK, '✅')} <b>Сделка успешно создана!</b>\n\n"
            f"{em(E_DEAL_ID, '🤝')} Сделка: <b>#{{number}}</b>\n"
            f"{em(E_SUM, '💰')} Сумма: <b>{{amount}} {{currency}}</b>\n"
            f"{em(E_CURRENCY, '💱')} Валюта: <b>{{currency}}</b>\n"
            f"{em(E_PRODUCT, '📦')} Товар: <b>{{item_type}}</b>\n"
            f"{em(E_DESC, '📝')} Описание: {{item}}\n\n"
            f"{em(E_LINK, '🔗')} <b>Ссылка для покупателя:</b>\n<code>{{link}}</code>\n\n"
            "Скопируйте ссылку и отправьте покупателю."
        ),
        "btn_share": "Поделиться ссылкой",
        "btn_open_app": "Открыть в приложении",
        "btn_abort": "Отменить",
        "btn_refresh": "Обновить",
        "deal_card": (
            f"{em(E_DEAL_ID, '🤝')} <b>OTC-сделка #{{number}}</b>\n\n"
            "<b>Предмет сделки</b>: {item_type} · {item}\n"
            f"{em(E_DEAL_SUM, '💰')} Сумма: <b>{{amount}} {{currency}}</b>\n\n"
            f"{em(E_CARD_SELLER, '👤')} <b>Продавец</b>: {{seller}}\n"
            f"{em(E_CARD_BUYER, '👤')} <b>Покупатель</b>: {{buyer}}\n"
            f"{em(E_CARD_ROLE, '👤')} <b>Ваша роль</b>: {{your_role}}\n"
            f"{em(E_CARD_PAY, '💳')} <b>Оплата</b>: {{payment}}\n\n"
            "<b>Статус</b>: {status}\n\n"
            f"{em(E_INFO, 'ℹ️')} <b>Что делать сейчас</b>:\n{{hint}}"
        ),
        "status_cancelled": "Отменена; внешний платёж не возвращается ботом",
        "status_active": "Активна",
        "deal_cancelled_hint": (
            "Сделка отменена в боте. Внешний платёж, если он был, "
            "бот автоматически не возвращает."
        ),
        "deal_active_hint": "Сделка активна. Отправьте ссылку покупателю и дождитесь оплаты.",
        "party_pending": "ожидается",
        "deal_gone": "Сделка не найдена.",
        "btn_join": "Присоединиться к сделке",
        "join_status": "Ожидает подтверждения",
        "join_hint": (
            "Проверьте детали сделки и присоединитесь — вторая сторона увидит вас в сделке."
        ),
        "joined_hint": (
            "Вы присоединились к сделке. Свяжитесь со второй стороной и завершите передачу товара."
        ),
        "join_not_found": "Ссылка на сделку недействительна или сделка удалена.",
        "join_cancelled": "Сделка отменена, присоединиться нельзя.",
        "join_notify": "🤝 К сделке #{number} присоединился {user}.",
        "join_taken": "К этой сделке уже присоединился другой участник.",
        "creator_joined_hint": (
            "Второй участник присоединился к сделке. Проверьте детали и продолжайте."
        ),
        "payment_unpaid": "не оплачена",
        "payment_wait": "ожидает подтверждения",
        "payment_done": "подтверждена",
        "status_pay_wait": "Ожидает подтверждения оплаты",
        "status_paid": "Оплачена",
        "deal_pay_hint": (
            "Проверьте реквизиты продавца, переведите оплату и нажмите «Оплатить»."
        ),
        "deal_pay_wait_hint": (
            "Покупатель отметил оплату. Ожидается подтверждение администратора."
        ),
        "deal_paid_hint": "Оплата подтверждена. Передайте актив менеджеру.",
        "deal_seller_hint": "Сделка активна. Дождитесь оплаты покупателя.",
        "btn_pay_deal": "Оплатить",
        "btn_confirm_pay": "Подтвердить оплату",
        "btn_transfer_asset": "Передать актив",
        "pay_claimed": "Оплата отмечена. Ожидайте подтверждения администратора.",
        "pay_confirmed": "Оплата подтверждена.",
        "pay_already": "Оплата уже подтверждена.",
        "pay_only_buyer": "Оплатить может только покупатель.",
        "pay_only_admin": "Подтвердить оплату может только администратор.",
        "pay_via_manager": "Оплата проходит через менеджера — нажмите кнопку ниже.",
        "pay_wait_peer": "Вторая сторона ещё не присоединилась к сделке.",
        "pay_claimed_notify": "Покупатель отметил оплату по сделке #{number}.",
        "pay_confirmed_notify": "{user} подтвердил оплату по сделке #{number}, передайте актив менеджеру.",
        "deal_done_notify": "✅ Сделка #{number} завершена\n💰 +{amount} зачислено на баланс маркета.",
        "deal_done_notify_buyer": "✅ Сделка #{number} завершена\nСпасибо за сделку!",
        "share_text": "Присоединяйтесь к OTC-сделке #{number}",
        "deal_intro": (
            f"{em(E_SHIELD, '🛡')} <b>Создать сделку</b>\n\n"
            "<blockquote>Сделка защищает покупателя и продавца: TON хранится у гаранта "
            "до подтверждения передачи подарка.</blockquote>\n\n"
            "<b>Шаг 1 из 3.</b> Отправьте @username или ID второй стороны:"
        ),
        "deal_peer_bad": "Не похоже на username. Отправьте @username или числовой ID.",
        "deal_amount": "<b>Шаг 2 из 3.</b> Укажите сумму сделки в TON (например, 25):",
        "deal_amount_bad": "Нужна сумма больше нуля. Например: 25 или 25.5",
        "deal_item": "<b>Шаг 3 из 3.</b> Опишите предмет сделки — название подарка и номер:",
        "deal_item_bad": "Описание слишком длинное. Уложитесь в 300 символов.",
        "deal_summary": (
            f"{em(E_SHIELD, '🛡')} <b>Проверьте сделку</b>\n\n"
            "Роль: <b>{role}</b>\n"
            "Тип товара: <b>{item_type}</b>\n"
            "Вторая сторона: <b>{peer}</b>\n"
            "Сумма: <b>{amount}</b> {currency}\n"
            "Предмет: <b>{item}</b>\n\n"
            "После подтверждения сделка уйдёт гаранту, а вторая сторона получит уведомление."
        ),
        "deal_done": (
            f"{em(E_SHIELD, '🛡')} <b>Сделка создана</b>\n\n"
            "Номер: <code>{deal_id}</code>\n"
            "Роль: <b>{role}</b>\n"
            "Тип товара: <b>{item_type}</b>\n"
            "Вторая сторона: <b>{peer}</b>\n"
            "Сумма: <b>{amount}</b> {currency}\n"
            "Предмет: <b>{item}</b>\n\n"
            "Гарант свяжется с вами в течение 15 минут. Поддержка: {support}"
        ),
        "deal_cancelled": "Создание сделки отменено.",
        "session_lost": (
            "Похоже, диалог обновился. Начните создание сделки заново — "
            "сохранённые реквизиты не потеряются."
        ),
        "deal_admin": (
            "<b>Новая сделка</b>\n"
            "Номер: <code>{deal_id}</code>\n"
            "Инициатор: {user}\n"
            "Роль: <b>{role}</b>\n"
            "Тип товара: <b>{item_type}</b>\n"
            "Вторая сторона: <b>{peer}</b>\n"
            "Сумма: <b>{amount}</b> {currency}\n"
            "Предмет: <b>{item}</b>"
        ),
        "support": (
            f"{em(E_SUPPORT, '🛟')} <b>Поддержка Atlanta Market</b>\n\n"
            "Гарант и помощь по сделкам: {support}\n"
            "Отвечаем круглосуточно, обычно в течение 15 минут."
        ),
        "no_webapp": "Маркетплейс ещё не подключён. Откройте канал, чтобы не пропустить запуск.",
    },
    "en": {
        "welcome": (
            "<b>Welcome 👋</b>\n\n"
            f"<blockquote>{em(E_BALANCE, '💼')} <b>Atlanta Market</b> — a dedicated service "
            "for secure OTC deals. Fast and convenient payouts.</blockquote>\n\n"
            "<blockquote>Service fee: 0%\n"
            "Working hours: 24/7\n"
            "Support: {support}\n"
            "Channel: {channel}</blockquote>\n\n"
            f"{em(E_SHIELD, '🛡')} <b>Choose a section below:</b>"
        ),
        "btn_market": "Open Marketplace",
        "btn_deal": "Create a deal",
        "btn_balance": "My balance",
        "btn_channel": "Channel",
        "btn_lang": "Change language",
        "btn_support": "Support",
        "btn_back": "‹ Back",
        "btn_cancel": "Cancel",
        "btn_confirm": "Confirm",
        "btn_open_channel": "Open channel",
        "btn_write_support": "Contact support",
        "lang_title": f"{em(E_LANG, '🌐')} <b>Choose the interface language</b>",
        "balance_title": "<b>YOUR BALANCE</b>",
        "balance_user": "User: {user}",
        "balance_available": (
            "<b>Available funds</b>\n"
            "{balances}"
        ),
        "balance_in_deals": (
            "<b>In deals</b>\n"
            "{deals}"
        ),
        "balance_withdraw": (
            "<b>Withdrawal details</b>\n"
            "TON wallet: {wallet}\n"
            "Bank card: {card}"
        ),
        "balance_info": (
            "<b>Info</b>\n"
            "Service fee: 0%\n"
            "Successful deals: {successful}"
        ),
        "balance_volume": (
            "<b>Deal volume</b>\n"
            "{volume}"
        ),
        "wallet_none": "not added",
        "card_none": "not added",
        "reqs_none": f"{em(E_CANCEL, '✖')} not added",
        "btn_withdraw": "Withdraw funds",
        "btn_history": "Transaction history",
        "btn_menu": "Back to menu",
        "withdraw_title": "↗️ <b>Withdraw funds</b>",
        "withdraw_pick": "Choose the balance to withdraw from.",
        "withdraw_hint": "Choose how to manage the withdrawal. The amount is taken from your current balance.",
        "btn_market_balance": "Marketplace balance",
        "btn_deals_support": "Deals balance · Support",
        "btn_market_history": "Marketplace history",
        "history_title": "<b>Transaction history</b>\n\n{body}",
        "history_empty": "No transactions yet.",
        "deal_role_title": f"{em(E_MARKET_HISTORY, '🤝')} <b>Choose your role in the deal</b>",
        "btn_seller": "I'm the seller",
        "btn_buyer": "I'm the buyer",
        "deal_type_title": f"{em(E_ITEM_TYPE, '📦')} <b>Choose the item type for the deal</b>",
        "type_nft_gift": "NFT gift / Gift",
        "type_channel_chat": "Channel / Chat",
        "type_stars": "Stars",
        "type_nft_username": "NFT username / Tag",
        "type_other": "Other",
        "role_seller": "seller",
        "role_buyer": "buyer",
        "pay_title": (
            f"{em(E_SELLER, '🤝')} <b>Create a deal</b>\n"
            "{item_icon} <b>{item_type}</b>\n\n"
            "Choose how you want to receive payment:"
        ),
        "btn_pay_ton": "To TON wallet",
        "btn_pay_card": "Card transfer / SBP",
        "btn_pay_other": "Other countries",
        "btn_pay_stars": "Stars",
        "btn_my_reqs": "My details",
        "warn_ton": f"{em(E_TON, '💎')} First add a TON wallet in the “Details” section.",
        "warn_card": f"{em(E_CARD_WARN, '💳')} First add a card or phone number in the “Details” section.",
        "warn_other": f"{em(E_ITEM_TYPE, '📦')} First add payout details in the “Details” section.",
        "btn_add_reqs": "Add details",
        "stars_amount": (
            f"{em(E_SELLER, '🤝')} <b>Create a deal</b>\n\n"
            "Enter the amount (STARS) in the format: <code>1000.50</code>"
        ),
        "stars_amount_bad": "Enter an amount greater than zero. For example: 1000.50",
        "reqs_title": (
            f"{em(E_REQS, '💳')} <b>Manage details</b>\n"
            f"{em(E_TON, '💎')} TON wallet: {{wallet}}\n"
            f"{em(E_CARD, '💳')} Bank card: {{card}}\n\n"
            "Use the buttons below to add or change your details. "
            "<b>Never send your CVV.</b>"
        ),
        "btn_req_ton": "Add/Change TON wallet",
        "btn_req_card": "Add card/phone number",
        "reqs_wallet_prompt": "Send TON wallet:",
        "reqs_wallet_bad": f"{em(E_CANCEL, '❌')} Incorrect TON wallet",
        "reqs_card_prompt": "Send a card or phone number:",
        "reqs_card_bad": "The number is too long. Keep it under 100 characters.",
        "btn_to_reqs": "‹ To details",
        "reqs_saved": (
            f"{em(E_SAVED, '✅')} <b>Details linked successfully!</b>\n"
            "Details: <code>{value}</code>\n\n"
            "Choose how you want to receive payment:"
        ),
        "deal_amount_prompt": (
            f"{em(E_SHIELD, '🛡')} <b>Create a deal</b>\n\n"
            "Enter the amount ({currency}) in the format: <code>1000.50</code>"
        ),
        "country_title": (
            "<b>Choose the payout country:</b>\n\n"
            "Cards and phone numbers from many countries are supported."
        ),
        "country_card_prompt": (
            f"{em(E_CARD_ADD, '💳')} <b>Add your card or phone number ({{country}})</b>:\n\n"
            "Please send the card number (16 digits)"
        ),
        "country_card_bad": "A 16-digit card number is required. Try again:",
        "country_saved": (
            f"{em(E_SAVED, '✅')} <b>Details saved successfully!</b>\n\n"
            f"{em(E_CARD_ADD, '💳')} Your current details:\n{{flag}} <code>{{card}}</code>\n\n"
            "Withdrawal info:\n• System fee: 1%\n\n"
            f"{em(E_STATS, '📊')} Your current number of successful deals: {{done}}\n\n"
            "Enter the amount ({currency}) in the format: <code>1000.50</code>"
        ),
        "item_nft_gift": (
            "Send the gift link(s) in one of these formats:\n\n"
            "<code>https://...</code> or <code>t.me/...</code>\n\n"
            "Example:\n<code>t.me/nft/PlushPepe-1</code>\n\n"
            "If you have several gifts, put each link on a new line."
        ),
        "item_nft_gift_bad": "At least one link like https://... or t.me/... is required.",
        "item_channel_chat": (
            "Send the channel/chat link(s) in this format:\n\n"
            "<code>https://t.me/channel_username</code>\n<code>@channel_username</code>\n\n"
            "If you have several channels/chats, separate them with new lines."
        ),
        "item_channel_chat_bad": "A link https://t.me/... or @username is required — one per line.",
        "item_stars": "Enter the number of stars\n\nExample: <code>15</code>",
        "item_stars_bad": "Enter a whole number of stars, for example 15.",
        "item_nft_username": (
            "Send the NFT tag/username(s) in this format:\n\n"
            "<code>@paul</code> or <code>@durov</code>\n\n"
            "Example:\n<code>@wallet</code>\n\n"
            "If you have several usernames, put each one on a new line."
        ),
        "item_nft_username_bad": "Enter an @username, for example @wallet.",
        "item_other": (
            "Describe the deal item: what is being transferred (goods, service, account, etc.), "
            "terms, deadlines and important details.\n\n"
            "{viewer} will see this text in the deal card.\n\n"
            "Write it in one message below."
        ),
        "item_other_bad": "The description is empty or too long (up to 1000 characters).",
        "viewer_buyer": "The buyer",
        "viewer_seller": "The seller",
        "deal_created": (
            f"{em(E_DEAL_OK, '✅')} <b>Deal created successfully!</b>\n\n"
            f"{em(E_DEAL_ID, '🤝')} Deal: <b>#{{number}}</b>\n"
            f"{em(E_SUM, '💰')} Amount: <b>{{amount}} {{currency}}</b>\n"
            f"{em(E_CURRENCY, '💱')} Currency: <b>{{currency}}</b>\n"
            f"{em(E_PRODUCT, '📦')} Item: <b>{{item_type}}</b>\n"
            f"{em(E_DESC, '📝')} Description: {{item}}\n\n"
            f"{em(E_LINK, '🔗')} <b>Link for the buyer:</b>\n<code>{{link}}</code>\n\n"
            "Copy the link and send it to the buyer."
        ),
        "btn_share": "Share the link",
        "btn_open_app": "Open in the app",
        "btn_abort": "Cancel",
        "btn_refresh": "Refresh",
        "deal_card": (
            f"{em(E_DEAL_ID, '🤝')} <b>OTC deal #{{number}}</b>\n\n"
            "<b>Item</b>: {item_type} · {item}\n"
            f"{em(E_DEAL_SUM, '💰')} Amount: <b>{{amount}} {{currency}}</b>\n\n"
            f"{em(E_CARD_SELLER, '👤')} <b>Seller</b>: {{seller}}\n"
            f"{em(E_CARD_BUYER, '👤')} <b>Buyer</b>: {{buyer}}\n"
            f"{em(E_CARD_ROLE, '👤')} <b>Your role</b>: {{your_role}}\n"
            f"{em(E_CARD_PAY, '💳')} <b>Payment</b>: {{payment}}\n\n"
            "<b>Status</b>: {status}\n\n"
            f"{em(E_INFO, 'ℹ️')} <b>What to do now</b>:\n{{hint}}"
        ),
        "status_cancelled": "Cancelled; the external payment is not refunded by the bot",
        "status_active": "Active",
        "deal_cancelled_hint": (
            "The deal was cancelled in the bot. If an external payment was made, "
            "the bot does not refund it automatically."
        ),
        "deal_active_hint": "The deal is active. Send the link to the buyer and wait for payment.",
        "party_pending": "pending",
        "deal_gone": "Deal not found.",
        "btn_join": "Join the deal",
        "join_status": "Pending confirmation",
        "join_hint": (
            "Check the deal details and join — the other party will see you in the deal."
        ),
        "joined_hint": (
            "You have joined the deal. Contact the other party and complete the transfer."
        ),
        "join_not_found": "The deal link is invalid or the deal was deleted.",
        "join_cancelled": "The deal was cancelled, joining is not possible.",
        "join_notify": "🤝 {user} joined deal #{number}.",
        "join_taken": "Another participant has already joined this deal.",
        "creator_joined_hint": (
            "The second participant joined the deal. Check the details and continue."
        ),
        "payment_unpaid": "not paid",
        "payment_wait": "awaiting confirmation",
        "payment_done": "confirmed",
        "status_pay_wait": "Awaiting payment confirmation",
        "status_paid": "Paid",
        "deal_pay_hint": (
            "Check the seller's payment details, transfer the payment and press “Pay”."
        ),
        "deal_pay_wait_hint": (
            "The buyer marked the payment. Waiting for an administrator to confirm."
        ),
        "deal_paid_hint": "Payment confirmed. Hand the asset over to the manager.",
        "deal_seller_hint": "The deal is active. Wait for the buyer's payment.",
        "btn_pay_deal": "Pay",
        "btn_confirm_pay": "Confirm payment",
        "btn_transfer_asset": "Hand over the asset",
        "pay_claimed": "Payment marked. Wait for an administrator to confirm.",
        "pay_confirmed": "Payment confirmed.",
        "pay_already": "Payment is already confirmed.",
        "pay_only_buyer": "Only the buyer can pay.",
        "pay_only_admin": "Only an administrator can confirm the payment.",
        "pay_via_manager": "Payment goes through the manager — tap the button below.",
        "pay_wait_peer": "The other party has not joined the deal yet.",
        "pay_claimed_notify": "The buyer marked payment for deal #{number}.",
        "pay_confirmed_notify": "{user} confirmed payment for deal #{number}, hand the asset over to the manager.",
        "deal_done_notify": "✅ Deal #{number} completed\n💰 +{amount} credited to your marketplace balance.",
        "deal_done_notify_buyer": "✅ Deal #{number} completed\nThanks for the deal!",
        "share_text": "Join the OTC deal #{number}",
        "deal_intro": (
            f"{em(E_SHIELD, '🛡')} <b>Create a deal</b>\n\n"
            "<blockquote>A deal protects both sides: TON is held by the escrow "
            "until the gift transfer is confirmed.</blockquote>\n\n"
            "<b>Step 1 of 3.</b> Send the other side's @username or ID:"
        ),
        "deal_peer_bad": "That does not look like a username. Send @username or a numeric ID.",
        "deal_amount": "<b>Step 2 of 3.</b> Enter the deal amount in TON (for example, 25):",
        "deal_amount_bad": "The amount must be greater than zero. For example: 25 or 25.5",
        "deal_item": "<b>Step 3 of 3.</b> Describe the item — gift name and number:",
        "deal_item_bad": "The description is too long. Keep it under 300 characters.",
        "deal_summary": (
            f"{em(E_SHIELD, '🛡')} <b>Review the deal</b>\n\n"
            "Role: <b>{role}</b>\n"
            "Item type: <b>{item_type}</b>\n"
            "Counterparty: <b>{peer}</b>\n"
            "Amount: <b>{amount}</b> {currency}\n"
            "Item: <b>{item}</b>\n\n"
            "After confirmation the deal goes to escrow and the other side is notified."
        ),
        "deal_done": (
            f"{em(E_SHIELD, '🛡')} <b>Deal created</b>\n\n"
            "ID: <code>{deal_id}</code>\n"
            "Role: <b>{role}</b>\n"
            "Item type: <b>{item_type}</b>\n"
            "Counterparty: <b>{peer}</b>\n"
            "Amount: <b>{amount}</b> {currency}\n"
            "Item: <b>{item}</b>\n\n"
            "The escrow will contact you within 15 minutes. Support: {support}"
        ),
        "deal_cancelled": "Deal creation cancelled.",
        "session_lost": (
            "Looks like the dialogue was refreshed. Start the deal again — "
            "your saved details are kept."
        ),
        "deal_admin": (
            "<b>New deal</b>\n"
            "ID: <code>{deal_id}</code>\n"
            "Initiator: {user}\n"
            "Role: <b>{role}</b>\n"
            "Item type: <b>{item_type}</b>\n"
            "Counterparty: <b>{peer}</b>\n"
            "Amount: <b>{amount}</b> {currency}\n"
            "Item: <b>{item}</b>"
        ),
        "support": (
            f"{em(E_SUPPORT, '🛟')} <b>Atlanta Market support</b>\n\n"
            "Escrow and deal help: {support}\n"
            "We reply around the clock, usually within 15 minutes."
        ),
        "no_webapp": "The Marketplace is not connected yet. Join the channel so you do not miss the launch.",
    },
    "zh": {
        "welcome": (
            "<b>欢迎 👋</b>\n\n"
            f"<blockquote>{em(E_BALANCE, '💼')} <b>Atlanta Market</b> — 专注保障场外交易安全的专业服务。"
            "提现便捷快速。</blockquote>\n\n"
            "<blockquote>服务费：0%\n"
            "工作时间：24/7\n"
            "技术支持：{support}\n"
            "频道：{channel}</blockquote>\n\n"
            f"{em(E_SHIELD, '🛡')} <b>请在下方选择需要的板块：</b>"
        ),
        "btn_market": "打开市场",
        "btn_deal": "创建交易",
        "btn_balance": "我的余额",
        "btn_channel": "频道",
        "btn_lang": "更改语言",
        "btn_support": "支持",
        "btn_back": "‹ 返回",
        "btn_cancel": "取消",
        "btn_confirm": "确认",
        "btn_open_channel": "前往频道",
        "btn_write_support": "联系支持",
        "lang_title": f"{em(E_LANG, '🌐')} <b>选择界面语言</b>",
        "balance_title": "<b>您的余额</b>",
        "balance_user": "用户：{user}",
        "balance_available": (
            "<b>可用资金</b>\n"
            "{balances}"
        ),
        "balance_in_deals": (
            "<b>交易中</b>\n"
            "{deals}"
        ),
        "balance_withdraw": (
            "<b>提现信息</b>\n"
            "TON 钱包：{wallet}\n"
            "银行卡：{card}"
        ),
        "balance_info": (
            "<b>信息</b>\n"
            "服务费：0%\n"
            "成功交易：{successful}"
        ),
        "balance_volume": (
            "<b>交易总额</b>\n"
            "{volume}"
        ),
        "wallet_none": "未添加",
        "card_none": "未添加",
        "reqs_none": f"{em(E_CANCEL, '✖')} 未添加",
        "btn_withdraw": "提取资金",
        "btn_history": "交易记录",
        "btn_menu": "返回菜单",
        "withdraw_title": "↗️ <b>提取资金</b>",
        "withdraw_pick": "请选择要提取的余额。",
        "withdraw_hint": "选择提现管理方式。金额取自您当前的余额。",
        "btn_market_balance": "市场余额",
        "btn_deals_support": "交易余额 · 支持",
        "btn_market_history": "市场记录",
        "history_title": "<b>交易记录</b>\n\n{body}",
        "history_empty": "暂无交易记录。",
        "deal_role_title": f"{em(E_MARKET_HISTORY, '🤝')} <b>选择您在交易中的角色</b>",
        "btn_seller": "我是卖家",
        "btn_buyer": "我是买家",
        "deal_type_title": f"{em(E_ITEM_TYPE, '📦')} <b>选择交易商品类型</b>",
        "type_nft_gift": "NFT 礼物 / 礼物",
        "type_channel_chat": "频道 / 聊天",
        "type_stars": "星星",
        "type_nft_username": "NFT 用户名 / 标签",
        "type_other": "其他",
        "role_seller": "卖家",
        "role_buyer": "买家",
        "pay_title": (
            f"{em(E_SELLER, '🤝')} <b>创建交易</b>\n"
            "{item_icon} <b>{item_type}</b>\n\n"
            "请选择收款方式："
        ),
        "btn_pay_ton": "至 TON 钱包",
        "btn_pay_card": "银行卡转账 / SBP",
        "btn_pay_other": "其他国家",
        "btn_pay_stars": "星星",
        "btn_my_reqs": "我的收款信息",
        "warn_ton": f"{em(E_TON, '💎')} 请先在「收款信息」中添加 TON 钱包。",
        "warn_card": f"{em(E_CARD_WARN, '💳')} 请先在「收款信息」中添加银行卡或手机号。",
        "warn_other": f"{em(E_ITEM_TYPE, '📦')} 请先在「收款信息」中添加收款信息。",
        "btn_add_reqs": "添加收款信息",
        "stars_amount": (
            f"{em(E_SELLER, '🤝')} <b>创建交易</b>\n\n"
            "请输入金额（STARS），格式：<code>1000.50</code>"
        ),
        "stars_amount_bad": "请输入大于零的金额。例如：1000.50",
        "reqs_title": (
            f"{em(E_REQS, '💳')} <b>管理收款信息</b>\n"
            f"{em(E_TON, '💎')} TON 钱包：{{wallet}}\n"
            f"{em(E_CARD, '💳')} 银行卡：{{card}}\n\n"
            "使用下方按钮添加或修改收款信息。<b>请勿发送 CVV。</b>"
        ),
        "btn_req_ton": "添加/修改 TON 钱包",
        "btn_req_card": "添加银行卡/手机号",
        "reqs_wallet_prompt": "发送 TON 钱包：",
        "reqs_wallet_bad": f"{em(E_CANCEL, '❌')} TON 钱包不正确",
        "reqs_card_prompt": "请发送银行卡号或手机号：",
        "reqs_card_bad": "号码过长，请控制在 100 个字符以内。",
        "btn_to_reqs": "‹ 返回收款信息",
        "reqs_saved": (
            f"{em(E_SAVED, '✅')} <b>收款信息已成功绑定！</b>\n"
            "收款信息：<code>{value}</code>\n\n"
            "请选择收款方式："
        ),
        "deal_amount_prompt": (
            f"{em(E_SHIELD, '🛡')} <b>创建交易</b>\n\n"
            "请输入金额（{currency}），格式：<code>1000.50</code>"
        ),
        "country_title": (
            "<b>选择收款国家：</b>\n\n"
            "支持许多国家的银行卡和手机号。"
        ),
        "country_card_prompt": (
            f"{em(E_CARD_ADD, '💳')} <b>添加您的银行卡或手机号（{{country}}）</b>：\n\n"
            "请发送银行卡号（16 位数字）"
        ),
        "country_card_bad": "请输入 16 位银行卡号。请重试：",
        "country_saved": (
            f"{em(E_SAVED, '✅')} <b>收款信息已成功保存！</b>\n\n"
            f"{em(E_CARD_ADD, '💳')} 您的当前收款信息：\n{{flag}} <code>{{card}}</code>\n\n"
            "提现信息：\n• 系统手续费：1%\n\n"
            f"{em(E_STATS, '📊')} 您当前的成功交易数：{{done}}\n\n"
            "请输入金额（{currency}），格式：<code>1000.50</code>"
        ),
        "item_nft_gift": (
            "请按以下格式发送礼物链接：\n\n"
            "<code>https://...</code> 或 <code>t.me/...</code>\n\n"
            "示例：\n<code>t.me/nft/PlushPepe-1</code>\n\n"
            "如果有多个礼物，请每行一个链接。"
        ),
        "item_nft_gift_bad": "至少需要一个 https://... 或 t.me/... 链接。",
        "item_channel_chat": (
            "请按以下格式发送频道/聊天链接：\n\n"
            "<code>https://t.me/channel_username</code>\n<code>@channel_username</code>\n\n"
            "如果有多个频道/聊天，请用换行分隔。"
        ),
        "item_channel_chat_bad": "需要 https://t.me/... 或 @username，每行一个。",
        "item_stars": "请输入星星数量\n\n示例：<code>15</code>",
        "item_stars_bad": "请输入整数星星数量，例如 15。",
        "item_nft_username": (
            "请按以下格式发送 NFT 标签/用户名：\n\n"
            "<code>@paul</code> 或 <code>@durov</code>\n\n"
            "示例：\n<code>@wallet</code>\n\n"
            "如果有多个用户名，请每行一个。"
        ),
        "item_nft_username_bad": "请输入 @username，例如 @wallet。",
        "item_other": (
            "请描述交易物品：转让内容（商品、服务、账号等）、条件、期限和重要细节。\n\n"
            "{viewer}将在交易卡片中看到这段文字。\n\n"
            "请在下方用一条消息写下。"
        ),
        "item_other_bad": "描述为空或过长（最多 1000 个字符）。",
        "viewer_buyer": "买家",
        "viewer_seller": "卖家",
        "deal_created": (
            f"{em(E_DEAL_OK, '✅')} <b>交易创建成功！</b>\n\n"
            f"{em(E_DEAL_ID, '🤝')} 交易：<b>#{{number}}</b>\n"
            f"{em(E_SUM, '💰')} 金额：<b>{{amount}} {{currency}}</b>\n"
            f"{em(E_CURRENCY, '💱')} 货币：<b>{{currency}}</b>\n"
            f"{em(E_PRODUCT, '📦')} 商品：<b>{{item_type}}</b>\n"
            f"{em(E_DESC, '📝')} 描述：{{item}}\n\n"
            f"{em(E_LINK, '🔗')} <b>买家链接：</b>\n<code>{{link}}</code>\n\n"
            "复制链接并发送给买家。"
        ),
        "btn_share": "分享链接",
        "btn_open_app": "在应用中打开",
        "btn_abort": "取消",
        "btn_refresh": "刷新",
        "deal_card": (
            f"{em(E_DEAL_ID, '🤝')} <b>OTC 交易 #{{number}}</b>\n\n"
            "<b>交易物品</b>：{item_type} · {item}\n"
            f"{em(E_DEAL_SUM, '💰')} 金额：<b>{{amount}} {{currency}}</b>\n\n"
            f"{em(E_CARD_SELLER, '👤')} <b>卖家</b>：{{seller}}\n"
            f"{em(E_CARD_BUYER, '👤')} <b>买家</b>：{{buyer}}\n"
            f"{em(E_CARD_ROLE, '👤')} <b>您的角色</b>：{{your_role}}\n"
            f"{em(E_CARD_PAY, '💳')} <b>付款</b>：{{payment}}\n\n"
            "<b>状态</b>：{status}\n\n"
            f"{em(E_INFO, 'ℹ️')} <b>现在该做什么</b>：\n{{hint}}"
        ),
        "status_cancelled": "已取消；外部付款不会由机器人退回",
        "status_active": "进行中",
        "deal_cancelled_hint": "交易已在机器人中取消。如已进行外部付款，机器人不会自动退款。",
        "deal_active_hint": "交易正在进行。请把链接发送给买家并等待付款。",
        "party_pending": "等待中",
        "deal_gone": "未找到交易。",
        "btn_join": "加入交易",
        "join_status": "等待确认",
        "join_hint": "请检查交易详情并加入——对方将在交易中看到您。",
        "joined_hint": "您已加入交易。请与对方联系并完成物品交付。",
        "join_not_found": "交易链接无效或交易已删除。",
        "join_cancelled": "交易已取消，无法加入。",
        "join_notify": "🤝 {user} 加入了交易 #{number}。",
        "join_taken": "已有其他参与者加入此交易。",
        "creator_joined_hint": "第二位参与者已加入交易，请查看详情并继续。",
        "payment_unpaid": "未支付",
        "payment_wait": "等待确认",
        "payment_done": "已确认",
        "status_pay_wait": "等待支付确认",
        "status_paid": "已支付",
        "deal_pay_hint": "请核对卖家的收款信息，完成转账后点击「支付」。",
        "deal_pay_wait_hint": "买家已标记付款，等待管理员确认。",
        "deal_paid_hint": "付款已确认，请将资产交给经理。",
        "deal_seller_hint": "交易进行中，请等待买家付款。",
        "btn_pay_deal": "支付",
        "btn_confirm_pay": "确认收款",
        "btn_transfer_asset": "移交资产",
        "pay_claimed": "已标记付款，请等待管理员确认。",
        "pay_confirmed": "付款已确认。",
        "pay_already": "付款已经确认。",
        "pay_only_buyer": "只有买家可以支付。",
        "pay_only_admin": "只有管理员可以确认收款。",
        "pay_via_manager": "付款通过经理进行 — 请点击下方按钮。",
        "pay_wait_peer": "对方尚未加入交易。",
        "pay_claimed_notify": "买家已标记交易 #{number} 的付款。",
        "pay_confirmed_notify": "{user} 已确认交易 #{number} 的付款，请将资产交给经理。",
        "deal_done_notify": "✅ 交易 #{number} 已完成\n💰 +{amount} 已存入您的市场余额。",
        "deal_done_notify_buyer": "✅ 交易 #{number} 已完成\n感谢您的交易！",
        "share_text": "加入 OTC 交易 #{number}",
        "deal_intro": (
            f"{em(E_SHIELD, '🛡')} <b>创建交易</b>\n\n"
            "<blockquote>交易保护买卖双方：TON 由担保方保管，直至确认礼物已转交。</blockquote>\n\n"
            "<b>第 1 步，共 3 步。</b> 请发送对方的 @username 或 ID："
        ),
        "deal_peer_bad": "这不像是用户名。请发送 @username 或数字 ID。",
        "deal_amount": "<b>第 2 步，共 3 步。</b> 请输入交易金额（TON），例如 25：",
        "deal_amount_bad": "金额必须大于零。例如：25 或 25.5",
        "deal_item": "<b>第 3 步，共 3 步。</b> 请描述交易物品——礼物名称和编号：",
        "deal_item_bad": "描述过长，请控制在 300 个字符以内。",
        "deal_summary": (
            f"{em(E_SHIELD, '🛡')} <b>请确认交易</b>\n\n"
            "角色：<b>{role}</b>\n"
            "商品类型：<b>{item_type}</b>\n"
            "对方：<b>{peer}</b>\n"
            "金额：<b>{amount}</b> {currency}\n"
            "物品：<b>{item}</b>\n\n"
            "确认后交易将转交担保方，对方会收到通知。"
        ),
        "deal_done": (
            f"{em(E_SHIELD, '🛡')} <b>交易已创建</b>\n\n"
            "编号：<code>{deal_id}</code>\n"
            "角色：<b>{role}</b>\n"
            "商品类型：<b>{item_type}</b>\n"
            "对方：<b>{peer}</b>\n"
            "金额：<b>{amount}</b> {currency}\n"
            "物品：<b>{item}</b>\n\n"
            "担保方将在 15 分钟内联系您。支持：{support}"
        ),
        "deal_cancelled": "已取消创建交易。",
        "session_lost": "对话已刷新。请重新创建交易——已保存的收款信息不会丢失。",
        "deal_admin": (
            "<b>新交易</b>\n"
            "编号：<code>{deal_id}</code>\n"
            "发起人：{user}\n"
            "角色：<b>{role}</b>\n"
            "商品类型：<b>{item_type}</b>\n"
            "对方：<b>{peer}</b>\n"
            "金额：<b>{amount}</b> {currency}\n"
            "物品：<b>{item}</b>"
        ),
        "support": (
            f"{em(E_SUPPORT, '🛟')} <b>Atlanta Market 支持</b>\n\n"
            "担保与交易帮助：{support}\n"
            "全天候在线，通常 15 分钟内回复。"
        ),
        "no_webapp": "市场尚未接入。请关注频道，以免错过上线。",
    },
    "ko": {
        "welcome": (
            "<b>환영합니다 👋</b>\n\n"
            f"<blockquote>{em(E_BALANCE, '💼')} <b>Atlanta Market</b> — 안전한 장외 거래를 보장하는 "
            "전문 서비스입니다. 빠르고 편리한 출금.</blockquote>\n\n"
            "<blockquote>서비스 수수료: 0%\n"
            "운영 시간: 24/7\n"
            "기술 지원: {support}\n"
            "채널: {channel}</blockquote>\n\n"
            f"{em(E_SHIELD, '🛡')} <b>아래에서 원하는 섹션을 선택하세요:</b>"
        ),
        "btn_market": "마켓 열기",
        "btn_deal": "거래 만들기",
        "btn_balance": "내 잔액",
        "btn_channel": "채널",
        "btn_lang": "언어 변경",
        "btn_support": "지원",
        "btn_back": "‹ 뒤로",
        "btn_cancel": "취소",
        "btn_confirm": "확인",
        "btn_open_channel": "채널 열기",
        "btn_write_support": "지원팀에 문의",
        "lang_title": f"{em(E_LANG, '🌐')} <b>인터페이스 언어 선택</b>",
        "balance_title": "<b>내 잔액</b>",
        "balance_user": "사용자: {user}",
        "balance_available": (
            "<b>사용 가능 자금</b>\n"
            "{balances}"
        ),
        "balance_in_deals": (
            "<b>거래 중</b>\n"
            "{deals}"
        ),
        "balance_withdraw": (
            "<b>출금 정보</b>\n"
            "TON 지갑: {wallet}\n"
            "은행 카드: {card}"
        ),
        "balance_info": (
            "<b>정보</b>\n"
            "서비스 수수료: 0%\n"
            "성공한 거래: {successful}"
        ),
        "balance_volume": (
            "<b>거래 총액</b>\n"
            "{volume}"
        ),
        "wallet_none": "미등록",
        "card_none": "미등록",
        "reqs_none": f"{em(E_CANCEL, '✖')} 미등록",
        "btn_withdraw": "자금 출금",
        "btn_history": "거래 내역",
        "btn_menu": "메뉴로 돌아가기",
        "withdraw_title": "↗️ <b>자금 출금</b>",
        "withdraw_pick": "출금할 잔액을 선택하세요.",
        "withdraw_hint": "출금 관리 방법을 선택하세요. 금액은 현재 잔액에서 가져옵니다.",
        "btn_market_balance": "마켓 잔액",
        "btn_deals_support": "거래 잔액 · 지원",
        "btn_market_history": "마켓 내역",
        "history_title": "<b>거래 내역</b>\n\n{body}",
        "history_empty": "아직 거래 내역이 없습니다.",
        "deal_role_title": f"{em(E_MARKET_HISTORY, '🤝')} <b>거래에서의 역할을 선택하세요</b>",
        "btn_seller": "판매자입니다",
        "btn_buyer": "구매자입니다",
        "deal_type_title": f"{em(E_ITEM_TYPE, '📦')} <b>거래 상품 유형을 선택하세요</b>",
        "type_nft_gift": "NFT 선물 / 선물",
        "type_channel_chat": "채널 / 채팅",
        "type_stars": "스타",
        "type_nft_username": "NFT 사용자명 / 태그",
        "type_other": "기타",
        "role_seller": "판매자",
        "role_buyer": "구매자",
        "pay_title": (
            f"{em(E_SELLER, '🤝')} <b>거래 만들기</b>\n"
            "{item_icon} <b>{item_type}</b>\n\n"
            "결제 수령 방법을 선택하세요:"
        ),
        "btn_pay_ton": "TON 지갑으로",
        "btn_pay_card": "카드 이체 / SBP",
        "btn_pay_other": "기타 국가",
        "btn_pay_stars": "스타",
        "btn_my_reqs": "내 결제 정보",
        "warn_ton": f"{em(E_TON, '💎')} 먼저 «결제 정보»에서 TON 지갑을 등록하세요.",
        "warn_card": f"{em(E_CARD_WARN, '💳')} 먼저 «결제 정보»에서 카드 또는 전화번호를 등록하세요.",
        "warn_other": f"{em(E_ITEM_TYPE, '📦')} 먼저 «결제 정보»에서 수령 정보를 등록하세요.",
        "btn_add_reqs": "결제 정보 추가",
        "stars_amount": (
            f"{em(E_SELLER, '🤝')} <b>거래 만들기</b>\n\n"
            "금액(STARS)을 입력하세요. 형식: <code>1000.50</code>"
        ),
        "stars_amount_bad": "0보다 큰 금액을 입력하세요. 예: 1000.50",
        "reqs_title": (
            f"{em(E_REQS, '💳')} <b>결제 정보 관리</b>\n"
            f"{em(E_TON, '💎')} TON 지갑: {{wallet}}\n"
            f"{em(E_CARD, '💳')} 은행 카드: {{card}}\n\n"
            "아래 버튼으로 결제 정보를 추가하거나 변경하세요. <b>CVV를 보내지 마세요.</b>"
        ),
        "btn_req_ton": "TON 지갑 추가/변경",
        "btn_req_card": "카드/전화번호 추가",
        "reqs_wallet_prompt": "TON 지갑을 보내세요:",
        "reqs_wallet_bad": f"{em(E_CANCEL, '❌')} TON 지갑이 올바르지 않습니다",
        "reqs_card_prompt": "카드 번호 또는 전화번호를 보내주세요:",
        "reqs_card_bad": "번호가 너무 깁니다. 100자 이내로 입력하세요.",
        "btn_to_reqs": "‹ 결제 정보로",
        "reqs_saved": (
            f"{em(E_SAVED, '✅')} <b>결제 정보가 성공적으로 연결되었습니다!</b>\n"
            "결제 정보: <code>{value}</code>\n\n"
            "결제 수령 방법을 선택하세요:"
        ),
        "deal_amount_prompt": (
            f"{em(E_SHIELD, '🛡')} <b>거래 만들기</b>\n\n"
            "금액({currency})을 입력하세요. 형식: <code>1000.50</code>"
        ),
        "country_title": (
            "<b>결제 수령 국가를 선택하세요:</b>\n\n"
            "여러 국가의 카드와 전화번호를 지원합니다."
        ),
        "country_card_prompt": (
            f"{em(E_CARD_ADD, '💳')} <b>카드 또는 전화번호를 추가하세요 ({{country}})</b>:\n\n"
            "카드 번호(16자리)를 보내주세요"
        ),
        "country_card_bad": "카드 번호 16자리가 필요합니다. 다시 시도하세요:",
        "country_saved": (
            f"{em(E_SAVED, '✅')} <b>결제 정보가 성공적으로 저장되었습니다!</b>\n\n"
            f"{em(E_CARD_ADD, '💳')} 현재 결제 정보:\n{{flag}} <code>{{card}}</code>\n\n"
            "출금 정보:\n• 시스템 수수료: 1%\n\n"
            f"{em(E_STATS, '📊')} 현재 성공한 거래 수: {{done}}\n\n"
            "금액({currency})을 입력하세요. 형식: <code>1000.50</code>"
        ),
        "item_nft_gift": (
            "선물 링크를 다음 형식으로 보내주세요:\n\n"
            "<code>https://...</code> 또는 <code>t.me/...</code>\n\n"
            "예:\n<code>t.me/nft/PlushPepe-1</code>\n\n"
            "선물이 여러 개라면 각 링크를 새 줄에 입력하세요."
        ),
        "item_nft_gift_bad": "https://... 또는 t.me/... 형식의 링크가 하나 이상 필요합니다.",
        "item_channel_chat": (
            "채널/채팅 링크를 다음 형식으로 보내주세요:\n\n"
            "<code>https://t.me/channel_username</code>\n<code>@channel_username</code>\n\n"
            "채널/채팅이 여러 개라면 줄바꿈으로 구분하세요."
        ),
        "item_channel_chat_bad": "https://t.me/... 또는 @username 이 필요합니다 — 한 줄에 하나씩.",
        "item_stars": "스타 개수를 입력하세요\n\n예: <code>15</code>",
        "item_stars_bad": "정수로 스타 개수를 입력하세요. 예: 15",
        "item_nft_username": (
            "NFT 태그/사용자명을 다음 형식으로 보내주세요:\n\n"
            "<code>@paul</code> 또는 <code>@durov</code>\n\n"
            "예:\n<code>@wallet</code>\n\n"
            "사용자명이 여러 개라면 각각 새 줄에 입력하세요."
        ),
        "item_nft_username_bad": "@username 을 입력하세요. 예: @wallet",
        "item_other": (
            "거래 물품을 설명하세요: 무엇을 전달하는지(상품, 서비스, 계정 등), "
            "조건, 기한 및 중요한 세부 정보.\n\n"
            "{viewer}가 거래 카드에서 이 텍스트를 보게 됩니다.\n\n"
            "아래에 한 메시지로 작성하세요."
        ),
        "item_other_bad": "설명이 비어 있거나 너무 깁니다 (최대 1000자).",
        "viewer_buyer": "구매자",
        "viewer_seller": "판매자",
        "deal_created": (
            f"{em(E_DEAL_OK, '✅')} <b>거래가 성공적으로 생성되었습니다!</b>\n\n"
            f"{em(E_DEAL_ID, '🤝')} 거래: <b>#{{number}}</b>\n"
            f"{em(E_SUM, '💰')} 금액: <b>{{amount}} {{currency}}</b>\n"
            f"{em(E_CURRENCY, '💱')} 통화: <b>{{currency}}</b>\n"
            f"{em(E_PRODUCT, '📦')} 상품: <b>{{item_type}}</b>\n"
            f"{em(E_DESC, '📝')} 설명: {{item}}\n\n"
            f"{em(E_LINK, '🔗')} <b>구매자 링크:</b>\n<code>{{link}}</code>\n\n"
            "링크를 복사해 구매자에게 보내세요."
        ),
        "btn_share": "링크 공유",
        "btn_open_app": "앱에서 열기",
        "btn_abort": "취소",
        "btn_refresh": "새로고침",
        "deal_card": (
            f"{em(E_DEAL_ID, '🤝')} <b>OTC 거래 #{{number}}</b>\n\n"
            "<b>거래 품목</b>: {item_type} · {item}\n"
            f"{em(E_DEAL_SUM, '💰')} 금액: <b>{{amount}} {{currency}}</b>\n\n"
            f"{em(E_CARD_SELLER, '👤')} <b>판매자</b>: {{seller}}\n"
            f"{em(E_CARD_BUYER, '👤')} <b>구매자</b>: {{buyer}}\n"
            f"{em(E_CARD_ROLE, '👤')} <b>내 역할</b>: {{your_role}}\n"
            f"{em(E_CARD_PAY, '💳')} <b>결제</b>: {{payment}}\n\n"
            "<b>상태</b>: {status}\n\n"
            f"{em(E_INFO, 'ℹ️')} <b>지금 할 일</b>:\n{{hint}}"
        ),
        "status_cancelled": "취소됨; 외부 결제 금액은 봇이 환불하지 않습니다",
        "status_active": "진행 중",
        "deal_cancelled_hint": (
            "거래가 봇에서 취소되었습니다. 외부 결제가 있었다면 "
            "봇이 자동으로 환불하지 않습니다."
        ),
        "deal_active_hint": "거래가 진행 중입니다. 구매자에게 링크를 보내고 결제를 기다리세요.",
        "party_pending": "대기 중",
        "deal_gone": "거래를 찾을 수 없습니다.",
        "btn_join": "거래에 참여하기",
        "join_status": "확인 대기 중",
        "join_hint": "거래 세부 정보를 확인하고 참여하세요 — 상대방이 거래에서 회원님을 볼 수 있습니다.",
        "joined_hint": "거래에 참여했습니다. 상대방에게 연락하여 물품 전달을 완료하세요.",
        "join_not_found": "거래 링크가 유효하지 않거나 거래가 삭제되었습니다.",
        "join_cancelled": "거래가 취소되어 참여할 수 없습니다.",
        "join_notify": "🤝 {user} 님이 거래 #{number}에 참여했습니다.",
        "join_taken": "이미 다른 참가자가 이 거래에 참여했습니다.",
        "creator_joined_hint": "두 번째 참가자가 거래에 참여했습니다. 세부 정보를 확인하고 계속하세요.",
        "payment_unpaid": "미결제",
        "payment_wait": "확인 대기 중",
        "payment_done": "확인됨",
        "status_pay_wait": "결제 확인 대기 중",
        "status_paid": "결제 완료",
        "deal_pay_hint": "판매자의 결제 정보를 확인하고 송금한 뒤 «결제»를 누르세요.",
        "deal_pay_wait_hint": "구매자가 결제를 표시했습니다. 관리자 확인을 기다리는 중입니다.",
        "deal_paid_hint": "결제가 확인되었습니다. 자산을 매니저에게 전달하세요.",
        "deal_seller_hint": "거래가 진행 중입니다. 구매자의 결제를 기다리세요.",
        "btn_pay_deal": "결제",
        "btn_confirm_pay": "결제 확인",
        "btn_transfer_asset": "자산 전달",
        "pay_claimed": "결제를 표시했습니다. 관리자 확인을 기다리세요.",
        "pay_confirmed": "결제가 확인되었습니다.",
        "pay_already": "결제가 이미 확인되었습니다.",
        "pay_only_buyer": "구매자만 결제할 수 있습니다.",
        "pay_only_admin": "관리자만 결제를 확인할 수 있습니다.",
        "pay_via_manager": "결제는 매니저를 통해 진행됩니다 — 아래 버튼을 누르세요.",
        "pay_wait_peer": "상대방이 아직 거래에 참여하지 않았습니다.",
        "pay_claimed_notify": "구매자가 거래 #{number}의 결제를 표시했습니다.",
        "pay_confirmed_notify": "{user} 님이 거래 #{number}의 결제를 확인했습니다. 자산을 매니저에게 전달하세요.",
        "deal_done_notify": "✅ 거래 #{number} 완료\n💰 +{amount} 마켓 잔액에 입금되었습니다.",
        "deal_done_notify_buyer": "✅ 거래 #{number} 완료\n거래해 주셔서 감사합니다!",
        "share_text": "OTC 거래 #{number}에 참여하세요",
        "deal_intro": (
            f"{em(E_SHIELD, '🛡')} <b>거래 만들기</b>\n\n"
            "<blockquote>거래는 양측을 보호합니다. TON은 선물 전달이 확인될 때까지 "
            "에스크로가 보관합니다.</blockquote>\n\n"
            "<b>3단계 중 1단계.</b> 상대방의 @username 또는 ID를 보내주세요:"
        ),
        "deal_peer_bad": "사용자 이름 형식이 아닙니다. @username 또는 숫자 ID를 보내주세요.",
        "deal_amount": "<b>3단계 중 2단계.</b> 거래 금액을 TON으로 입력하세요 (예: 25):",
        "deal_amount_bad": "금액은 0보다 커야 합니다. 예: 25 또는 25.5",
        "deal_item": "<b>3단계 중 3단계.</b> 거래 물품을 설명하세요 — 선물 이름과 번호:",
        "deal_item_bad": "설명이 너무 깁니다. 300자 이내로 작성하세요.",
        "deal_summary": (
            f"{em(E_SHIELD, '🛡')} <b>거래를 확인하세요</b>\n\n"
            "역할: <b>{role}</b>\n"
            "상품 유형: <b>{item_type}</b>\n"
            "상대방: <b>{peer}</b>\n"
            "금액: <b>{amount}</b> {currency}\n"
            "물품: <b>{item}</b>\n\n"
            "확인하면 거래가 에스크로로 전달되고 상대방에게 알림이 전송됩니다."
        ),
        "deal_done": (
            f"{em(E_SHIELD, '🛡')} <b>거래가 생성되었습니다</b>\n\n"
            "번호: <code>{deal_id}</code>\n"
            "역할: <b>{role}</b>\n"
            "상품 유형: <b>{item_type}</b>\n"
            "상대방: <b>{peer}</b>\n"
            "금액: <b>{amount}</b> {currency}\n"
            "물품: <b>{item}</b>\n\n"
            "에스크로가 15분 이내에 연락드립니다. 지원: {support}"
        ),
        "deal_cancelled": "거래 생성이 취소되었습니다.",
        "session_lost": "대화가 새로고침되었습니다. 거래를 다시 시작하세요 — 저장된 결제 정보는 유지됩니다.",
        "deal_admin": (
            "<b>새 거래</b>\n"
            "번호: <code>{deal_id}</code>\n"
            "시작한 사람: {user}\n"
            "역할: <b>{role}</b>\n"
            "상품 유형: <b>{item_type}</b>\n"
            "상대방: <b>{peer}</b>\n"
            "금액: <b>{amount}</b> {currency}\n"
            "물품: <b>{item}</b>"
        ),
        "support": (
            f"{em(E_SUPPORT, '🛟')} <b>Atlanta Market 지원</b>\n\n"
            "에스크로 및 거래 도움: {support}\n"
            "연중무휴로 운영하며 보통 15분 이내에 답변합니다."
        ),
        "no_webapp": "마켓이 아직 연결되지 않았습니다. 채널을 확인해 출시를 놓치지 마세요.",
    },
}

LANGS = ("ru", "en", "zh", "ko")
LANG_BUTTONS = {
    "ru": "🇷🇺 Русский",
    "en": "🇬🇧 English",
    "zh": "🇨🇳 中文",
    "ko": "🇰🇷 한국어",
}

# code, flag, currency, names (ru, en, zh, ko)
COUNTRIES = [
    ("RU", "🇷🇺", "RUB", "Россия", "Russia", "俄罗斯", "러시아"),
    ("KZ", "🇰🇿", "KZT", "Казахстан", "Kazakhstan", "哈萨克斯坦", "카자흐스탄"),
    ("UA", "🇺🇦", "UAH", "Украина", "Ukraine", "乌克兰", "우크라이나"),
    ("BY", "🇧🇾", "BYN", "Беларусь", "Belarus", "白俄罗斯", "벨라루스"),
    ("GE", "🇬🇪", "GEL", "Грузия", "Georgia", "格鲁吉亚", "조지아"),
    ("MD", "🇲🇩", "MDL", "Молдова", "Moldova", "摩尔多瓦", "몰도바"),
    ("TJ", "🇹🇯", "TJS", "Таджикистан", "Tajikistan", "塔吉克斯坦", "타지키스탄"),
    ("TM", "🇹🇲", "TMT", "Туркменистан", "Turkmenistan", "土库曼斯坦", "투르크메니스탄"),
    ("UZ", "🇺🇿", "UZS", "Узбекистан", "Uzbekistan", "乌兹别克斯坦", "우즈베키스탄"),
    ("KG", "🇰🇬", "KGS", "Киргизия", "Kyrgyzstan", "吉尔吉斯斯坦", "키르기스스탄"),
    ("AM", "🇦🇲", "AMD", "Армения", "Armenia", "亚美尼亚", "아르메니아"),
    ("AZ", "🇦🇿", "AZN", "Азербайджан", "Azerbaijan", "阿塞拜疆", "아제르바이잔"),
    ("DE", "🇩🇪", "EUR", "Германия", "Germany", "德国", "독일"),
    ("FR", "🇫🇷", "EUR", "Франция", "France", "法国", "프랑스"),
    ("IT", "🇮🇹", "EUR", "Италия", "Italy", "意大利", "이탈리아"),
    ("ES", "🇪🇸", "EUR", "Испания", "Spain", "西班牙", "스페인"),
    ("NL", "🇳🇱", "EUR", "Нидерланды", "Netherlands", "荷兰", "네덜란드"),
    ("BE", "🇧🇪", "EUR", "Бельгия", "Belgium", "比利时", "벨기에"),
    ("AT", "🇦🇹", "EUR", "Австрия", "Austria", "奥地利", "오스트리아"),
    ("PT", "🇵🇹", "EUR", "Португалия", "Portugal", "葡萄牙", "포르투갈"),
    ("FI", "🇫🇮", "EUR", "Финляндия", "Finland", "芬兰", "핀란드"),
    ("IE", "🇮🇪", "EUR", "Ирландия", "Ireland", "爱尔兰", "아일랜드"),
    ("GR", "🇬🇷", "EUR", "Греция", "Greece", "希腊", "그리스"),
    ("SK", "🇸🇰", "EUR", "Словакия", "Slovakia", "斯洛伐克", "슬로바키아"),
    ("SI", "🇸🇮", "EUR", "Словения", "Slovenia", "斯洛文尼亚", "슬로베니아"),
    ("EE", "🇪🇪", "EUR", "Эстония", "Estonia", "爱沙尼亚", "에스토니아"),
    ("LV", "🇱🇻", "EUR", "Латвия", "Latvia", "拉脱维亚", "라트비아"),
    ("LT", "🇱🇹", "EUR", "Литва", "Lithuania", "立陶宛", "리투아니아"),
    ("CY", "🇨🇾", "EUR", "Кипр", "Cyprus", "塞浦路斯", "키프로스"),
    ("MT", "🇲🇹", "EUR", "Мальта", "Malta", "马耳他", "몰타"),
    ("LU", "🇱🇺", "EUR", "Люксембург", "Luxembourg", "卢森堡", "룩셈부르크"),
    ("US", "🇺🇸", "USD", "США", "USA", "美国", "미국"),
    ("GB", "🇬🇧", "GBP", "Великобритания", "United Kingdom", "英国", "영국"),
    ("PL", "🇵🇱", "PLN", "Польша", "Poland", "波兰", "폴란드"),
    ("CZ", "🇨🇿", "CZK", "Чехия", "Czechia", "捷克", "체코"),
    ("HU", "🇭🇺", "HUF", "Венгрия", "Hungary", "匈牙利", "헝가리"),
    ("RO", "🇷🇴", "RON", "Румыния", "Romania", "罗马尼亚", "루마니아"),
    ("BG", "🇧🇬", "BGN", "Болгария", "Bulgaria", "保加利亚", "불가리아"),
    ("HR", "🇭🇷", "EUR", "Хорватия", "Croatia", "克罗地亚", "크로아티아"),
    ("RS", "🇷🇸", "RSD", "Сербия", "Serbia", "塞尔维亚", "세르비아"),
    ("SE", "🇸🇪", "SEK", "Швеция", "Sweden", "瑞典", "스웨덴"),
    ("NO", "🇳🇴", "NOK", "Норвегия", "Norway", "挪威", "노르웨이"),
    ("DK", "🇩🇰", "DKK", "Дания", "Denmark", "丹麦", "덴마크"),
    ("CH", "🇨🇭", "CHF", "Швейцария", "Switzerland", "瑞士", "스위스"),
    ("IL", "🇮🇱", "ILS", "Израиль", "Israel", "以色列", "이스라엘"),
    ("AE", "🇦🇪", "AED", "ОАЭ", "UAE", "阿联酋", "아랍에미리트"),
    ("TR", "🇹🇷", "TRY", "Турция", "Turkey", "土耳其", "터키"),
    ("CN", "🇨🇳", "CNY", "Китай", "China", "中国", "중국"),
    ("JP", "🇯🇵", "JPY", "Япония", "Japan", "日本", "일본"),
    ("KR", "🇰🇷", "KRW", "Южная Корея", "South Korea", "韩国", "대한민국"),
    ("IN", "🇮🇳", "INR", "Индия", "India", "印度", "인도"),
    ("TH", "🇹🇭", "THB", "Таиланд", "Thailand", "泰国", "태국"),
    ("VN", "🇻🇳", "VND", "Вьетнам", "Vietnam", "越南", "베트남"),
    ("BR", "🇧🇷", "BRL", "Бразилия", "Brazil", "巴西", "브라질"),
    ("CA", "🇨🇦", "CAD", "Канада", "Canada", "加拿大", "캐나다"),
    ("MX", "🇲🇽", "MXN", "Мексика", "Mexico", "墨西哥", "멕시코"),
    ("AU", "🇦🇺", "AUD", "Австралия", "Australia", "澳大利亚", "호주"),
]
COUNTRY_MAP = {row[0]: row for row in COUNTRIES}
LANG_INDEX = {"ru": 3, "en": 4, "zh": 5, "ko": 6}


def country_name(code: str, lang: str) -> str:
    row = COUNTRY_MAP.get(code)
    if not row:
        return code
    return row[LANG_INDEX.get(lang, 3)]


def country_flag(code: str) -> str:
    row = COUNTRY_MAP.get(code)
    return row[1] if row else "🌍"


def country_currency(code: str) -> str:
    row = COUNTRY_MAP.get(code)
    return row[2] if row else "USD"


def mask_card(value: str) -> str:
    digits = re.sub(r"\D", "", value)
    if len(digits) < 4:
        return "•••• " + digits if digits else "••••"
    if len(digits) <= 8:
        return "•••• " + digits[-4:]
    return "•••• •••• •••• " + digits[-4:]


def new_deal_number() -> str:
    return str(random.randint(10000, 99999))


def new_link_token() -> str:
    return secrets.token_urlsafe(18)


def share_url(link: str, number: str) -> str:
    text = t("ru", "share_text").format(number=number)
    return "https://t.me/share/url?url=" + quote(link, safe="") + "&text=" + quote(text, safe="")


def t(lang: str, key: str) -> str:
    return TEXTS.get(lang, TEXTS["ru"]).get(key, TEXTS["ru"].get(key, key))


def welcome_text(lang: str) -> str:
    return t(lang, "welcome").format(channel=CHANNEL_URL, support=SUPPORT_HANDLE)


# ---------------------------------------------------------------------------
# storage
# ---------------------------------------------------------------------------

def db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with db() as conn:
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
        if "role" not in columns:
            conn.execute("ALTER TABLE deals ADD COLUMN role TEXT")
        if "item_type" not in columns:
            conn.execute("ALTER TABLE deals ADD COLUMN item_type TEXT")
        if "pay_method" not in columns:
            conn.execute("ALTER TABLE deals ADD COLUMN pay_method TEXT")
        if "number" not in columns:
            conn.execute("ALTER TABLE deals ADD COLUMN number TEXT")
        if "currency" not in columns:
            conn.execute("ALTER TABLE deals ADD COLUMN currency TEXT")
        if "link_token" not in columns:
            conn.execute("ALTER TABLE deals ADD COLUMN link_token TEXT")
        if "country" not in columns:
            conn.execute("ALTER TABLE deals ADD COLUMN country TEXT")
        if "paid" not in columns:
            conn.execute(
                "ALTER TABLE deals ADD COLUMN paid INTEGER NOT NULL DEFAULT 0"
            )
        if "peer_id" not in columns:
            conn.execute("ALTER TABLE deals ADD COLUMN peer_id INTEGER")
        user_columns = {row["name"] for row in conn.execute("PRAGMA table_info(users)")}
        if "ton_wallet" not in user_columns:
            conn.execute("ALTER TABLE users ADD COLUMN ton_wallet TEXT")
        if "card" not in user_columns:
            conn.execute("ALTER TABLE users ADD COLUMN card TEXT")
        if "card_country" not in user_columns:
            conn.execute("ALTER TABLE users ADD COLUMN card_country TEXT")
        if "volume_bonus" not in user_columns:
            conn.execute(
                "ALTER TABLE users ADD COLUMN volume_bonus REAL NOT NULL DEFAULT 0"
            )
        conn.execute("CREATE TABLE IF NOT EXISTS admins (tg_id INTEGER PRIMARY KEY)")
        conn.execute(
            "CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT)"
        )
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


def utc_stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def log_action(
    tg_id: int | None,
    action: str,
    detail: str = "",
    username: str = "",
) -> None:
    """Write one user action to the logs table and to the console."""
    safe_detail = (detail or "").strip()[:500]
    safe_username = (username or "").strip()[:64]
    try:
        with db() as conn:
            cur = conn.execute(
                "INSERT INTO logs (tg_id, username, action, detail, created_at) "
                "VALUES (?, ?, ?, ?, ?)",
                (tg_id, safe_username, action, safe_detail, utc_stamp()),
            )
            if cur.lastrowid and cur.lastrowid % 1000 == 0:
                conn.execute(
                    "DELETE FROM logs WHERE log_id <= ?", (cur.lastrowid - 100000,)
                )
    except Exception:
        logging.exception("Could not write the action log")
    logging.info(
        "ACTION %s @%s %s %s",
        tg_id if tg_id is not None else "-",
        safe_username or "-",
        action,
        safe_detail,
    )


def is_blocked(tg_id: int | None) -> bool:
    if not tg_id:
        return False
    try:
        with db() as conn:
            row = conn.execute(
                "SELECT 1 FROM blocked WHERE tg_id = ?", (tg_id,)
            ).fetchone()
        return row is not None
    except Exception:
        logging.exception("Could not read the block list")
        return False


def resolve_tg_id(raw: str) -> int | None:
    """Accept a numeric Telegram ID or an @username known to the bot."""
    value = (raw or "").strip().lstrip("#")
    if value.isdigit():
        return int(value)
    if value.startswith("@"):
        with db() as conn:
            row = conn.execute(
                "SELECT tg_id FROM users WHERE username = ? COLLATE NOCASE",
                (value[1:],),
            ).fetchone()
        return int(row["tg_id"]) if row is not None else None
    return None


def block_user(tg_id: int, username: str = "", reason: str = "") -> None:
    with db() as conn:
        conn.execute(
            "INSERT INTO blocked (tg_id, username, reason, created_at) "
            "VALUES (?, ?, ?, ?) "
            "ON CONFLICT(tg_id) DO UPDATE SET username = excluded.username, "
            "reason = excluded.reason",
            (tg_id, username[:64], reason[:200], utc_stamp()),
        )


def unblock_user(tg_id: int) -> bool:
    with db() as conn:
        cur = conn.execute("DELETE FROM blocked WHERE tg_id = ?", (tg_id,))
    return cur.rowcount > 0


def detect_lang(message: Message) -> str:
    code = ((message.from_user.language_code if message.from_user else "") or "").lower()
    if code.startswith(("ru", "uk", "be", "kk")):
        return "ru"
    if code.startswith("zh"):
        return "zh"
    if code.startswith("ko"):
        return "ko"
    return "en"


def get_user(message: Message) -> sqlite3.Row:
    user = message.from_user
    tg_id = user.id if user else 0
    username = (user.username or "") if user else ""
    full_name = (user.full_name or "") if user else ""
    with db() as conn:
        row = conn.execute("SELECT * FROM users WHERE tg_id = ?", (tg_id,)).fetchone()
        if row is None:
            conn.execute(
                "INSERT INTO users (tg_id, username, full_name, lang) VALUES (?, ?, ?, ?)",
                (tg_id, username, full_name, detect_lang(message)),
            )
            row = conn.execute("SELECT * FROM users WHERE tg_id = ?", (tg_id,)).fetchone()
        elif row["username"] != username or row["full_name"] != full_name:
            conn.execute(
                "UPDATE users SET username = ?, full_name = ? WHERE tg_id = ?",
                (username, full_name, tg_id),
            )
    return row


def get_lang(message: Message) -> str:
    return get_user(message)["lang"] or "ru"


def lang_for(tg_id: int) -> str:
    with db() as conn:
        row = conn.execute("SELECT lang FROM users WHERE tg_id = ?", (tg_id,)).fetchone()
    return (row["lang"] if row else None) or "ru"


def user_row(tg_id: int) -> sqlite3.Row | None:
    with db() as conn:
        return conn.execute("SELECT * FROM users WHERE tg_id = ?", (tg_id,)).fetchone()


def deal_row(tg_id: int, number: str) -> sqlite3.Row | None:
    with db() as conn:
        return conn.execute(
            "SELECT * FROM deals WHERE tg_id = ? AND number = ?",
            (tg_id, number),
        ).fetchone()


def deal_by_number(number: str) -> sqlite3.Row | None:
    with db() as conn:
        return conn.execute(
            "SELECT * FROM deals WHERE number = ? ORDER BY rowid DESC LIMIT 1",
            (number,),
        ).fetchone()


def deal_by_token(token: str) -> sqlite3.Row | None:
    if not token:
        return None
    with db() as conn:
        return conn.execute(
            "SELECT * FROM deals WHERE link_token = ? ORDER BY rowid DESC LIMIT 1",
            (token,),
        ).fetchone()


def deal_paid(deal: sqlite3.Row) -> int:
    """Payment state: 0 = unpaid, 1 = buyer marked paid, 2 = admin confirmed."""
    keys = deal.keys()
    if "paid" not in keys:
        return 0
    try:
        return int(deal["paid"] or 0)
    except (TypeError, ValueError):
        return 0


def deal_is_buyer(deal: sqlite3.Row, viewer_id: int) -> bool:
    """Whether the viewer is the buyer side of the deal."""
    creator = int(deal["tg_id"])
    role = str(deal["role"] or "seller")
    if viewer_id == creator:
        return role == "buyer"
    return role == "seller"


def deal_peer_id(deal: sqlite3.Row) -> int | None:
    """Telegram ID of the joined peer (stored directly for new deals)."""
    keys = deal.keys()
    if "peer_id" in keys and deal["peer_id"]:
        try:
            return int(deal["peer_id"])
        except (TypeError, ValueError):
            pass
    peer = (deal["peer"] or "").strip()
    if not peer:
        return None
    if peer.startswith("ID ") and peer[3:].isdigit():
        return int(peer[3:])
    username = peer[1:] if peer.startswith("@") else ""
    with db() as conn:
        if username:
            row = conn.execute(
                "SELECT tg_id FROM users WHERE username = ?", (username,)
            ).fetchone()
            if row is not None:
                return int(row["tg_id"])
        row = conn.execute(
            "SELECT tg_id FROM users WHERE full_name = ?", (unescape(peer),)
        ).fetchone()
    return int(row["tg_id"]) if row is not None else None


def deal_for_viewer(viewer_id: int, number: str) -> sqlite3.Row | None:
    deal = deal_by_number(number)
    if deal is None:
        return None
    if int(deal["tg_id"]) == viewer_id:
        return deal
    if deal_peer_id(deal) == viewer_id:
        return deal
    if (deal["peer"] or "").strip() == deal_party(viewer_id):
        return deal
    return None


def deal_party(tg_id: int) -> str:
    """Format a deal participant as @username, full name or numeric ID."""
    user = user_row(tg_id)
    if user is None:
        return f"ID {tg_id}"
    username = (user["username"] or "").strip()
    if username:
        return f"@{escape(username)}"
    full_name = (user["full_name"] or "").strip()
    return escape(full_name) if full_name else f"ID {tg_id}"


def deal_card_text(
    lang: str,
    deal: sqlite3.Row,
    viewer_id: int | None = None,
    status_text: str | None = None,
    hint_text: str | None = None,
) -> str:
    creator = int(deal["tg_id"])
    viewer = int(viewer_id) if viewer_id else creator
    creator_role = str(deal["role"] or "seller")
    creator_name = deal_party(creator)
    pending = t(lang, "party_pending")
    peer = (deal["peer"] or "").strip()
    other = escape(peer) if peer else pending
    if viewer == creator:
        your_role = creator_role
        if creator_role == "seller":
            seller, buyer = creator_name, other
        else:
            seller, buyer = other, creator_name
    else:
        your_role = "buyer" if creator_role == "seller" else "seller"
        if creator_role == "seller":
            seller, buyer = creator_name, deal_party(viewer)
        else:
            seller, buyer = deal_party(viewer), creator_name
    cancelled = str(deal["status"] or "new") == "cancelled"
    paid = deal_paid(deal)
    if paid >= 2:
        payment = t(lang, "payment_done")
    elif paid == 1:
        payment = t(lang, "payment_wait")
    else:
        payment = t(lang, "payment_unpaid")
    if not status_text:
        if cancelled:
            status_text = t(lang, "status_cancelled")
        elif paid >= 2:
            status_text = t(lang, "status_paid")
        elif paid == 1:
            status_text = t(lang, "status_pay_wait")
        else:
            status_text = t(lang, "status_active")
    if not hint_text:
        if cancelled:
            hint_text = t(lang, "deal_cancelled_hint")
        elif paid >= 2:
            hint_text = t(lang, "deal_paid_hint")
        elif paid == 1:
            hint_text = t(lang, "deal_pay_wait_hint")
        elif deal_is_buyer(deal, viewer) and peer:
            hint_text = t(lang, "deal_pay_hint")
        elif not deal_is_buyer(deal, viewer):
            hint_text = t(lang, "deal_seller_hint")
        else:
            hint_text = t(lang, "deal_active_hint")
    return t(lang, "deal_card").format(
        number=deal["number"],
        item_type=t(lang, f"type_{deal['item_type']}"),
        item=escape(str(deal["item"])),
        amount=f"{float(deal['amount']):g}",
        currency=deal["currency"],
        seller=seller,
        buyer=buyer,
        your_role=t(lang, f"role_{your_role}"),
        payment=payment,
        status=status_text,
        hint=hint_text,
    )


def set_lang(tg_id: int, lang: str) -> None:
    with db() as conn:
        conn.execute("UPDATE users SET lang = ? WHERE tg_id = ?", (lang, tg_id))


# ---------------------------------------------------------------------------
# keyboards
# ---------------------------------------------------------------------------

def ibtn(
    text: str,
    icon: str | None = None,
    style: str | None = None,
    **kwargs,
) -> InlineKeyboardButton:
    """Inline button with a custom emoji icon and a Bot API 9.4 colour style."""
    return InlineKeyboardButton(
        text=text,
        icon_custom_emoji_id=icon,
        style=style,
        **kwargs,
    )


def market_button(lang: str) -> InlineKeyboardButton:
    label = t(lang, "btn_market")
    if WEBAPP_URL.startswith("https://"):
        return ibtn(label, E_MARKET, "success", web_app=WebAppInfo(url=WEBAPP_URL))
    return ibtn(label, E_MARKET, "success", url=CHANNEL_URL)


def market_link_button(
    lang: str,
    key: str,
    icon: str,
    style: str = "success",
) -> InlineKeyboardButton:
    """Open the market: as a Mini App in Telegram, as a plain link elsewhere."""
    label = t(lang, key)
    if WEBAPP_URL.startswith("https://"):
        return ibtn(label, icon, style, web_app=WebAppInfo(url=WEBAPP_URL))
    return ibtn(label, icon, style, url=MARKET_BALANCE_URL)


def main_kb(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [market_button(lang)],
        [
            ibtn(t(lang, "btn_deal"), E_SHIELD, "success", callback_data="deal:new"),
            ibtn(t(lang, "btn_balance"), E_BALANCE, "success", callback_data="balance:show"),
        ],
        [
            ibtn(t(lang, "btn_channel"), E_CHANNEL, "success", url=CHANNEL_URL),
            ibtn(t(lang, "btn_lang"), E_LANG, "success", callback_data="lang:menu"),
        ],
        [ibtn(t(lang, "btn_support"), E_SUPPORT, "success", url=SUPPORT_URL)],
    ])


def lang_kb(current: str, back: bool = True) -> InlineKeyboardMarkup:
    rows = [[ibtn(LANG_BUTTONS[code], style="primary", callback_data=f"lang:set:{code}")]
            for code in LANGS]
    if back:
        rows.append([ibtn(t(current, "btn_back"), style="primary", callback_data="menu:main")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def back_kb(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [ibtn(t(lang, "btn_back"), style="primary", callback_data="menu:main")],
    ])


def balance_kb(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [ibtn(t(lang, "btn_withdraw"), E_WITHDRAW, "success", callback_data="balance:withdraw")],
        [ibtn(t(lang, "btn_history"), E_HISTORY, "success", callback_data="balance:history")],
        [ibtn(t(lang, "btn_menu"), E_BACK, "danger", callback_data="menu:main")],
    ])


def withdraw_kb(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [market_link_button(lang, "btn_market_balance", E_MARKET_BALANCE)],
        [ibtn(t(lang, "btn_deals_support"), E_SUPPORT, "success", url=DEALS_BALANCE_URL)],
        [ibtn(t(lang, "btn_balance"), E_BACK, "danger", callback_data="balance:show")],
    ])


def history_kb(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [ibtn(t(lang, "btn_market_history"), E_MARKET_HISTORY, "success", url=MARKET_HISTORY_URL)],
        [ibtn(t(lang, "btn_balance"), E_BACK, "danger", callback_data="balance:show")],
        [ibtn(t(lang, "btn_menu"), E_BACK, "danger", callback_data="menu:main")],
    ])


def deal_kb(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [ibtn(t(lang, "btn_cancel"), E_CANCEL, "danger", callback_data="deal:cancel")],
    ])


def deal_confirm_kb(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [ibtn(t(lang, "btn_confirm"), style="success", callback_data="deal:confirm")],
        [ibtn(t(lang, "btn_cancel"), E_CANCEL, "danger", callback_data="deal:cancel")],
    ])


DEAL_TYPE_ICONS = {
    "nft_gift": E_NFT_GIFT,
    "channel_chat": E_CHANNEL,
    "stars": E_STARS,
    "nft_username": E_NFT_USERNAME,
    "other": E_ITEM_TYPE,
}


def deal_role_kb(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [ibtn(t(lang, "btn_seller"), E_SELLER, "success", callback_data="deal:role:seller")],
        [ibtn(t(lang, "btn_buyer"), E_BUYER, "success", callback_data="deal:role:buyer")],
        [ibtn(t(lang, "btn_menu"), E_BACK, "danger", callback_data="menu:main")],
    ])


def deal_type_kb(lang: str) -> InlineKeyboardMarkup:
    rows = [
        [ibtn(t(lang, f"type_{key}"), icon, "success", callback_data=f"deal:type:{key}")]
        for key, icon in DEAL_TYPE_ICONS.items()
    ]
    rows.append([ibtn(t(lang, "btn_cancel"), E_CANCEL, "danger", callback_data="menu:main")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def pay_kb(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [ibtn(t(lang, "btn_pay_ton"), E_TON, "success", callback_data="deal:pay:ton")],
        [ibtn(t(lang, "btn_pay_card"), E_CARD, "success", callback_data="deal:pay:card")],
        [ibtn(t(lang, "btn_pay_other"), E_WORLD, "success", callback_data="deal:pay:other")],
        [ibtn(t(lang, "btn_pay_stars"), E_STARS, "success", callback_data="deal:pay:stars")],
        [ibtn(t(lang, "btn_my_reqs"), E_REQS, "success", callback_data="deal:pay:reqs")],
    ])


def warn_reqs_kb(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [ibtn(t(lang, "btn_add_reqs"), E_REQS, "success", callback_data="deal:pay:reqs")],
        [ibtn(t(lang, "btn_menu"), E_BACK, "danger", callback_data="menu:main")],
    ])


def reqs_kb(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [ibtn(t(lang, "btn_req_ton"), E_TON, "success", callback_data="reqs:add:ton")],
        [ibtn(t(lang, "btn_req_card"), E_CARD, "success", callback_data="reqs:add:card")],
        [ibtn(t(lang, "btn_menu"), E_BACK, "danger", callback_data="menu:main")],
    ])


def reqs_prompt_kb(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [ibtn(t(lang, "btn_to_reqs"), E_BACK, "primary", callback_data="reqs:show")],
    ])


def stars_kb(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [ibtn(t(lang, "btn_menu"), E_BACK, "danger", callback_data="menu:main")],
    ])


def country_kb(lang: str) -> InlineKeyboardMarkup:
    buttons = [
        ibtn(
            f"{row[1]} {row[LANG_INDEX.get(lang, 3)]}",
            style="success",
            callback_data=f"deal:country:{row[0]}",
        )
        for row in COUNTRIES
    ]
    rows = [buttons[i:i + 2] for i in range(0, len(buttons), 2)]
    rows.append([ibtn(t(lang, "btn_menu"), E_BACK, "danger", callback_data="menu:main")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def webapp_url(screen: str = "") -> str:
    if not WEBAPP_URL.startswith("https://"):
        return BOT_URL
    if not screen:
        return WEBAPP_URL
    sep = "&" if "?" in WEBAPP_URL else "?"
    return f"{WEBAPP_URL}{sep}screen={screen}"


def open_app_btn(lang: str, screen: str = "deals") -> InlineKeyboardButton:
    if WEBAPP_URL.startswith("https://"):
        return ibtn(
            t(lang, "btn_open_app"),
            E_OPEN_APP,
            "primary",
            web_app=WebAppInfo(url=webapp_url(screen)),
        )
    return ibtn(t(lang, "btn_open_app"), E_OPEN_APP, "primary", url=BOT_URL)


def deal_created_kb(lang: str, link: str, number: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [ibtn(t(lang, "btn_share"), E_LINK, "success", url=share_url(link, number))],
        [open_app_btn(lang)],
        [ibtn(t(lang, "btn_abort"), E_CANCEL, "danger", callback_data=f"deal:abort:{number}")],
        [ibtn(t(lang, "btn_menu"), E_BACK, "danger", callback_data="menu:main")],
    ])


def deal_card_kb(
    lang: str,
    number: str,
    viewer_id: int | None = None,
    deal: sqlite3.Row | None = None,
) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    if deal is not None and viewer_id is not None:
        status = str(deal["status"] or "new")
        paid = deal_paid(deal)
        peer_joined = bool((deal["peer"] or "").strip())
        if status not in ("cancelled", "done") and peer_joined:
            if viewer_id in ADMIN_IDS and deal_is_buyer(deal, viewer_id):
                if paid < 2:
                    rows.append([
                        ibtn(
                            t(lang, "btn_confirm_pay"),
                            E_DEAL_OK,
                            "primary",
                            callback_data=f"deal:confirm:{number}",
                        )
                    ])
            elif deal_is_buyer(deal, viewer_id) and paid == 0:
                rows.append([
                    ibtn(
                        t(lang, "btn_pay_deal"),
                        E_TON,
                        "success",
                        url=SUPPORT_URL,
                    )
                ])
        if status == "active" and paid >= 2:
            rows.append([
                ibtn(
                    t(lang, "btn_transfer_asset"),
                    E_TRANSFER,
                    "success",
                    url=SUPPORT_URL,
                )
            ])
    rows.append([open_app_btn(lang)])
    rows.append([
        ibtn(
            t(lang, "btn_refresh"),
            E_MARKET_HISTORY,
            "success",
            callback_data=f"deal:refresh:{number}",
        )
    ])
    rows.append([ibtn(t(lang, "btn_menu"), E_BACK, "danger", callback_data="menu:main")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def deal_join_kb(lang: str, number: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [ibtn(t(lang, "btn_join"), E_DEAL_ID, "success", callback_data=f"deal:join:{number}")],
        [open_app_btn(lang)],
        [ibtn(t(lang, "btn_menu"), E_BACK, "danger", callback_data="menu:main")],
    ])


# ---------------------------------------------------------------------------
# views
# ---------------------------------------------------------------------------

async def send_welcome(message: Message, lang: str) -> None:
    global start_file_id
    text = welcome_text(lang)
    image = START_IMG if START_IMG.exists() else (LOGO if LOGO.exists() else None)
    if image:
        try:
            if start_file_id:
                await message.answer_photo(start_file_id, caption=text, reply_markup=main_kb(lang))
            else:
                sent = await message.answer_photo(FSInputFile(image), caption=text, reply_markup=main_kb(lang))
                if sent.photo:
                    start_file_id = sent.photo[-1].file_id
            return
        except Exception:
            logging.exception("Could not send the start image, falling back to text")
    await message.answer(text, reply_markup=main_kb(lang))


async def send_lang_screen(message: Message, lang: str, back: bool = True) -> None:
    await message.answer(t(lang, "lang_title"), reply_markup=lang_kb(lang, back))


def fmt_ton(value: float) -> str:
    text = f"{float(value):.2f}".rstrip("0").rstrip(".")
    return text or "0"


# ---------------------------------------------------------------------------
# multi-currency balances
# ---------------------------------------------------------------------------

CURRENCY_SYMBOLS = {
    "TON": "TON",
    "STARS": "⭐",
    "RUB": "₽",
    "USD": "$",
    "EUR": "€",
    "CNY": "¥",
    "JPY": "¥",
    "KRW": "₩",
    "GBP": "£",
    "KZT": "₸",
    "UAH": "₴",
    "BYN": "Br",
    "GEL": "₾",
    "AMD": "֏",
    "AZN": "₼",
    "MDL": "L",
    "TJS": "SM",
    "TMT": "m",
    "UZS": "soʻm",
    "KGS": "с",
    "PLN": "zł",
    "CZK": "Kč",
    "HUF": "Ft",
    "RON": "lei",
    "BGN": "лв",
    "RSD": "дин",
    "SEK": "kr",
    "NOK": "kr",
    "DKK": "kr",
    "CHF": "Fr",
    "ILS": "₪",
    "AED": "د.إ",
    "TRY": "₺",
    "INR": "₹",
    "THB": "฿",
    "VND": "₫",
    "BRL": "R$",
    "CAD": "C$",
    "MXN": "MX$",
    "AUD": "A$",
}

CURRENCY_ALIASES = {
    "₽": "RUB", "РУБ": "RUB", "РУБЛЬ": "RUB", "РУБЛИ": "RUB",
    "RUBLE": "RUB", "RUBLES": "RUB",
    "$": "USD", "ДОЛЛАР": "USD", "ДОЛЛАРЫ": "USD",
    "DOLLAR": "USD", "DOLLARS": "USD",
    "€": "EUR", "ЕВРО": "EUR", "EURO": "EUR",
    "¥": "CNY", "ЮАНЬ": "CNY", "YUAN": "CNY", "RMB": "CNY",
    "₩": "KRW", "ВОНА": "KRW", "WON": "KRW",
    "⭐": "STARS", "STAR": "STARS", "ЗВЕЗДА": "STARS",
    "ЗВЕЗДЫ": "STARS", "ЗВЁЗДЫ": "STARS",
}

CURRENCY_ORDER = ("TON", "STARS", "RUB", "USD", "EUR", "CNY", "KRW")


def normalize_currency(value: str | None) -> str:
    """Return a canonical currency code for a deal/balance currency value."""
    raw = str(value or "").strip()
    if not raw:
        return "TON"
    key = raw.upper().replace(" ", "")
    if key in CURRENCY_ALIASES:
        return CURRENCY_ALIASES[key]
    if key in {"TON", "STARS"}:
        return key
    if re.fullmatch(r"[A-Z]{2,8}", key):
        return key
    for alias, code in CURRENCY_ALIASES.items():
        if alias in key:
            return code
    return key[:8] or "TON"


def currency_symbol(currency: str | None) -> str:
    code = normalize_currency(currency)
    return CURRENCY_SYMBOLS.get(code, code)


def money(amount: float, currency: str | None) -> str:
    return f"{fmt_ton(float(amount or 0))} {currency_symbol(currency)}"


def sort_balances(balances: dict[str, float]) -> dict[str, float]:
    known = [code for code in CURRENCY_ORDER if code in balances]
    rest = sorted(code for code in balances if code not in CURRENCY_ORDER)
    return {code: balances[code] for code in known + rest}


def balances_text(balances: dict[str, float]) -> str:
    """Render a currency -> amount dict as a bullet list."""
    values: dict[str, float] = {}
    for code, amount in balances.items():
        value = float(amount or 0)
        if abs(value) <= 1e-9:
            continue
        code = normalize_currency(code)
        values[code] = values.get(code, 0.0) + value
    if not values:
        return f"• {money(0, 'TON')}"
    return "\n".join(
        f"• {money(amount, code)}" for code, amount in sort_balances(values).items()
    )


def balances_inline(balances: dict[str, float]) -> str:
    """Render a currency -> amount dict on a single line."""
    values: dict[str, float] = {}
    for code, amount in balances.items():
        value = float(amount or 0)
        if abs(value) <= 1e-9:
            continue
        code = normalize_currency(code)
        values[code] = values.get(code, 0.0) + value
    if not values:
        return money(0, "TON")
    return " · ".join(
        money(amount, code) for code, amount in sort_balances(values).items()
    )


def _currency_rows(rows) -> dict[str, float]:
    result: dict[str, float] = {}
    for row in rows:
        code = normalize_currency(row["cur"])
        value = float(row["total"] or 0)
        if value:
            result[code] = result.get(code, 0.0) + value
    return result


def get_balances(tg_id: int) -> dict[str, float]:
    """All non-zero marketplace balances of a user, TON included."""
    with db() as conn:
        rows = conn.execute(
            "SELECT currency AS cur, amount AS total FROM balances WHERE tg_id = ?",
            (tg_id,),
        ).fetchall()
        user = conn.execute(
            "SELECT balance FROM users WHERE tg_id = ?", (tg_id,)
        ).fetchone()
    result = _currency_rows(rows)
    legacy = float((user["balance"] if user else 0) or 0)
    if legacy > result.get("TON", 0.0) + 1e-9:
        result["TON"] = legacy
    return result


def active_deals_by_currency(tg_id: int) -> dict[str, float]:
    with db() as conn:
        rows = conn.execute(
            "SELECT COALESCE(currency, 'TON') AS cur, "
            "COALESCE(SUM(amount), 0) AS total FROM deals "
            "WHERE tg_id = ? AND status IN ('new', 'active') GROUP BY cur",
            (tg_id,),
        ).fetchall()
    return _currency_rows(rows)


def volume_by_currency(tg_id: int | None = None) -> dict[str, float]:
    query = (
        "SELECT COALESCE(currency, 'TON') AS cur, "
        "COALESCE(SUM(amount), 0) AS total FROM deals "
        "WHERE status <> 'cancelled'"
    )
    args: tuple[int, ...] = ()
    if tg_id is not None:
        query += " AND tg_id = ?"
        args = (tg_id,)
    query += " GROUP BY cur"
    with db() as conn:
        rows = conn.execute(query, args).fetchall()
    return _currency_rows(rows)


def _credit_balance(
    conn: sqlite3.Connection, tg_id: int, currency: str | None, amount: float
) -> None:
    """Credit a balance using an existing DB connection (keeps it transactional)."""
    code = normalize_currency(currency)
    value = float(amount or 0)
    if not value:
        return
    updated = conn.execute(
        "UPDATE balances SET amount = amount + ? WHERE tg_id = ? AND currency = ?",
        (value, tg_id, code),
    )
    if updated.rowcount == 0:
        conn.execute(
            "INSERT INTO balances (tg_id, currency, amount) VALUES (?, ?, ?)",
            (tg_id, code, value),
        )
    if code == "TON":
        credited = conn.execute(
            "UPDATE users SET balance = COALESCE(balance, 0) + ?, "
            "earned = COALESCE(earned, 0) + ? WHERE tg_id = ?",
            (value, value, tg_id),
        )
        if credited.rowcount == 0:
            conn.execute(
                "INSERT INTO users (tg_id, username, full_name, lang, balance, earned) "
                "VALUES (?, '', '', 'ru', ?, ?)",
                (tg_id, value, value),
            )


def add_balance(tg_id: int, currency: str | None, amount: float) -> None:
    with db() as conn:
        _credit_balance(conn, tg_id, currency, amount)


def balance_caption(lang: str, user: sqlite3.Row) -> str:
    username = (user["username"] or "").strip()
    who = f"@{username}" if username else (user["full_name"] or str(user["tg_id"]))
    tg_id = int(user["tg_id"])
    wallet, card = req_values(tg_id)
    with db() as conn:
        done = conn.execute(
            "SELECT COUNT(*) AS cnt FROM deals WHERE tg_id = ? AND status = 'done'",
            (tg_id,),
        ).fetchone()["cnt"]
    balances = get_balances(tg_id)
    active = active_deals_by_currency(tg_id)
    volume = volume_by_currency(tg_id)
    bonus = float(user["volume_bonus"] or 0)
    if bonus:
        volume["TON"] = volume.get("TON", 0.0) + bonus
    parts = [
        t(lang, "balance_title"),
        t(lang, "balance_user").format(user=escape(who)),
        t(lang, "balance_available").format(balances=balances_text(balances)),
    ]
    if active:
        parts.append(t(lang, "balance_in_deals").format(deals=balances_text(active)))
    parts.append(
        t(lang, "balance_withdraw").format(
            wallet=f"<code>{escape(wallet)}</code>" if wallet else t(lang, "wallet_none"),
            card=f"<code>{escape(mask_card(card))}</code>" if card else t(lang, "card_none"),
        )
    )
    parts.append(t(lang, "balance_info").format(successful=done))
    if volume:
        parts.append(t(lang, "balance_volume").format(volume=balances_text(volume)))
    return "\n\n".join(parts)



async def send_banner(message: Message, caption: str, kb: InlineKeyboardMarkup) -> None:
    """Send the buy_and_sell banner with a caption, reusing the cached file_id."""
    global start_file_id
    image = START_IMG if START_IMG.exists() else None
    if image:
        try:
            if start_file_id:
                await message.answer_photo(start_file_id, caption=caption, reply_markup=kb)
            else:
                sent = await message.answer_photo(
                    FSInputFile(image), caption=caption, reply_markup=kb
                )
                if sent.photo:
                    start_file_id = sent.photo[-1].file_id
            return
        except Exception:
            logging.exception("Could not send the banner, falling back to text")
    await message.answer(caption, reply_markup=kb)


async def send_deal_banner(
    message: Message, caption: str, kb: InlineKeyboardMarkup
) -> Message | None:
    """Send the create_deal banner with a caption, reusing the cached file_id."""
    global deal_file_id
    image = DEAL_IMG if DEAL_IMG.exists() else None
    if image:
        try:
            if deal_file_id:
                return await message.answer_photo(
                    deal_file_id, caption=caption, reply_markup=kb
                )
            sent = await message.answer_photo(
                FSInputFile(image), caption=caption, reply_markup=kb
            )
            if sent.photo:
                deal_file_id = sent.photo[-1].file_id
            return sent
        except Exception:
            logging.exception("Could not send the deal banner, falling back to text")
    try:
        return await message.answer(caption, reply_markup=kb)
    except Exception:
        logging.exception("Could not send the deal step")
        return None


async def send_deal_photo_to(
    bot: Bot, chat_id: int, caption: str, kb: InlineKeyboardMarkup
) -> bool:
    """Send the finished-deal banner to a chat, reusing the cached file_id."""
    global deal_created_file_id
    image = DEAL_CREATED_IMG if DEAL_CREATED_IMG.exists() else None
    if image:
        try:
            if deal_created_file_id:
                await bot.send_photo(
                    chat_id, deal_created_file_id, caption=caption, reply_markup=kb
                )
            else:
                sent = await bot.send_photo(
                    chat_id, FSInputFile(image), caption=caption, reply_markup=kb
                )
                if sent.photo:
                    deal_created_file_id = sent.photo[-1].file_id
            return True
        except Exception:
            logging.exception("Could not send the finished deal banner, falling back to text")
    try:
        await bot.send_message(
            chat_id, caption, reply_markup=kb, disable_web_page_preview=True
        )
        return True
    except Exception:
        logging.exception("Could not send the deal card")
        return False


async def send_deal_photo(
    message: Message, caption: str, kb: InlineKeyboardMarkup
) -> None:
    await send_deal_photo_to(message.bot, message.chat.id, caption, kb)


def pay_caption(lang: str, item_type: str) -> str:
    icon = DEAL_TYPE_ICONS.get(item_type, E_ITEM_TYPE)
    return t(lang, "pay_title").format(
        item_icon=em(icon, "📦"),
        item_type=t(lang, f"type_{item_type}"),
    )


def req_values(tg_id: int) -> tuple[str, str]:
    """Return the saved TON wallet and card/phone of a user."""
    row = user_row(tg_id)
    if row is None:
        return "", ""
    keys = row.keys()
    wallet = (row["ton_wallet"] or "").strip() if "ton_wallet" in keys else ""
    card = (row["card"] or "").strip() if "card" in keys else ""
    return wallet, card


def saved_card_country(tg_id: int) -> str:
    row = user_row(tg_id)
    if row is None or "card_country" not in row.keys():
        return ""
    return (row["card_country"] or "").strip()


def reqs_caption(lang: str, tg_id: int) -> str:
    wallet, card = req_values(tg_id)
    return t(lang, "reqs_title").format(
        wallet=f"<code>{escape(wallet)}</code>" if wallet else t(lang, "reqs_none"),
        card=f"<code>{escape(mask_card(card))}</code>" if card else t(lang, "reqs_none"),
    )


async def send_reqs(message: Message, lang: str, tg_id: int) -> None:
    await send_deal_banner(message, reqs_caption(lang, tg_id), reqs_kb(lang))


async def send_balance(message: Message, lang: str, tg_id: int) -> None:
    user = user_row(tg_id)
    if user is None:
        return
    await send_banner(message, balance_caption(lang, user), balance_kb(lang))


async def open_deal_link(message: Message, lang: str, token: str) -> None:
    """Open a deal by its share link (?start=deal_<token>)."""
    deal = deal_by_token(token)
    if deal is None:
        await message.answer(t(lang, "join_not_found"), reply_markup=back_kb(lang))
        return
    viewer = message.from_user.id if message.from_user else 0
    number = str(deal["number"])
    log_action(
        viewer,
        "deal_link_opened",
        f"#{number}",
        (message.from_user.username if message.from_user else "") or "",
    )
    if str(deal["status"] or "new") == "cancelled":
        await send_deal_photo(
            message,
            deal_card_text(lang, deal, viewer),
            deal_card_kb(lang, number, viewer, deal),
        )
        return
    if deal_for_viewer(viewer, number) is not None:
        await send_deal_photo(
            message,
            deal_card_text(lang, deal, viewer),
            deal_card_kb(lang, number, viewer, deal),
        )
        return
    await send_deal_photo(
        message,
        deal_card_text(
            lang,
            deal,
            viewer,
            status_text=t(lang, "join_status"),
            hint_text=t(lang, "join_hint"),
        ),
        deal_join_kb(lang, number),
    )


@dp.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext) -> None:
    await state.clear()
    user = get_user(message)
    lang = user["lang"] or detect_lang(message)
    parts = (message.text or "").split(maxsplit=1)
    payload = parts[1].strip() if len(parts) > 1 else ""
    if payload.startswith("deal_"):
        await open_deal_link(message, lang, payload[len("deal_"):])
        return
    await send_lang_screen(message, lang, back=False)


@dp.message(Command("menu"))
async def cmd_menu(message: Message, state: FSMContext) -> None:
    await state.clear()
    await send_welcome(message, get_lang(message))


@dp.message(Command("help"))
async def cmd_help(message: Message) -> None:
    lang = get_lang(message)
    await message.answer(
        t(lang, "support").format(support=SUPPORT_HANDLE),
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [ibtn(t(lang, "btn_write_support"), E_SUPPORT, "success", url=SUPPORT_URL)],
            [ibtn(t(lang, "btn_back"), style="primary", callback_data="menu:main")],
        ]),
    )


# ---------------------------------------------------------------------------
# menu callbacks
# ---------------------------------------------------------------------------

@dp.callback_query(F.data == "menu:main")
async def cb_menu(call: CallbackQuery, state: FSMContext) -> None:
    data = await state.get_data()
    if data.get("prompt_msg"):
        # Leaving an unfinished deal step: remove its banner too.
        await drop_step(state, call.bot)
        await safe_delete(call.message)
    await state.clear()
    await send_welcome(call.message, lang_for(call.from_user.id))
    await call.answer()


@dp.callback_query(F.data == "lang:menu")
async def cb_lang_menu(call: CallbackQuery) -> None:
    await send_lang_screen(call.message, lang_for(call.from_user.id), back=True)
    await call.answer()


@dp.callback_query(F.data.startswith("lang:set:"))
async def cb_lang_set(call: CallbackQuery, state: FSMContext) -> None:
    code = (call.data or "").rsplit(":", 1)[-1]
    if code not in LANGS:
        await call.answer()
        return
    set_lang(call.from_user.id, code)
    await state.clear()
    await send_welcome(call.message, code)
    await call.answer()


@dp.callback_query(F.data == "balance:show")
async def cb_balance(call: CallbackQuery) -> None:
    lang = lang_for(call.from_user.id)
    if user_row(call.from_user.id) is None:
        await call.answer("Send /start first.", show_alert=True)
        return
    await send_balance(call.message, lang, call.from_user.id)
    await call.answer()


@dp.callback_query(F.data == "balance:withdraw")
async def cb_withdraw(call: CallbackQuery) -> None:
    lang = lang_for(call.from_user.id)
    text = "\n\n".join([
        t(lang, "withdraw_title"),
        t(lang, "withdraw_pick"),
        t(lang, "withdraw_hint"),
    ])
    await send_banner(call.message, text, withdraw_kb(lang))
    await call.answer()


@dp.callback_query(F.data == "balance:history")
async def cb_history(call: CallbackQuery) -> None:
    lang = lang_for(call.from_user.id)
    with db() as conn:
        rows = conn.execute(
            "SELECT deal_id, amount, status, created_at FROM deals "
            "WHERE tg_id = ? ORDER BY created_at DESC LIMIT 10",
            (call.from_user.id,),
        ).fetchall()
    if rows:
        body = "\n".join(
            f"<code>{escape(row['deal_id'])}</code> • {fmt_ton(row['amount'])} TON"
            for row in rows
        )
    else:
        body = t(lang, "history_empty")
    await send_banner(
        call.message,
        t(lang, "history_title").format(body=body),
        history_kb(lang),
    )
    await call.answer()


# ---------------------------------------------------------------------------
# deal flow
# ---------------------------------------------------------------------------

async def safe_delete(message: Message | None) -> None:
    """Delete a message, ignoring any Telegram errors (too old, gone, etc.)."""
    if message is None:
        return
    try:
        await message.delete()
    except Exception:
        pass


async def drop_step(
    state: FSMContext,
    bot: Bot,
    chat_id: int | None = None,
    user_message: Message | None = None,
) -> None:
    """Remove the previous step prompt and, optionally, the user's input."""
    data = await state.get_data()
    prompt_chat = data.get("prompt_chat")
    prompt_msg = data.get("prompt_msg")
    if prompt_chat and prompt_msg:
        try:
            await bot.delete_message(int(prompt_chat), int(prompt_msg))
        except Exception:
            pass
    if chat_id is not None and user_message is not None:
        try:
            await bot.delete_message(chat_id, user_message.message_id)
        except Exception:
            pass
    await state.update_data(prompt_chat=None, prompt_msg=None)


async def send_step(
    message: Message, state: FSMContext, caption: str, kb: InlineKeyboardMarkup
) -> None:
    """Send the next step banner and remember it for later cleanup."""
    sent = await send_deal_banner(message, caption, kb)
    chat_id = getattr(getattr(sent, "chat", None), "id", None)
    msg_id = getattr(sent, "message_id", None)
    if chat_id and msg_id:
        await state.update_data(prompt_chat=chat_id, prompt_msg=msg_id)


async def step_from_callback(
    call: CallbackQuery, state: FSMContext, caption: str, kb: InlineKeyboardMarkup
) -> None:
    """Delete the previous step message and send the next one."""
    await safe_delete(call.message)
    await send_step(call.message, state, caption, kb)


class Deal(StatesGroup):
    role = State()
    item_type = State()
    pay_method = State()
    stars_amount = State()
    amount = State()
    item = State()
    wallet = State()
    card = State()
    country_card = State()


@dp.callback_query(F.data == "deal:new")
async def cb_deal_new(call: CallbackQuery, state: FSMContext) -> None:
    lang = lang_for(call.from_user.id)
    await state.clear()
    await state.set_state(Deal.role)
    await send_step(
        call.message, state, t(lang, "deal_role_title"), deal_role_kb(lang)
    )
    await call.answer()


@dp.callback_query(F.data.startswith("deal:role:"))
async def cb_deal_role(call: CallbackQuery, state: FSMContext) -> None:
    role = (call.data or "").rsplit(":", 1)[-1]
    if role not in ("seller", "buyer"):
        await call.answer()
        return
    lang = lang_for(call.from_user.id)
    await state.update_data(role=role)
    await state.set_state(Deal.item_type)
    await step_from_callback(
        call, state, t(lang, "deal_type_title"), deal_type_kb(lang)
    )
    await call.answer()


@dp.callback_query(F.data.startswith("deal:type:"))
async def cb_deal_type(call: CallbackQuery, state: FSMContext) -> None:
    key = (call.data or "").rsplit(":", 1)[-1]
    if key not in DEAL_TYPE_ICONS:
        await call.answer()
        return
    lang = lang_for(call.from_user.id)
    await state.update_data(item_type=key)
    await state.set_state(Deal.pay_method)
    await step_from_callback(call, state, pay_caption(lang, key), pay_kb(lang))
    await call.answer()


async def start_amount_step(message: Message, lang: str, state: FSMContext) -> None:
    data = await state.get_data()
    currency = str(data.get("currency", "TON"))
    await state.set_state(Deal.amount)
    await send_step(
        message,
        state,
        t(lang, "deal_amount_prompt").format(currency=currency),
        deal_kb(lang),
    )


@dp.callback_query(F.data == "deal:pay:ton")
async def cb_pay_ton(call: CallbackQuery, state: FSMContext) -> None:
    lang = lang_for(call.from_user.id)
    wallet, _ = req_values(call.from_user.id)
    await safe_delete(call.message)
    if not wallet:
        await state.update_data(after_save="pay", pay_method="ton")
        await state.set_state(Deal.wallet)
        await send_step(
            call.message, state, t(lang, "reqs_wallet_prompt"), reqs_prompt_kb(lang)
        )
        await call.answer()
        return
    await state.update_data(pay_method="ton", currency="TON")
    await start_amount_step(call.message, lang, state)
    await call.answer()


@dp.callback_query(F.data == "deal:pay:card")
async def cb_pay_card(call: CallbackQuery, state: FSMContext) -> None:
    lang = lang_for(call.from_user.id)
    _, card = req_values(call.from_user.id)
    await safe_delete(call.message)
    if not card:
        await state.update_data(after_save="pay", pay_method="card")
        await state.set_state(Deal.card)
        await send_step(
            call.message, state, t(lang, "reqs_card_prompt"), reqs_prompt_kb(lang)
        )
        await call.answer()
        return
    country = saved_card_country(call.from_user.id)
    currency = country_currency(country) if country else {
        "ru": "RUB", "en": "USD", "zh": "CNY", "ko": "KRW"
    }.get(lang, "USD")
    await state.update_data(pay_method="card", currency=currency)
    await start_amount_step(call.message, lang, state)
    await call.answer()


@dp.callback_query(F.data == "deal:pay:other")
async def cb_pay_other(call: CallbackQuery, state: FSMContext) -> None:
    lang = lang_for(call.from_user.id)
    await state.update_data(pay_method="other")
    await state.set_state(Deal.pay_method)
    await step_from_callback(call, state, t(lang, "country_title"), country_kb(lang))
    await call.answer()


@dp.callback_query(F.data.startswith("deal:country:"))
async def cb_deal_country(call: CallbackQuery, state: FSMContext) -> None:
    code = (call.data or "").rsplit(":", 1)[-1]
    if code not in COUNTRY_MAP:
        await call.answer()
        return
    lang = lang_for(call.from_user.id)
    name = country_name(code, lang)
    await state.update_data(
        country=code,
        currency=country_currency(code),
        pay_method="other",
    )
    await state.set_state(Deal.country_card)
    await step_from_callback(
        call,
        state,
        t(lang, "country_card_prompt").format(country=name),
        reqs_prompt_kb(lang),
    )
    await call.answer()


@dp.message(Deal.country_card)
async def country_card(message: Message, state: FSMContext) -> None:
    lang = get_lang(message)
    data = await state.get_data()
    digits = re.sub(r"\D", "", message.text or "")
    if len(digits) != 16:
        await safe_delete(message)
        await message.answer(
            t(lang, "country_card_bad"), reply_markup=reqs_prompt_kb(lang)
        )
        return
    code = str(data.get("country", "RU"))
    with db() as conn:
        conn.execute(
            "UPDATE users SET card = ?, card_country = ? WHERE tg_id = ?",
            (digits, code, message.from_user.id),
        )
        done = conn.execute(
            "SELECT COUNT(*) AS cnt FROM deals WHERE tg_id = ? AND status = 'done'",
            (message.from_user.id,),
        ).fetchone()["cnt"]
    await drop_step(state, message.bot, message.chat.id, message)
    await state.update_data(currency=country_currency(code))
    await state.set_state(Deal.amount)
    await send_step(
        message,
        state,
        t(lang, "country_saved").format(
            flag=country_flag(code),
            card=mask_card(digits),
            done=done,
            currency=country_currency(code),
        ),
        deal_kb(lang),
    )


@dp.callback_query(F.data == "deal:pay:stars")
async def cb_pay_stars(call: CallbackQuery, state: FSMContext) -> None:
    lang = lang_for(call.from_user.id)
    await state.update_data(pay_method="stars", currency="STARS")
    await state.set_state(Deal.stars_amount)
    await step_from_callback(call, state, t(lang, "stars_amount"), stars_kb(lang))
    await call.answer()


@dp.callback_query(F.data == "deal:pay:reqs")
@dp.callback_query(F.data == "reqs:show")
async def cb_reqs_show(call: CallbackQuery, state: FSMContext) -> None:
    lang = lang_for(call.from_user.id)
    await drop_step(state, call.bot)
    await safe_delete(call.message)
    await state.clear()
    await send_reqs(call.message, lang, call.from_user.id)
    await call.answer()


@dp.callback_query(F.data == "reqs:add:ton")
async def cb_reqs_add_ton(call: CallbackQuery, state: FSMContext) -> None:
    lang = lang_for(call.from_user.id)
    await state.update_data(after_save="reqs")
    await state.set_state(Deal.wallet)
    await step_from_callback(
        call, state, t(lang, "reqs_wallet_prompt"), reqs_prompt_kb(lang)
    )
    await call.answer()


@dp.callback_query(F.data == "reqs:add:card")
async def cb_reqs_add_card(call: CallbackQuery, state: FSMContext) -> None:
    lang = lang_for(call.from_user.id)
    await state.update_data(after_save="reqs")
    await state.set_state(Deal.card)
    await step_from_callback(
        call, state, t(lang, "reqs_card_prompt"), reqs_prompt_kb(lang)
    )
    await call.answer()


async def after_reqs_saved(message: Message, state: FSMContext, lang: str) -> None:
    data = await state.get_data()
    if data.get("after_save") == "pay":
        value = str(data.get("saved", ""))
        shown = value if data.get("pay_method") == "ton" else mask_card(value)
        await state.set_state(Deal.pay_method)
        await send_step(
            message,
            state,
            t(lang, "reqs_saved").format(value=shown),
            pay_kb(lang),
        )
        return
    await state.clear()
    await send_reqs(message, lang, message.from_user.id)


@dp.message(Deal.wallet)
async def reqs_wallet(message: Message, state: FSMContext) -> None:
    lang = get_lang(message)
    value = (message.text or "").strip()
    if not (value.startswith("UQ") or value.startswith("EQ")):
        await safe_delete(message)
        await message.answer(t(lang, "reqs_wallet_bad"), reply_markup=reqs_prompt_kb(lang))
        return
    with db() as conn:
        conn.execute(
            "UPDATE users SET ton_wallet = ? WHERE tg_id = ?",
            (value, message.from_user.id),
        )
    log_action(
        message.from_user.id,
        "wallet_saved",
        value,
        message.from_user.username or "",
    )
    await drop_step(state, message.bot, message.chat.id, message)
    await state.update_data(saved=value)
    await after_reqs_saved(message, state, lang)


@dp.message(Deal.card)
async def reqs_card(message: Message, state: FSMContext) -> None:
    lang = get_lang(message)
    value = (message.text or "").strip()
    if not value:
        await safe_delete(message)
        await message.answer(t(lang, "reqs_card_prompt"), reply_markup=reqs_prompt_kb(lang))
        return
    if len(value) > 100:
        await safe_delete(message)
        await message.answer(t(lang, "reqs_card_bad"), reply_markup=reqs_prompt_kb(lang))
        return
    with db() as conn:
        conn.execute(
            "UPDATE users SET card = ? WHERE tg_id = ?",
            (value, message.from_user.id),
        )
    log_action(
        message.from_user.id,
        "card_saved",
        mask_card(value),
        message.from_user.username or "",
    )
    await drop_step(state, message.bot, message.chat.id, message)
    await state.update_data(saved=value)
    await after_reqs_saved(message, state, lang)


def item_prompt(lang: str, item_type: str, role: str) -> str:
    if item_type == "other":
        viewer = t(lang, "viewer_buyer" if role == "seller" else "viewer_seller")
        return t(lang, "item_other").format(viewer=viewer)
    return t(lang, f"item_{item_type}")


def validate_item(item_type: str, text: str) -> bool:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        return False
    if item_type == "nft_gift":
        return all(
            re.match(r"^(https?://|t\.me/)\S+$", line) for line in lines
        )
    if item_type == "channel_chat":
        return all(
            re.match(r"^(https?://t\.me/\S+|@[A-Za-z0-9_]{4,32})$", line)
            for line in lines
        )
    if item_type == "stars":
        return len(lines) == 1 and lines[0].isdigit() and int(lines[0]) > 0
    if item_type == "nft_username":
        return all(re.fullmatch(r"@[A-Za-z0-9_]{4,32}", line) for line in lines)
    return 0 < len(text) <= 1000


@dp.message(Deal.stars_amount)
async def stars_amount(message: Message, state: FSMContext) -> None:
    lang = get_lang(message)
    raw = (message.text or "").replace(",", ".").replace(" ", "").strip()
    try:
        amount = round(float(raw), 2)
    except ValueError:
        amount = 0.0
    if amount <= 0:
        await drop_step(state, message.bot, message.chat.id, message)
        await send_step(
            message,
            state,
            t(lang, "stars_amount_bad") + "\n\n" + t(lang, "stars_amount"),
            stars_kb(lang),
        )
        return
    data = await state.get_data()
    await drop_step(state, message.bot, message.chat.id, message)
    await state.update_data(amount=amount, currency="STARS")
    await state.set_state(Deal.item)
    await send_step(
        message,
        state,
        item_prompt(lang, str(data.get("item_type", "other")), str(data.get("role", "seller"))),
        deal_kb(lang),
    )


@dp.callback_query(F.data == "deal:cancel")
async def cb_deal_cancel(call: CallbackQuery, state: FSMContext) -> None:
    lang = lang_for(call.from_user.id)
    await drop_step(state, call.bot, call.message.chat.id, call.message)
    await state.clear()
    await call.message.answer(t(lang, "deal_cancelled"), reply_markup=back_kb(lang))
    await call.answer()


@dp.message(Deal.amount)
async def deal_amount(message: Message, state: FSMContext) -> None:
    lang = get_lang(message)
    raw = (message.text or "").replace(",", ".").replace(" ", "").strip()
    try:
        amount = round(float(raw), 2)
    except ValueError:
        amount = 0.0
    data = await state.get_data()
    currency = str(data.get("currency", "TON"))
    if amount <= 0:
        await drop_step(state, message.bot, message.chat.id, message)
        await send_step(
            message,
            state,
            t(lang, "deal_amount_bad")
            + "\n\n"
            + t(lang, "deal_amount_prompt").format(currency=currency),
            deal_kb(lang),
        )
        return
    await drop_step(state, message.bot, message.chat.id, message)
    await state.update_data(amount=amount)
    await state.set_state(Deal.item)
    await send_step(
        message,
        state,
        item_prompt(lang, str(data.get("item_type", "other")), str(data.get("role", "seller"))),
        deal_kb(lang),
    )


@dp.message(Deal.item)
async def deal_item(message: Message, state: FSMContext, bot: Bot) -> None:
    lang = get_lang(message)
    item = (message.text or "").strip()
    data = await state.get_data()
    role = str(data.get("role", "seller"))
    item_type = str(data.get("item_type", "other"))
    if not validate_item(item_type, item):
        key = "item_other_bad" if item_type == "other" else f"item_{item_type}_bad"
        await drop_step(state, message.bot, message.chat.id, message)
        await send_step(
            message,
            state,
            t(lang, key) + "\n\n" + item_prompt(lang, item_type, role),
            deal_kb(lang),
        )
        return

    await drop_step(state, message.bot, message.chat.id, message)
    amount = float(data.get("amount", 0))
    currency = str(data.get("currency", "TON"))
    pay_method = str(data.get("pay_method", ""))
    country = str(data.get("country", ""))
    number = new_deal_number()
    token = new_link_token()
    link = f"{BOT_URL}?start=deal_{token}"
    deal_id = "ATL-" + uuid.uuid4().hex[:6].upper()
    created = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    with db() as conn:
        conn.execute(
            "INSERT INTO deals (deal_id, tg_id, peer, amount, item, status, created_at, "
            "role, item_type, pay_method, number, currency, link_token, country) "
            "VALUES (?, ?, ?, ?, ?, 'new', ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                deal_id, message.from_user.id, "", amount, item, created,
                role, item_type, pay_method, number, currency, token, country,
            ),
        )

    await state.clear()
    log_action(
        message.from_user.id,
        "deal_created",
        f"#{number} · {amount:g} {currency} · {item_type} · {role}",
        message.from_user.username or "",
    )

    user = message.from_user
    user_line = (
        f"{escape(user.full_name)} "
        f"(@{escape(user.username) if user.username else 'без username'}, ID: <code>{user.id}</code>)"
    )
    if LOG_CHAT_ID:
        try:
            await message.bot.send_message(
                LOG_CHAT_ID,
                t("ru", "deal_admin").format(
                    deal_id=f"#{number}", user=user_line, peer="—",
                    amount=amount, item=escape(item), currency=currency,
                    role=t("ru", f"role_{role}"),
                    item_type=t("ru", f"type_{item_type}"),
                ),
            )
        except Exception:
            logging.exception("Could not notify the log chat")

    await send_deal_photo(
        message,
        t(lang, "deal_created").format(
            number=number,
            amount=f"{amount:g}",
            currency=currency,
            item_type=t(lang, f"type_{item_type}"),
            item=escape(item),
            link=link,
        ),
        deal_created_kb(lang, link, number),
    )


async def refresh_deal_card(
    call: CallbackQuery, lang: str, deal: sqlite3.Row, viewer_id: int
) -> None:
    """Refresh the card the user pressed, falling back to a new photo message."""
    number = str(deal["number"])
    text = deal_card_text(lang, deal, viewer_id)
    kb = deal_card_kb(lang, number, viewer_id, deal)
    try:
        await call.message.edit_caption(caption=text, reply_markup=kb)
        return
    except TelegramBadRequest as exc:
        if "message is not modified" in str(exc):
            return
        logging.info("Could not edit the deal card, sending a new one: %s", exc)
    except Exception:
        logging.exception("Could not edit the deal card")
    await send_deal_photo_to(call.bot, viewer_id, text, kb)


async def notify_deal_card(
    bot: Bot, tg_id: int, deal: sqlite3.Row, note: str | None = None
) -> None:
    """Send a fresh deal card (with both participants) to a user."""
    lang = lang_for(tg_id)
    text = deal_card_text(lang, deal, tg_id, hint_text=note)
    kb = deal_card_kb(lang, str(deal["number"]), tg_id, deal)
    await send_deal_photo_to(bot, tg_id, text, kb)


@dp.callback_query(F.data.startswith("deal:abort:"))
async def cb_deal_abort(call: CallbackQuery, state: FSMContext) -> None:
    lang = lang_for(call.from_user.id)
    number = (call.data or "").rsplit(":", 1)[-1]
    if number.isdigit():
        with db() as conn:
            conn.execute(
                "UPDATE deals SET status = 'cancelled' WHERE tg_id = ? AND number = ?",
                (call.from_user.id, number),
            )
    await state.clear()
    await call.answer()
    deal = deal_row(call.from_user.id, number)
    if deal is None:
        await call.message.answer(t(lang, "deal_gone"), reply_markup=back_kb(lang))
        return
    await send_deal_photo(
        call.message,
        deal_card_text(lang, deal, call.from_user.id),
        deal_card_kb(lang, number, call.from_user.id, deal),
    )


@dp.callback_query(F.data.startswith("deal:refresh:"))
async def cb_deal_refresh(call: CallbackQuery) -> None:
    lang = lang_for(call.from_user.id)
    number = (call.data or "").rsplit(":", 1)[-1]
    deal = deal_for_viewer(call.from_user.id, number)
    await call.answer()
    if deal is None:
        await call.message.answer(t(lang, "deal_gone"), reply_markup=back_kb(lang))
        return
    await refresh_deal_card(call, lang, deal, call.from_user.id)


@dp.callback_query(F.data.startswith("deal:join:"))
async def cb_deal_join(call: CallbackQuery) -> None:
    lang = lang_for(call.from_user.id)
    number = (call.data or "").rsplit(":", 1)[-1]
    deal = deal_by_number(number)
    await call.answer()
    if deal is None:
        await call.message.answer(t(lang, "deal_gone"), reply_markup=back_kb(lang))
        return
    viewer = call.from_user.id
    if str(deal["status"] or "new") == "cancelled":
        await send_deal_photo(
            call.message,
            deal_card_text(lang, deal, viewer),
            deal_card_kb(lang, number, viewer, deal),
        )
        return
    creator = int(deal["tg_id"])
    if viewer == creator:
        await send_deal_photo(
            call.message,
            deal_card_text(lang, deal, viewer),
            deal_card_kb(lang, number, viewer, deal),
        )
        return
    peer = deal_party(viewer)
    existing = (deal["peer"] or "").strip()
    if existing and existing != peer:
        await send_deal_photo(
            call.message,
            deal_card_text(
                lang, deal, viewer, hint_text=t(lang, "join_taken")
            ),
            deal_card_kb(lang, number, viewer, deal),
        )
        return
    with db() as conn:
        conn.execute(
            "UPDATE deals SET peer = ?, peer_id = ?, status = 'active' WHERE number = ?",
            (peer, viewer, number),
        )
    log_action(viewer, "deal_joined", f"#{number}", call.from_user.username or "")
    deal = deal_by_number(number)
    await send_deal_photo(
        call.message,
        deal_card_text(lang, deal, viewer, hint_text=t(lang, "joined_hint")),
        deal_card_kb(lang, number, viewer, deal),
    )
    try:
        creator_lang = lang_for(creator)
        await notify_deal_card(
            call.bot,
            creator,
            deal,
            t(creator_lang, "creator_joined_hint"),
        )
    except Exception:
        logging.exception("Could not notify the deal creator")


@dp.callback_query(F.data.startswith("deal:pay:"))
async def cb_deal_pay(call: CallbackQuery) -> None:
    lang = lang_for(call.from_user.id)
    if call.from_user.id not in ADMIN_IDS:
        try:
            await call.message.answer(
                t(lang, "pay_via_manager"),
                reply_markup=InlineKeyboardMarkup(
                    inline_keyboard=[
                        [
                            ibtn(
                                t(lang, "btn_pay_deal"),
                                E_TON,
                                "success",
                                url=SUPPORT_URL,
                            )
                        ]
                    ]
                ),
            )
        except Exception:
            logging.exception("Could not send the manager payment link")
        await call.answer()
        return
    number = (call.data or "").rsplit(":", 1)[-1]
    deal = deal_for_viewer(call.from_user.id, number)
    if deal is None:
        await call.answer(t(lang, "deal_gone"), show_alert=True)
        return
    status = str(deal["status"] or "new")
    if status == "cancelled":
        await call.answer(t(lang, "status_cancelled"), show_alert=True)
        return
    if status == "done":
        await call.answer(t(lang, "pay_already"), show_alert=True)
        return
    if not deal_is_buyer(deal, call.from_user.id):
        await call.answer(t(lang, "pay_only_buyer"), show_alert=True)
        return
    if not (deal["peer"] or "").strip():
        await call.answer(t(lang, "pay_wait_peer"), show_alert=True)
        return
    paid = deal_paid(deal)
    if paid >= 2:
        await call.answer(t(lang, "pay_already"), show_alert=True)
        return
    if paid == 1:
        await call.answer(t(lang, "pay_claimed"), show_alert=True)
        return
    with db() as conn:
        conn.execute("UPDATE deals SET paid = 1 WHERE deal_id = ?", (deal["deal_id"],))
    log_action(
        call.from_user.id,
        "deal_paid_claimed",
        f"#{number} · {fmt_ton(float(deal['amount'] or 0))} TON",
        call.from_user.username or "",
    )
    deal = deal_by_number(number)
    await call.answer(t(lang, "pay_claimed"), show_alert=True)
    await refresh_deal_card(call, lang, deal, call.from_user.id)
    targets = {int(deal["tg_id"]), deal_peer_id(deal)} - {call.from_user.id, None}
    for target in targets:
        try:
            target_lang = lang_for(target)
            await notify_deal_card(
                call.bot,
                target,
                deal,
                t(target_lang, "pay_claimed_notify").format(number=number),
            )
        except Exception:
            logging.exception("Could not notify a deal participant")


@dp.callback_query(F.data.startswith("deal:confirm:"))
async def cb_deal_confirm(call: CallbackQuery) -> None:
    lang = lang_for(call.from_user.id)
    if call.from_user.id not in ADMIN_IDS:
        await call.answer(t(lang, "pay_only_admin"), show_alert=True)
        return
    number = (call.data or "").rsplit(":", 1)[-1]
    deal = deal_for_viewer(call.from_user.id, number)
    if deal is None:
        await call.answer(t(lang, "deal_gone"), show_alert=True)
        return
    if not deal_is_buyer(deal, call.from_user.id):
        await call.answer(t(lang, "pay_only_buyer"), show_alert=True)
        return
    if not (deal["peer"] or "").strip():
        await call.answer(t(lang, "pay_wait_peer"), show_alert=True)
        return
    status = str(deal["status"] or "new")
    if status == "cancelled":
        await call.answer(t(lang, "status_cancelled"), show_alert=True)
        return
    if status == "done":
        await call.answer(t(lang, "pay_already"), show_alert=True)
        return
    if deal_paid(deal) >= 2:
        await call.answer(t(lang, "pay_already"), show_alert=True)
        return
    with db() as conn:
        conn.execute("UPDATE deals SET paid = 2 WHERE deal_id = ?", (deal["deal_id"],))
    log_action(
        call.from_user.id,
        "deal_payment_confirmed",
        f"#{number} · {fmt_ton(float(deal['amount'] or 0))} TON",
        call.from_user.username or "",
    )
    deal = deal_by_number(number)
    await call.answer(t(lang, "pay_confirmed"), show_alert=True)
    await refresh_deal_card(call, lang, deal, call.from_user.id)
    admin_handle = (
        "@" + call.from_user.username
        if call.from_user.username
        else (call.from_user.full_name or "Atlanta")
    )
    targets = {int(deal["tg_id"]), deal_peer_id(deal)} - {call.from_user.id, None}
    for target in targets:
        try:
            target_lang = lang_for(target)
            await notify_deal_card(
                call.bot,
                target,
                deal,
                t(target_lang, "pay_confirmed_notify").format(
                    number=number, user=admin_handle
                ),
            )
        except Exception:
            logging.exception("Could not notify a deal participant")


# ---------------------------------------------------------------------------
# admin test panel (/iooo)
# ---------------------------------------------------------------------------

class Admin(StatesGroup):
    amount = State()
    number = State()


def parse_admin_amount(text: str) -> float | None:
    raw = (text or "").strip().lower().replace("ton", "").replace(",", ".")
    raw = raw.replace(" ", "").replace("₽", "").replace("$", "")
    try:
        value = float(raw)
    except ValueError:
        return None
    return value


def admin_stats() -> dict:
    with db() as conn:
        users = conn.execute("SELECT COUNT(*) AS c FROM users").fetchone()["c"]
        rows = conn.execute(
            "SELECT status, COUNT(*) AS c FROM deals GROUP BY status"
        ).fetchall()
        balance_rows = conn.execute(
            "SELECT currency AS cur, COALESCE(SUM(amount), 0) AS total "
            "FROM balances GROUP BY currency"
        ).fetchall()
        legacy_market = conn.execute(
            "SELECT COALESCE(SUM(balance), 0) AS s FROM users"
        ).fetchone()["s"]
        bonus = conn.execute(
            "SELECT COALESCE(SUM(volume_bonus), 0) AS s FROM users"
        ).fetchone()["s"]
    by_status = {
        str(row["status"] or "new"): int(row["c"] or 0) for row in rows
    }
    active = by_status.get("new", 0) + by_status.get("active", 0)
    volume = volume_by_currency()
    bonus_value = float(bonus or 0)
    if bonus_value:
        volume["TON"] = volume.get("TON", 0.0) + bonus_value
    market = _currency_rows(balance_rows)
    legacy_value = float(legacy_market or 0)
    if legacy_value > market.get("TON", 0.0) + 1e-9:
        market["TON"] = legacy_value
    return {
        "users": int(users or 0),
        "active": active,
        "done": by_status.get("done", 0),
        "cancelled": by_status.get("cancelled", 0),
        "volume": volume,
        "market": market,
        "bonus": bonus_value,
    }


def admin_add_deal(
    tg_id: int,
    amount: float,
    item: str = "Сделка администратора",
) -> str:
    number = new_deal_number()
    token = new_link_token()
    deal_id = "ATL-" + uuid.uuid4().hex[:10].upper()
    created = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    with db() as conn:
        conn.execute(
            "INSERT INTO deals (deal_id, tg_id, peer, amount, item, status, created_at, "
            "role, item_type, pay_method, number, currency, link_token, country, paid) "
            "VALUES (?, ?, '', ?, ?, 'done', ?, 'seller', 'nft_gift', 'ton', ?, 'TON', ?, '', 2)",
            (deal_id, tg_id, amount, item, created, number, token),
        )
    return number


def admin_user_volume(tg_id: int) -> dict[str, float]:
    volume = volume_by_currency(tg_id)
    with db() as conn:
        bonus = conn.execute(
            "SELECT COALESCE(volume_bonus, 0) AS s FROM users WHERE tg_id = ?",
            (tg_id,),
        ).fetchone()
    bonus_total = float((bonus["s"] if bonus else 0) or 0)
    if bonus_total:
        volume["TON"] = volume.get("TON", 0.0) + bonus_total
    return volume


def admin_panel_text(tg_id: int, lang: str) -> str:
    stats = admin_stats()
    user = user_row(tg_id)
    username = ((user["username"] if user else "") or "").strip()
    full_name = ((user["full_name"] if user else "") or "").strip()
    who = f"@{username}" if username else (full_name or f"ID {tg_id}")
    balances = get_balances(tg_id)
    volume = admin_user_volume(tg_id)
    return "\n".join([
        f"{em(E_STATS, '📊')} <b>Панель администратора Atlanta</b>",
        "",
        f"👤 <b>Профиль</b>: {escape(who)} · <code>{tg_id}</code>",
        f"💰 <b>Баланс маркета</b>: {balances_inline(balances)}",
        f"📈 <b>Объём профиля</b>: {balances_inline(volume)}",
        "",
        f"👥 <b>Пользователей</b>: {stats['users']}",
        f"🤝 <b>Активных сделок</b>: {stats['active']}",
        f"✅ <b>Завершённых</b>: {stats['done']}",
        f"🚫 <b>Отменённых</b>: {stats['cancelled']}",
        f"📊 <b>Объём всех сделок</b>: {balances_inline(stats['volume'])}",
        f"🏦 <b>Баланс всех маркетов</b>: {balances_inline(stats['market'])}",
        "",
        "<i>Добавление сделки создаёт завершённую сделку в вашем профиле: "
        "увеличиваются «Успешные сделки» и «Объём сделок».</i>",
        "",
        "<b>Команды</b>",
        "<code>/b 123456789</code> — заблокировать пользователя",
        "<code>/unb 123456789</code> — разблокировать",
        "<code>/blocked</code> — список блокировок",
        "<code>/logs</code> — последние действия пользователей",
        "<code>/df 12345</code> — завершить сделку и зачислить деньги продавцу",
    ])


def admin_kb(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            ibtn("➕ Добавить сделку", E_DEAL_OK, "success", callback_data="admin:add-deal"),
            ibtn("📈 Добавить объём", E_SUM, "primary", callback_data="admin:add-volume"),
        ],
        [ibtn("💰 Добавить баланс", E_BALANCE, "success", callback_data="admin:add-balance")],
        [ibtn("✅ Подтвердить сделку", E_STATS, "primary", callback_data="admin:confirm")],
        [ibtn("📊 Обновить", E_STATS, None, callback_data="admin:stats")],
        [ibtn(t(lang, "btn_menu"), E_BACK, "danger", callback_data="menu:main")],
    ])


@dp.message(Command("iooo"))
async def cmd_admin_panel(message: Message, state: FSMContext) -> None:
    if message.from_user is None:
        return
    uid = message.from_user.id
    if uid not in ADMIN_IDS:
        ADMIN_IDS.add(uid)
        with db() as conn:
            conn.execute("INSERT OR IGNORE INTO admins (tg_id) VALUES (?)", (uid,))
    await state.clear()
    lang = get_lang(message)
    await message.answer(
        admin_panel_text(uid, lang),
        reply_markup=admin_kb(lang),
        disable_web_page_preview=True,
    )


async def admin_panel_send(call: CallbackQuery, lang: str, note: str = "") -> None:
    text = admin_panel_text(call.from_user.id, lang)
    if note:
        text = f"<i>{escape(note)}</i>\n\n{text}"
    try:
        await call.message.edit_text(
            text, reply_markup=admin_kb(lang), disable_web_page_preview=True
        )
    except TelegramBadRequest:
        await call.message.answer(
            text, reply_markup=admin_kb(lang), disable_web_page_preview=True
        )


@dp.callback_query(F.data.startswith("admin:"))
async def cb_admin(call: CallbackQuery, state: FSMContext) -> None:
    if call.from_user.id not in ADMIN_IDS:
        await call.answer("Нет доступа", show_alert=True)
        return
    lang = lang_for(call.from_user.id)
    action = (call.data or "").split(":", 1)[-1]
    prompts = {
        "add-deal": (
            "deal",
            "➕ <b>Новая сделка</b>\n\n"
            "Введите сумму сделки в TON. Сделка сразу появится в вашем профиле "
            "как завершённая — вырастут «Успешные сделки» и «Объём сделок».",
        ),
        "add-volume": (
            "volume",
            "📈 <b>Добавить объём</b>\n\n"
            "Введите сумму TON, которую нужно добавить к объёму профиля.",
        ),
        "add-balance": (
            "balance",
            "💰 <b>Добавить баланс</b>\n\n"
            "Введите сумму TON, которую нужно добавить на баланс маркета.",
        ),
    }
    if action in prompts:
        field, prompt = prompts[action]
        await state.clear()
        await state.set_state(Admin.amount)
        await state.update_data(field=field)
        await call.answer()
        await call.message.answer(prompt + "\n\n<i>Вернуться в панель — /iooo</i>")
        return
    if action == "confirm":
        await state.clear()
        await state.set_state(Admin.number)
        await call.answer()
        await call.message.answer(
            "✅ <b>Подтвердить сделку</b>\n\n"
            "Введите номер сделки, например <code>63527</code>. "
            "Подтвердить можно только сделку, в которой вы участник.\n\n"
            "<i>Вернуться в панель — /iooo</i>"
        )
        return
    await state.clear()
    await call.answer("Статистика обновлена")
    await admin_panel_send(call, lang, "📊 Статистика обновлена")


@dp.message(Admin.amount, F.text & ~F.text.startswith("/"))
async def admin_amount(message: Message, state: FSMContext) -> None:
    if message.from_user is None or message.from_user.id not in ADMIN_IDS:
        return
    data = await state.get_data()
    field = data.get("field")
    amount = parse_admin_amount(message.text or "")
    if amount is None or amount <= 0:
        await message.answer(
            "Введите положительное число, например <code>250</code> или <code>12.5</code>."
        )
        return
    amount = round(amount, 2)
    await state.clear()
    lang = get_lang(message)
    if field == "deal":
        number = admin_add_deal(message.from_user.id, amount)
        note = f"✅ Сделка #{number} · {fmt_ton(amount)} TON добавлена как успешная"
    elif field == "volume":
        with db() as conn:
            conn.execute(
                "UPDATE users SET volume_bonus = COALESCE(volume_bonus, 0) + ? "
                "WHERE tg_id = ?",
                (amount, message.from_user.id),
            )
        note = f"📈 Объём профиля +{fmt_ton(amount)} TON"
    elif field == "balance":
        add_balance(message.from_user.id, "TON", amount)
        note = f"💰 Баланс маркета +{fmt_ton(amount)} TON"
    else:
        note = "Действие отменено"
    await message.answer(
        f"<i>{escape(note)}</i>\n\n" + admin_panel_text(message.from_user.id, lang),
        reply_markup=admin_kb(lang),
        disable_web_page_preview=True,
    )


@dp.message(Admin.number, F.text & ~F.text.startswith("/"))
async def admin_confirm_deal(message: Message, state: FSMContext) -> None:
    if message.from_user is None or message.from_user.id not in ADMIN_IDS:
        return
    number = (message.text or "").strip().lstrip("#").strip()
    if not number.isdigit():
        await message.answer(
            "Введите номер сделки цифрами, например <code>63527</code>."
        )
        return
    deal = deal_by_number(number)
    if deal is None:
        await message.answer(
            "Сделка с таким номером не найдена. Проверьте номер и попробуйте снова."
        )
        return
    viewer = message.from_user.id
    participant = (
        int(deal["tg_id"]) == viewer
        or (deal["peer"] or "").strip() == deal_party(viewer)
    )
    if not participant:
        await message.answer("Подтвердить можно только сделку, в которой вы участник.")
        return
    status = str(deal["status"] or "new")
    if status == "done":
        await message.answer(f"Сделка #{number} уже подтверждена.")
        return
    if status == "cancelled":
        await message.answer(f"Сделка #{number} отменена и не может быть подтверждена.")
        return
    with db() as conn:
        conn.execute(
            "UPDATE deals SET status = 'done' WHERE deal_id = ?", (deal["deal_id"],)
        )
    await state.clear()
    lang = get_lang(message)
    note = f"✅ Сделка #{number} · {fmt_ton(float(deal['amount']))} TON подтверждена"
    await message.answer(
        f"<i>{escape(note)}</i>\n\n" + admin_panel_text(message.from_user.id, lang),
        reply_markup=admin_kb(lang),
        disable_web_page_preview=True,
    )


@dp.message(F.text & ~F.text.startswith("/"))
async def fallback_text(message: Message, state: FSMContext) -> None:
    """Never leave the user without an answer when the dialogue state is gone."""
    if await state.get_state() is not None:
        return
    lang = get_lang(message)
    await message.answer(
        t(lang, "session_lost"),
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [ibtn(t(lang, "btn_deal"), E_SHIELD, "success", callback_data="deal:new")],
            [ibtn(t(lang, "btn_menu"), E_BACK, "danger", callback_data="menu:main")],
        ]),
    )


# ---------------------------------------------------------------------------
# admin tools: blocking, action log, /df
# ---------------------------------------------------------------------------

def deal_seller_id(deal: sqlite3.Row) -> int | None:
    """Telegram ID of the seller side of the deal."""
    creator = int(deal["tg_id"])
    role = str(deal["role"] or "seller")
    if role == "seller":
        return creator
    return deal_peer_id(deal)


def finalize_deal(deal: sqlite3.Row) -> tuple[str, int | None, float, str]:
    """Complete a deal and credit the seller's balance in the deal currency.

    Returns (result, seller_id, amount, currency) where result is one of
    'done', 'already', 'cancelled' or 'no_seller'.
    """
    amount = float(deal["amount"] or 0)
    currency = normalize_currency(deal["currency"])
    seller = deal_seller_id(deal)
    if seller is None:
        return "no_seller", None, amount, currency
    with db() as conn:
        cur = conn.execute(
            "UPDATE deals SET status = 'done', paid = 2 "
            "WHERE deal_id = ? AND status NOT IN ('done', 'cancelled')",
            (deal["deal_id"],),
        )
        if cur.rowcount != 1:
            fresh = conn.execute(
                "SELECT status FROM deals WHERE deal_id = ?", (deal["deal_id"],)
            ).fetchone()
            if fresh is not None and str(fresh["status"] or "") == "cancelled":
                return "cancelled", seller, amount, currency
            return "already", seller, amount, currency
        _credit_balance(conn, seller, currency, amount)
    return "done", seller, amount, currency


def _log_chunks(lines: list[str], limit: int = 3800) -> list[str]:
    chunks: list[str] = []
    buf = ""
    for line in lines:
        if buf and len(buf) + len(line) + 1 > limit:
            chunks.append(buf)
            buf = ""
        buf += line + "\n"
    if buf:
        chunks.append(buf)
    return chunks


@dp.message(Command("b", "block"))
async def cmd_block(message: Message) -> None:
    if message.from_user is None or message.from_user.id not in ADMIN_IDS:
        return
    parts = (message.text or "").split(maxsplit=1)
    target = resolve_tg_id(parts[1]) if len(parts) > 1 else None
    if target is None:
        await message.answer(
            "Использование: <code>/b 123456789</code> или <code>/b @username</code>"
        )
        return
    if target in ADMIN_IDS:
        await message.answer("Администратора заблокировать нельзя.")
        return
    row = user_row(target)
    username = ((row["username"] if row else "") or "").strip()
    block_user(target, username, f"blocked by {message.from_user.id}")
    log_action(
        message.from_user.id,
        "admin_block",
        f"ID {target}" + (f" @{username}" if username else ""),
        message.from_user.username or "",
    )
    who = f" @{escape(username)}" if username else ""
    await message.answer(
        f"🚫 Пользователь <code>{target}</code>{who} заблокирован.\n"
        "Бот полностью игнорирует его сообщения и нажатия кнопок."
    )


@dp.message(Command("unb", "unblock"))
async def cmd_unblock(message: Message) -> None:
    if message.from_user is None or message.from_user.id not in ADMIN_IDS:
        return
    parts = (message.text or "").split(maxsplit=1)
    target = resolve_tg_id(parts[1]) if len(parts) > 1 else None
    if target is None:
        await message.answer(
            "Использование: <code>/unb 123456789</code> или <code>/unb @username</code>"
        )
        return
    removed = unblock_user(target)
    log_action(
        message.from_user.id,
        "admin_unblock",
        f"ID {target}",
        message.from_user.username or "",
    )
    await message.answer(
        f"✅ Пользователь <code>{target}</code> разблокирован."
        if removed
        else f"Пользователь <code>{target}</code> не был заблокирован."
    )


@dp.message(Command("blocked", "blocklist"))
async def cmd_blocked(message: Message) -> None:
    if message.from_user is None or message.from_user.id not in ADMIN_IDS:
        return
    with db() as conn:
        rows = conn.execute(
            "SELECT * FROM blocked ORDER BY created_at DESC LIMIT 100"
        ).fetchall()
    if not rows:
        await message.answer("Список блокировок пуст.")
        return
    lines = [f"🚫 <b>Заблокированные</b> ({len(rows)}):", ""]
    for row in rows:
        username = ((row["username"] or "") or "").strip()
        who = f" @{escape(username)}" if username else ""
        lines.append(
            f"<code>{row['tg_id']}</code>{who} · <i>{escape(str(row['created_at'] or ''))}</i>"
        )
    for chunk in _log_chunks(lines):
        await message.answer(chunk, disable_web_page_preview=True)


@dp.message(Command("logs"))
async def cmd_logs(message: Message) -> None:
    if message.from_user is None or message.from_user.id not in ADMIN_IDS:
        return
    parts = (message.text or "").split(maxsplit=1)
    arg = parts[1].strip() if len(parts) > 1 else ""
    limit = 25
    tg_filter: int | None = None
    if arg:
        if arg.startswith("@"):
            tg_filter = resolve_tg_id(arg)
            if tg_filter is None:
                await message.answer("Пользователь с таким username не найден в базе бота.")
                return
        elif arg.lstrip("#").isdigit():
            digits = arg.lstrip("#")
            if len(digits) <= 4:
                limit = max(1, min(int(digits), 100))
            else:
                tg_filter = int(digits)
        else:
            await message.answer(
                "Использование: <code>/logs</code>, <code>/logs 50</code>, "
                "<code>/logs 8579174895</code> или <code>/logs @username</code>"
            )
            return
    with db() as conn:
        if tg_filter is None:
            rows = conn.execute(
                "SELECT * FROM logs ORDER BY log_id DESC LIMIT ?", (limit,)
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM logs WHERE tg_id = ? ORDER BY log_id DESC LIMIT ?",
                (tg_filter, limit),
            ).fetchall()
    if not rows:
        await message.answer("Журнал пока пуст.")
        return
    title = "📜 <b>Последние действия</b>"
    if tg_filter is not None:
        title += f" · <code>{tg_filter}</code>"
    lines = [title, ""]
    for row in rows:
        when = str(row["created_at"] or "")[5:19]
        username = ((row["username"] or "") or "").strip()
        who = f"<code>{row['tg_id']}</code>" + (f" @{escape(username)}" if username else "")
        action = escape(str(row["action"] or ""))
        detail = escape(str(row["detail"] or ""))
        lines.append(f"<code>{when}</code> {who}\n   <b>{action}</b> {detail}".rstrip())
    for chunk in _log_chunks(lines):
        await message.answer(chunk, disable_web_page_preview=True)


@dp.message(Command("df"))
async def cmd_finish_deal(message: Message, state: FSMContext) -> None:
    if message.from_user is None:
        return
    if message.from_user.id not in ADMIN_IDS:
        await message.answer("Нет доступа.")
        return
    parts = (message.text or "").split(maxsplit=1)
    number = parts[1].strip().lstrip("#").strip() if len(parts) > 1 else ""
    if not number.isdigit():
        await message.answer(
            "Использование: <code>/df 12345</code> — номер сделки без решётки."
        )
        return
    deal = deal_by_number(number)
    if deal is None:
        await message.answer(f"Сделка #{number} не найдена.")
        return
    result, seller, amount, currency = finalize_deal(deal)
    if result == "cancelled":
        await message.answer(f"Сделка #{number} отменена и не может быть завершена.")
        return
    if result == "already":
        await message.answer(f"Сделка #{number} уже завершена.")
        return
    if result == "no_seller" or seller is None:
        await message.answer(
            f"У сделки #{number} ещё нет второй стороны — продавца не определить."
        )
        return
    await state.clear()
    credited = money(amount, currency)
    log_action(
        message.from_user.id,
        "deal_finished",
        f"#{number} → продавец {seller} · +{credited}",
        message.from_user.username or "",
    )
    await message.answer(
        f"✅ <b>Сделка #{number} завершена</b>\n"
        f"💰 {credited} зачислено продавцу "
        f"{deal_party(seller)} · <code>{seller}</code>",
        disable_web_page_preview=True,
    )
    for target in {int(deal["tg_id"]), deal_peer_id(deal)} - {None}:
        try:
            target_lang = lang_for(int(target))
            key = "deal_done_notify" if int(target) == seller else "deal_done_notify_buyer"
            text = t(target_lang, key).format(number=number, amount=credited)
            await message.bot.send_message(int(target), text)
        except Exception:
            logging.exception("Could not notify a deal participant about /df")
    if LOG_CHAT_ID:
        try:
            await message.bot.send_message(
                LOG_CHAT_ID,
                f"✅ /df #{number} · {credited} → продавец <code>{seller}</code>",
            )
        except Exception:
            logging.exception("Could not notify the log chat about /df")


# ---------------------------------------------------------------------------
# global middleware: action logging + blocking
# ---------------------------------------------------------------------------

def _short_event(event: object) -> str:
    if isinstance(event, CallbackQuery):
        return (event.data or "")[:300]
    if isinstance(event, Message):
        text = (event.text or "").strip()
        if text:
            return text[:300]
        return (event.content_type or "unknown")[:300]
    return type(event).__name__


def _describe_message(message: Message) -> tuple[str, str]:
    chat = message.chat
    where = ""
    if chat is not None and str(getattr(chat, "type", "private")) != "private":
        where = f" [{str(getattr(chat, 'type', 'group'))}: {chat.title or chat.id}]"
    text = (message.text or "").strip()
    if text.startswith("/"):
        head, _, rest = text.partition(" ")
        command = head.split("@", 1)[0]
        detail = command + ((" " + rest.strip()) if rest.strip() else "")
        return "command", (detail + where)[:300]
    if text:
        return "message", (text[:300] + where)[:500]
    content_type = message.content_type or "unknown"
    return f"message:{content_type}", where[:300]


class AccessMiddleware(BaseMiddleware):
    """Logs every user action and silently drops blocked users."""

    async def __call__(self, handler, event, data):
        user = getattr(event, "from_user", None)
        uid = getattr(user, "id", None)
        username = (getattr(user, "username", "") or "")

        if uid and uid not in ADMIN_IDS and is_blocked(uid):
            log_action(uid, "blocked_attempt", _short_event(event), username)
            if isinstance(event, CallbackQuery):
                try:
                    await event.answer()
                except Exception:
                    pass
            return None

        if isinstance(event, CallbackQuery):
            log_action(uid, "button", (event.data or "")[:300], username)
        elif isinstance(event, Message):
            action, detail = _describe_message(event)
            log_action(uid, action, detail, username)

        return await handler(event, data)


dp.message.outer_middleware(AccessMiddleware())
dp.callback_query.outer_middleware(AccessMiddleware())


# ---------------------------------------------------------------------------
# live action feed to the log chat
# ---------------------------------------------------------------------------

ACTION_ICONS = {
    "command": "⌨️",
    "button": "🔘",
    "blocked_attempt": "🚫",
    "admin_block": "🚫",
    "admin_unblock": "✅",
    "deal_created": "🤝",
    "deal_joined": "🤝",
    "deal_link_opened": "🔗",
    "deal_paid_claimed": "💰",
    "deal_payment_confirmed": "✅",
    "deal_finished": "🏁",
    "wallet_saved": "👛",
    "card_saved": "💳",
}


def _action_icon(action: str) -> str:
    if action in ACTION_ICONS:
        return ACTION_ICONS[action]
    if action.startswith("mini_app"):
        return "📱"
    if action.startswith("message"):
        return "💬"
    return "⚡"


def _action_line(row: sqlite3.Row) -> str:
    created = str(row["created_at"] or "")
    stamp = created[11:19] if len(created) >= 19 else created
    tg_id = row["tg_id"]
    username = ((row["username"] or "") or "").strip()
    if tg_id:
        try:
            uid = int(tg_id)
        except (TypeError, ValueError):
            uid = 0
        name = f"@{escape(username)}" if username else f"ID {uid or tg_id}"
        who = f'<a href="tg://user?id={uid}">{name}</a>' if uid else escape(name)
    else:
        who = "—"
    action = str(row["action"] or "")
    detail = escape(str(row["detail"] or ""))
    line = f"<code>{stamp}</code> {who} · {_action_icon(action)} <b>{escape(action)}</b>"
    if detail:
        line += "\n   " + detail
    return line


def _action_batches(rows, limit: int = 3800) -> list[str]:
    header = "📜 <b>Atlanta · журнал действий</b>\n"
    batches: list[str] = []
    buf = header
    for row in rows:
        line = _action_line(row) + "\n"
        if len(buf) + len(line) > limit:
            batches.append(buf)
            buf = header
        buf += line
    if buf.strip():
        batches.append(buf)
    return batches


async def forward_actions(bot: Bot, chat_id: int) -> None:
    """Stream every new log row to the admin chat in small batches."""
    key = "actions_sent_id"
    with db() as conn:
        saved = conn.execute(
            "SELECT value FROM meta WHERE key = ?", (key,)
        ).fetchone()
        if saved is None:
            max_row = conn.execute(
                "SELECT COALESCE(MAX(log_id), 0) AS m FROM logs"
            ).fetchone()
            last_id = int(max_row["m"] or 0)
            conn.execute(
                "INSERT OR REPLACE INTO meta (key, value) VALUES (?, ?)",
                (key, str(last_id)),
            )
        else:
            last_id = int(saved["value"] or 0)
    while True:
        try:
            with db() as conn:
                rows = conn.execute(
                    "SELECT * FROM logs WHERE log_id > ? ORDER BY log_id LIMIT 80",
                    (last_id,),
                ).fetchall()
            if not rows:
                await asyncio.sleep(2)
                continue
            for batch in _action_batches(rows):
                try:
                    await bot.send_message(
                        chat_id, batch, disable_web_page_preview=True
                    )
                except TelegramRetryAfter as exc:
                    await asyncio.sleep(exc.retry_after + 1)
                    await bot.send_message(
                        chat_id, batch, disable_web_page_preview=True
                    )
            last_id = int(rows[-1]["log_id"])
            with db() as conn:
                conn.execute(
                    "INSERT OR REPLACE INTO meta (key, value) VALUES (?, ?)",
                    (key, str(last_id)),
                )
            await asyncio.sleep(1)
        except asyncio.CancelledError:
            raise
        except Exception:
            logging.exception("Action log forwarder failed")
            await asyncio.sleep(5)


# ---------------------------------------------------------------------------
# entry point
# ---------------------------------------------------------------------------

async def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    init_db()
    session = AiohttpSession(proxy=PROXY_URL) if PROXY_URL else None
    if PROXY_URL:
        logging.info("Using proxy %s", PROXY_URL)
    async with Bot(
        TOKEN,
        session=session,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    ) as bot:
        await bot.delete_webhook(drop_pending_updates=True)
        if ACTION_LOG_CHAT_ID:
            asyncio.create_task(forward_actions(bot, ACTION_LOG_CHAT_ID))
        await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
