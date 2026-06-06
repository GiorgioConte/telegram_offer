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

DEFAULT_IMAGE_B64 = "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"


IMAGE_HOSTS = {"img.zbcdn.ovh", "img.imageshack.com", "i.imgur.com", "telegram.me", "t.me"}


def first_url(text):
    match = re.search(r"https?://\S+", text or "")
    return match.group(0) if match else ""


def extract_best_url(text, entities):
    """Estrae la miglior URL:
    1. MessageEntityUrl (URL nudo nel testo, p.es. amzn.to)
    2. MessageEntityTextUrl (link nascosto), saltando image host
    """
    for entity in entities or []:
        if not isinstance(entity, dict):
            continue
        if entity.get("_") == "MessageEntityUrl":
            url = text[entity["offset"]:entity["offset"] + entity["length"]].strip()
            if re.match(r"https?://", url) and not any(host in url for host in IMAGE_HOSTS):
                return url
    for entity in entities or []:
        if not isinstance(entity, dict):
            continue
        if entity.get("_") == "MessageEntityTextUrl":
            url = entity.get("url", "").strip()
            if url and re.match(r"https?://", url) and not any(host in url for host in IMAGE_HOSTS):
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
    if not values:
        match = re.search(r"da\s+(\d+[.,]\d{1,2})\s+a\s+(\d+[.,]\d{1,2})\s*€", text or "")
        if match:
            values = [match.group(2), match.group(1)]
    current_price = values[0] if values else ""
    original_price = values[1] if len(values) > 1 else ""
    promo_pct = ""
    if current_price and original_price:
        try:
            cur = float(current_price.replace(",", "."))
            orig = float(original_price.replace(",", "."))
            if orig > 0:
                promo_pct = str(int(round((1 - cur / orig) * 100)))
        except (ValueError, ZeroDivisionError):
            pass
    if not promo_pct:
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


OFFER_SEPARATORS = [
    re.compile(r"^📣\s", re.MULTILINE),
    re.compile(r"^OFFERTA‼️", re.MULTILINE),
]


def split_multi_offer(text):
    """Divide un messaggio in singole offerte. Restituisce [(offset_inizio, testo), ...]."""
    starts = set()
    for sep in OFFER_SEPARATORS:
        for match in sep.finditer(text):
            starts.add(match.start())
    if len(starts) < 2:
        return [(0, text)]
    sorted_starts = sorted(starts)
    offers = []
    for i, start in enumerate(sorted_starts):
        end = sorted_starts[i + 1] if i + 1 < len(sorted_starts) else len(text)
        offers.append((start, text[start:end].strip()))
    return offers


def entities_in_range(entities, start, end):
    """Filtra le entity il cui offset cade nel range [start, end)."""
    result = []
    for entity in entities or []:
        if not isinstance(entity, dict):
            continue
        off = entity.get("offset", -1)
        if start <= off < end:
            shifted = dict(entity)
            shifted["offset"] = off - start
            result.append(shifted)
    return result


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
        image_base64 = ""
        image_mime = ""
        image_filename = "offer-image.jpg"
        if getattr(message, "photo", None):
            image_base64, image_mime = await download_media_as_base64(client, message)
            image_filename = f"telegram-{message.id}.jpg"
        if not image_base64:
            image_base64 = DEFAULT_IMAGE_B64
            image_mime = "image/png"
            image_filename = "default-offer.png"

        offers = split_multi_offer(text)
        for offset, offer_text in offers:
            sub_entities = entities_in_range(entities, offset, offset + len(offer_text))
            best_url = extract_best_url(offer_text, sub_entities)
            text_url = first_url(offer_text)
            current_price, original_price, promo_pct = extract_prices(offer_text)
            payload = {
                "source": "telegram",
                "source_channel": getattr(chat, "username", None) or getattr(chat, "title", ""),
                "channel_title": getattr(chat, "title", ""),
                "message_id": message.id,
                "date": message.date.isoformat() if message.date else datetime.utcnow().isoformat(),
                "raw_text": offer_text,
                "title": derive_title(offer_text),
                "url": best_url or text_url,
                "canonical_url": best_url or text_url,
                "price": current_price,
                "original_price": original_price,
                "promo_pct": promo_pct,
                "has_image": bool(image_base64),
                "image_base64": image_base64,
                "image_mime": image_mime,
                "image_filename": image_filename,
                "entities": sub_entities,
            }
            post_json(N8N_INGEST_URL, payload, N8N_INGEST_TOKEN)

    await client.start()
    await client.run_until_disconnected()


if __name__ == "__main__":
    asyncio.run(main())
