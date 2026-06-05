# Telegram Offer Pipeline Configuration

## Obiettivo

Leggere offerte da canali Telegram, deduplicarle con memoria persistente e pubblicarle su WordPress via API.

## Componenti

- `gioconte/offer-memory:1.0.0`
- `gioconte/offer-telegram-listener:1.0.0`
- n8n su `https://n8n.srv1717567.hstgr.cloud/`
- WordPress su `https://logiogio.click`

## 1. Telegram API

Serve creare le credenziali Telegram per `telethon`.

### Passi

1. Vai su `https://my.telegram.org`.
2. Accedi con il tuo account Telegram.
3. Apri `API development tools`.
4. Crea una nuova app.
5. Recupera:
   - `TELEGRAM_API_ID`
   - `TELEGRAM_API_HASH`
6. Genera una sessione stringa `TELEGRAM_SESSION` usando Telethon sul tuo PC/VPS.

### Variabili listener

```env
TELEGRAM_API_ID=123456
TELEGRAM_API_HASH=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
TELEGRAM_SESSION=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
TELEGRAM_CHANNELS=canale1,canale2,canale3
N8N_INGEST_URL=https://n8n.srv1717567.hstgr.cloud/webhook/telegram-offers
N8N_INGEST_TOKEN=una_chiave_lunga_a_caso
```

## 2. n8n

### Webhook di ingestione

- Endpoint: `POST /webhook/telegram-offers`
- URL completo: `https://n8n.srv1717567.hstgr.cloud/webhook/telegram-offers`

### Flusso consigliato

1. Webhook riceve il messaggio dal listener Telegram.
2. Nodo `Code` normalizza il payload.
3. `HTTP Request` verso `offer-memory` per `POST /v1/offers/assess`.
4. Se `duplicate = false`, pubblica su WordPress.
5. Dopo il successo su WordPress, `HTTP Request` verso `POST /v1/offers/remember`.

### URL interni n8n

Se n8n e `offer-memory` stanno sulla stessa rete Docker:

```text
http://offer-memory:8080/v1/offers/assess
http://offer-memory:8080/v1/offers/remember
```

## 3. offer-memory

### Immagine

```text
gioconte/offer-memory:1.0.0
```

### Env

```env
HOST=0.0.0.0
PORT=8080
DB_PATH=/app/data/offers.sqlite3
AI_ENABLED=false
```

### Note Hostinger

- esporre porta `8080`
- montare un volume persistente su `/app/data`
- connettere il container alla rete di n8n se possibile

## 4. offer-telegram-listener

### Immagine

```text
gioconte/offer-telegram-listener:1.0.0
```

### Env

```env
TELEGRAM_API_ID=...
TELEGRAM_API_HASH=...
TELEGRAM_SESSION=...
TELEGRAM_CHANNELS=canale1,canale2
N8N_INGEST_URL=https://n8n.srv1717567.hstgr.cloud/webhook/telegram-offers
N8N_INGEST_TOKEN=...
```

La `TELEGRAM_SESSION` va incollata esattamente così come generata e non va committata.

### Note

- nessuna porta da esporre
- serve solo connettività uscente verso n8n

## 5. WordPress

### Sito

```text
https://logiogio.click
```

### Endpoint REST

```text
https://logiogio.click/wp-json/wp/v2/posts
```

### Autenticazione

Hai indicato JWT.

- se JWT è già attivo sul sito, usa `Authorization: Bearer <TOKEN>`
- se non è davvero attivo, la soluzione nativa senza plugin è `Application Passwords`

### Payload base post

```json
{
  "title": "Titolo offerta",
  "content": "Testo completo dell'offerta",
  "status": "publish"
}
```

### Payload con meta

```json
{
  "title": "Titolo offerta",
  "content": "Testo completo dell'offerta",
  "status": "publish",
  "meta": {
    "telegram_source_channel": "canale",
    "telegram_message_id": "123",
    "offer_fingerprint": "hash",
    "offer_url": "https://...",
    "offer_price": "799",
    "offer_original_price": "999"
  }
}
```

### Immagine in evidenza

1. `POST /wp-json/wp/v2/media`
2. leggi l'`id` della media caricata
3. invia `featured_media` nel post

## 6. Rehub

Campi utili da salvare:

- titolo
- contenuto
- prezzo corrente
- prezzo originale
- URL offerta
- fonte Telegram
- fingerprint deduplica
- immagine in evidenza

Se vuoi usare campi meta custom via REST, i meta devono essere registrati lato WordPress con `show_in_rest => true`.

## 7. Sicurezza

- ruota eventuali credenziali che hai condiviso in chat
- usa token lunghi e separati per n8n e WordPress
- non esporre `offer-memory` pubblicamente se non serve

## 8. Verifica rapida

```bash
curl https://n8n.srv1717567.hstgr.cloud/
curl https://logiogio.click/wp-json/wp/v2/posts
```

```bash
curl http://127.0.0.1:8080/health
```
