import os
import sqlite3
from datetime import datetime, timezone


def now_iso():
    return datetime.now(timezone.utc).isoformat()


class Storage:
    def __init__(self, db_path):
        self.db_path = db_path
        directory = os.path.dirname(db_path)
        if directory:
            os.makedirs(directory, exist_ok=True)

    def conn(self):
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA journal_mode=WAL")
        return connection

    def migrate(self):
        with self.conn() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS offers (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    fingerprint TEXT NOT NULL UNIQUE,
                    source_channel TEXT,
                    message_id TEXT,
                    title TEXT,
                    raw_text TEXT,
                    url TEXT,
                    price TEXT,
                    original_price TEXT,
                    normalized_title TEXT,
                    normalized_text TEXT,
                    normalized_url TEXT,
                    payload_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS dedupe_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    fingerprint TEXT NOT NULL,
                    status TEXT NOT NULL,
                    matched_offer_id INTEGER,
                    score REAL,
                    reason TEXT,
                    payload_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )

    def find_candidates(self, fingerprint, title, text, url, limit=20):
        with self.conn() as conn:
            rows = conn.execute(
                """
                SELECT id, fingerprint, source_channel, message_id, title, raw_text, url, price, original_price,
                       normalized_title, normalized_text, normalized_url, created_at
                FROM offers
                ORDER BY id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
            return [dict(row) for row in rows]

    def find_by_fingerprint(self, fingerprint):
        with self.conn() as conn:
            row = conn.execute(
                """
                SELECT id, fingerprint, source_channel, message_id, title, raw_text, url, price, original_price,
                       normalized_title, normalized_text, normalized_url, created_at
                FROM offers
                WHERE fingerprint = ?
                LIMIT 1
                """,
                (fingerprint,),
            ).fetchone()
            return dict(row) if row else None

    def remember_offer(self, offer, original_payload):
        payload_json = original_payload.copy()
        payload_json.update(offer)
        payload_serialized = __import__("json").dumps(payload_json, ensure_ascii=False)
        with self.conn() as conn:
            conn.execute(
                """
                INSERT OR IGNORE INTO offers (
                    fingerprint, source_channel, message_id, title, raw_text, url,
                    price, original_price, normalized_title, normalized_text, normalized_url,
                    payload_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    offer["fingerprint"],
                    offer["source_channel"],
                    offer["message_id"],
                    offer["title"],
                    offer["raw_text"],
                    offer["url"],
                    offer["price"],
                    offer["original_price"],
                    offer["normalized_title"],
                    offer["normalized_text"],
                    offer["normalized_url"],
                    payload_serialized,
                    now_iso(),
                ),
            )
            row = conn.execute(
                "SELECT id FROM offers WHERE fingerprint = ? LIMIT 1",
                (offer["fingerprint"],),
            ).fetchone()
            offer_id = row["id"] if row else None
            conn.execute(
                """
                INSERT INTO dedupe_events (
                    fingerprint, status, matched_offer_id, score, reason, payload_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    offer["fingerprint"],
                    "stored",
                    offer_id,
                    1.0,
                    "accepted",
                    payload_serialized,
                    now_iso(),
                ),
            )
            return {"ok": True, "offer_id": offer_id, "fingerprint": offer["fingerprint"]}
