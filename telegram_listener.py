import asyncio
import base64
import json
import os
import re
import urllib.request
import urllib.error
from datetime import datetime
from pathlib import Path

from telethon import TelegramClient, events
from telethon.sessions import StringSession


API_ID = int(os.getenv("TELEGRAM_API_ID", "0"))
API_HASH = os.getenv("TELEGRAM_API_HASH", "")
SESSION = os.getenv("TELEGRAM_SESSION", "")
SESSION_FILE = os.getenv("TELEGRAM_SESSION_FILE", "")
CHANNELS = [c.strip() for c in os.getenv("TELEGRAM_CHANNELS", "").split(",") if c.strip()]
N8N_INGEST_URL = os.getenv("N8N_INGEST_URL", "")
N8N_INGEST_TOKEN = os.getenv("N8N_INGEST_TOKEN", "")


def first_url(text):
    match = re.search(r"https?://\S+", text or "")
    return match.group(0) if match else ""


def extract_entity_url(entities):
    for entity in entities or []:
        url = entity.get("url") if isinstance(entity, dict) else None
        if url:
            return url
    return ""


def derive_title(text):
    lines = [line.strip() for line in (text or "").splitlines() if line.strip()]
    if not lines:
        return ""

    generic = re.compile(r"\b(sconto|offerta|promo|risparmi|adv|deal)\b", re.IGNORECASE)
    first = re.sub(r"^[^\wÀ-ÿ]+", "", lines[0]).strip()
    if first and not generic.search(first) and not re.search(r"\d+\s*%", first):
        return first[:180]

    for line in lines[1:]:
        cleaned = re.sub(r"^[^\wÀ-ÿ]+", "", line).strip()
        if cleaned and not generic.search(cleaned):
            return cleaned[:180]

    return first[:180] if first else lines[0][:180]


def extract_prices(text):
    values = re.findall(r"(\d+[.,]\d{1,2})\s*€", text or "")
    current_price = values[0] if values else ""
    original_price = values[1] if len(values) > 1 else ""
    promo_match = re.search(r"(\d+)\s*%\s*di\s*sconto", text or "", re.IGNORECASE)
    promo_pct = promo_match.group(1) if promo_match else ""
    return current_price, original_price, promo_pct


async def download_media_as_base64(client, message):
    try:
        data = await client.download_media(message, file=bytes)
        if not data:
            return "", ""
        mime = getattr(getattr(message, "file", None), "mime_type", "") or "image/jpeg"
        encoded = base64.b64encode(data).decode("ascii")
        return encoded, mime
    except Exception:
        return "", ""


def post_json(url, payload, token=""):
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    if token:
        headers["X-Ingest-Token"] = token
    req = urllib.request.Request(url, data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return resp.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        err_body = exc.read().decode("utf-8", errors="replace") if exc.fp else ""
        print(f"n8n ingest failed: HTTP {exc.code} {exc.reason} {err_body}")
        return None
    except Exception as exc:
        print(f"n8n ingest failed: {exc}")
        return None


def load_session():
    if SESSION:
        return SESSION.strip()
    if SESSION_FILE:
        path = Path(SESSION_FILE)
        if path.exists():
            return path.read_text(encoding="utf-8").strip()
    return ""


async def main():
    session = load_session()
    if not API_ID or not API_HASH or not session:
        raise SystemExit("Missing TELEGRAM_API_ID / TELEGRAM_API_HASH / TELEGRAM_SESSION or TELEGRAM_SESSION_FILE")
    if not CHANNELS:
        raise SystemExit("Missing TELEGRAM_CHANNELS")
    if not N8N_INGEST_URL:
        raise SystemExit("Missing N8N_INGEST_URL")

    client = TelegramClient(StringSession(session), API_ID, API_HASH)

    @client.on(events.NewMessage(chats=CHANNELS))
    async def handler(event):
        message = event.message
        chat = await event.get_chat()
        text = message.message or ""
        entities = [entity.to_dict() for entity in (message.entities or [])]
        entity_url = extract_entity_url(entities)
        text_url = first_url(text)
        current_price, original_price, promo_pct = extract_prices(text)
        image_base64 = ""
        image_mime = ""
        image_filename = "offer-image.jpg"
        if getattr(message, "photo", None):
            image_base64, image_mime = await download_media_as_base64(client, message)
            image_filename = f"telegram-{message.id}.jpg"
        payload = {
            "source": "telegram",
            "source_channel": getattr(chat, "username", None) or getattr(chat, "title", ""),
            "channel_title": getattr(chat, "title", ""),
            "message_id": message.id,
            "date": message.date.isoformat() if message.date else datetime.utcnow().isoformat(),
            "raw_text": text,
            "title": derive_title(text),
            "url": entity_url or text_url,
            "canonical_url": entity_url or text_url,
            "price": current_price,
            "original_price": original_price,
            "promo_pct": promo_pct,
            "has_image": bool(image_base64),
            "image_base64": image_base64,
            "image_mime": image_mime,
            "image_filename": image_filename,
            "entities": entities,
        }
        post_json(N8N_INGEST_URL, payload, N8N_INGEST_TOKEN)

    await client.start()
    await client.run_until_disconnected()


if __name__ == "__main__":
    asyncio.run(main())
