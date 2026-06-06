import asyncio
import json
import os
from pathlib import Path

from telethon import TelegramClient
from telethon.sessions import StringSession


API_ID = int(os.getenv("TELEGRAM_API_ID", "0"))
API_HASH = os.getenv("TELEGRAM_API_HASH", "")
SESSION = os.getenv("TELEGRAM_SESSION", "")
SESSION_FILE = os.getenv("TELEGRAM_SESSION_FILE", "")
CHANNELS = [c.strip() for c in os.getenv("TELEGRAM_CHANNELS", "").split(",") if c.strip()]
LIMIT = int(os.getenv("DEBUG_LIMIT", "5"))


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
        raise SystemExit("Missing TELEGRAM_API_ID / TELEGRAM_API_HASH / TELEGRAM_SESSION")
    if not CHANNELS:
        raise SystemExit("Missing TELEGRAM_CHANNELS")

    client = TelegramClient(StringSession(session), API_ID, API_HASH)
    await client.start()

    for channel in CHANNELS:
        print(f"\n=== {channel} ===")
        try:
            entity = await client.get_entity(channel)
            messages = await client.get_messages(entity, limit=LIMIT)
            for msg in messages:
                text = msg.message or ""
                entities = [e.to_dict() for e in (msg.entities or [])]
                entry = {
                    "id": msg.id,
                    "date": msg.date.isoformat() if msg.date else None,
                    "text": text,
                    "has_photo": bool(msg.photo),
                    "entities": entities,
                }
                print(json.dumps(entry, ensure_ascii=False, indent=2))
        except Exception as exc:
            print(f"  ERROR: {exc}")

    await client.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
