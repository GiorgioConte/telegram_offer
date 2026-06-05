import asyncio
import os
from telethon import TelegramClient
from telethon.sessions import StringSession


API_ID = int(os.getenv("TELEGRAM_API_ID", "0"))
API_HASH = os.getenv("TELEGRAM_API_HASH", "")
PHONE = os.getenv("TELEGRAM_PHONE", "")


async def main():
    if not API_ID or not API_HASH:
        raise SystemExit("Missing TELEGRAM_API_ID / TELEGRAM_API_HASH")

    client = TelegramClient("telegram_session", API_ID, API_HASH)
    await client.start(phone=PHONE or None)
    session = StringSession.save(client.session)
    print(session)
    with open("telegram_session.txt", "w", encoding="utf-8") as fh:
        fh.write(session)
        fh.write("\n")
    await client.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
