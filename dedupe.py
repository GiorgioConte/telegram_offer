import hashlib
import json
import os
import re
import urllib.request
from difflib import SequenceMatcher


STOPWORDS = {
    "il", "lo", "la", "i", "gli", "le", "di", "da", "a", "in", "su", "con",
    "per", "tra", "fra", "un", "uno", "una", "e", "ed", "o", "ai", "agli",
    "alle", "del", "della", "dei", "degli", "delle", "al", "allo", "alla",
}


def normalize_text(value):
    value = (value or "").lower().strip()
    value = re.sub(r"https?://\S+", " ", value)
    value = re.sub(r"[^a-z0-9€$£\s.,/-]", " ", value)
    value = re.sub(r"\s+", " ", value)
    return value.strip()


def normalize_offer(payload):
    raw_text = payload.get("raw_text") or payload.get("text") or ""
    title = payload.get("title") or ""
    url = payload.get("url") or payload.get("link") or ""
    source_channel = payload.get("source_channel") or payload.get("channel") or ""
    message_id = str(payload.get("message_id") or payload.get("telegram_message_id") or "")
    price = str(payload.get("price") or payload.get("current_price") or "")
    original_price = str(payload.get("original_price") or "")

    normalized_title = normalize_text(title)
    normalized_text = normalize_text(raw_text)
    normalized_url = normalize_text(url)

    fingerprint_source = "|".join([
        normalized_title,
        normalized_url,
        price,
        original_price,
        normalized_text[:500],
    ])
    fingerprint = hashlib.sha256(fingerprint_source.encode("utf-8")).hexdigest()

    return {
        "source_channel": source_channel,
        "message_id": message_id,
        "title": title,
        "raw_text": raw_text,
        "url": url,
        "price": price,
        "original_price": original_price,
        "normalized_title": normalized_title,
        "normalized_text": normalized_text,
        "normalized_url": normalized_url,
        "fingerprint": fingerprint,
    }


def lexical_similarity(a, b):
    return SequenceMatcher(None, a, b).ratio()


def jaccard_similarity(a, b):
    ta = {t for t in re.split(r"\s+", a) if t and t not in STOPWORDS}
    tb = {t for t in re.split(r"\s+", b) if t and t not in STOPWORDS}
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / len(ta | tb)


def ai_duplicate_assessment(current_offer, candidates):
    if not os.getenv("AI_ENABLED", "false").lower() == "true":
        return None

    base_url = os.getenv("AI_BASE_URL", "").rstrip("/")
    api_key = os.getenv("AI_API_KEY", "")
    model = os.getenv("AI_MODEL", "gpt-4o-mini")
    if not base_url or not api_key:
        return None

    prompt = {
        "current_offer": current_offer,
        "candidates": candidates,
        "task": "Decidi se l'offerta corrente è duplicata di una delle candidate. Rispondi solo JSON con chiavi duplicate(boolean), matched_id(string|null), confidence(number 0..1), reason(string).",
    }

    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": "Sei un motore di deduplica offerte. Rispondi solo con JSON valido."},
            {"role": "user", "content": json.dumps(prompt, ensure_ascii=False)},
        ],
        "temperature": 0,
    }

    req = urllib.request.Request(
        f"{base_url}/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        content = data["choices"][0]["message"]["content"]
        return json.loads(content)
    except Exception:
        return None


def assess_offer(storage, offer):
    exact_match = storage.find_by_fingerprint(offer["fingerprint"])
    if exact_match:
        return {
            "duplicate": True,
            "confidence": 1.0,
            "match": exact_match,
            "source": "fingerprint",
            "normalized": offer,
        }

    candidates = storage.find_candidates(
        offer["fingerprint"],
        offer["normalized_title"],
        offer["normalized_text"],
        offer["normalized_url"],
    )

    best = None
    best_score = 0.0
    for candidate in candidates:
        score_title = lexical_similarity(offer["normalized_title"], candidate["normalized_title"])
        score_text = jaccard_similarity(offer["normalized_text"], candidate["normalized_text"])
        score_url = 1.0 if offer["normalized_url"] and offer["normalized_url"] == candidate["normalized_url"] else 0.0
        score = (score_title * 0.45) + (score_text * 0.4) + (score_url * 0.15)
        if score > best_score:
            best_score = score
            best = candidate

    if best and best_score >= 0.92:
        return {
            "duplicate": True,
            "confidence": round(best_score, 3),
            "match": best,
            "source": "deterministic",
            "normalized": offer,
        }

    ai_result = None
    if candidates and 0.68 <= best_score < 0.92:
        ai_result = ai_duplicate_assessment(
            offer,
            candidates[:5],
        )

    if ai_result:
        return {
            "duplicate": bool(ai_result.get("duplicate")),
            "confidence": float(ai_result.get("confidence", best_score)),
            "match": next((c for c in candidates if str(c["id"]) == str(ai_result.get("matched_id"))), best),
            "reason": ai_result.get("reason", "ai_assessment"),
            "source": "ai",
            "normalized": offer,
        }

    return {
        "duplicate": False,
        "confidence": round(best_score, 3),
        "match": best,
        "source": "heuristic",
        "normalized": offer,
    }
