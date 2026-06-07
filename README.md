# Telegram Offer Memory

Microservizio per n8n che gestisce deduplica offerte con memoria persistente.

## Componenti

- `offer-memory`: API locale per deduplica e memoria.
- `telegram_listener.py`: relay opzionale che legge Telegram e inoltra a n8n.
- `n8n/workflows/telegram_offers_pipeline.json`: workflow da importare in n8n.

## Endpoint

- `GET /health`
- `POST /v1/offers/assess`
- `POST /v1/offers/remember`

## Esempio payload

```json
{
  "source_channel": "deal_channel",
  "message_id": "12345",
  "title": "iPhone 15 128GB a 799€",
  "raw_text": "iPhone 15 128GB a 799€ su Amazon ...",
  "url": "https://...",
  "price": "799"
}
```

## AI deduplica opzionale

Se vuoi una deduplica semantica oltre alle regole, imposta:

- `AI_ENABLED=true`
- `AI_BASE_URL=https://api.openai.com/v1`
- `AI_API_KEY=...`
- `AI_MODEL=gpt-4o-mini`

## Uso con n8n

Flusso consigliato:

1. n8n legge il messaggio Telegram.
2. `HTTP Request` verso `POST /v1/offers/assess`.
3. Se `duplicate = false`, n8n pubblica su WordPress.
4. Dopo il successo su WordPress, `HTTP Request` verso `POST /v1/offers/remember`.

La memoria non va tenuta in RAM sul server n8n: qui è persistita su SQLite, quindi sopravvive ai restart del container.

## Flusso Completo

```text
Telegram -> webhook n8n -> Normalize -> Assess Duplicate -> Is New? -> Publish WordPress -> Remember Offer
```

### Nodo per nodo

1. `Webhook Trigger`
   - riceve i messaggi dal relay Telegram
2. `Normalize`
   - uniforma `title`, `raw_text`, `url`, `source_channel`, `message_id`
3. `Validate Offer`
   - scarta i payload che non hanno alcun contenuto utile oltre al fingerprint
4. `Assess Duplicate`
   - chiama `http://offer-memory:8080/v1/offers/assess`
5. `Is New?`
   - se `duplicate = true`, termina
   - se `duplicate = false`, continua
6. `Publish WordPress`
   - crea il post su WordPress via REST API
7. `Remember Offer`
   - salva fingerprint e payload in SQLite
8. `Respond Success` / `Respond Duplicate`
   - risposta finale al webhook

### Regola di scarto

Se il messaggio contiene solo fingerprint e nessun `title`, `raw_text`, `url` o `image_url`, il workflow lo scarta subito e non passa alla deduplica.

### Categorizzazione automatica

Il nodo `Prepare Publish Payload` assegna automaticamente le categorie WordPress in base a keyword trovate in `title` e `raw_text`:

| Categoria | Keyword |
|-----------|---------|
| Computers (41) | computer, pc, notebook, laptop, ssd, ram, monitor... |
| Tech (47) | smartphone, tablet, iphone, airpods, wifi, alexa... |
| Games (42) | playstation, xbox, nintendo, gaming, steam... |
| House (45) | casa, cucina, arredamento, elettrodomestico... |
| Health and Beauty (43) | cosmetico, profumo, crema, capelli, shampoo... |
| Auto (38) | auto, macchina, gomme, pneumatici... |
| Children (40) | bambino, giocattolo, pannolini, baby... |
| Holidays (44) | natale, pasqua, halloween, feste... |
| e altre... | |

Se nessuna keyword matcha, assegna `Uncategorized` (ID 1). È possibile estendere il mapping editando la variabile `catMap` nel nodo.

### Nota sul ramo immagine

Il relay Telegram non passa un URL immagine stabile. Invia invece `image_base64`, `image_mime` e `image_filename`; il workflow converte il base64 in binario prima dell'upload WordPress.

### Payload Rehub consigliato

Il nodo `Prepare Publish Payload` produce un oggetto con meta keys Rehub corrette:

```json
{
  "title": "iPhone 15 128GB a 799€",
  "content": "<p>Testo completo dell'offerta...</p>",
  "excerpt": "iPhone 15 128GB a 799€",
  "status": "publish",
  "featured_media": 123,
  "categories": [],
  "tags": [],
  "dealstore": [],
  "offerexpiration": [],
  "meta": {
    "telegram_source_channel": "best_deals_it",
    "telegram_message_id": "987654",
    "offer_fingerprint": "hash",
    "offer_url": "https://example.com/deal",
    "offer_price": "799",
    "offer_original_price": "999",
    "rehub_offer_product_url": "https://example.com/deal",
    "rehub_offer_product_price": "799",
    "rehub_offer_product_price_old": "999",
    "rehub_offer_btn_text": "Vai all'offerta",
    "rehub_offer_discount": "-20%",
    "rehub_offer_product_desc": "Descrizione breve...",
    "rehub_offer_disclaimer": "Prezzo e disponibilità possono variare."
  }
}
```

Se non c'è immagine, `featured_media` deve essere assente o `0`.

### Requisito: snippet functions.php

Rehub di default **non espone** le meta keys `rehub_offer_product_*` via REST API.
Per abilitarle, aggiungi al `functions.php` del tema il codice in
[wp-functions-snippet.php](wp-functions-snippet.php).

## Immagine in Evidenza

Se il messaggio Telegram contiene un'immagine, il flusso corretto è:

1. scaricare il file immagine dal relay o dal nodo Telegram
2. fare `POST /wp-json/wp/v2/media` per caricarlo su WordPress
3. recuperare l'`id` del media caricato
4. fare `POST /wp-json/wp/v2/posts` con `featured_media: <id>`

### Payload post con immagine

```json
{
  "title": "Titolo offerta",
  "content": "<p>Testo offerta</p>",
  "status": "publish",
  "featured_media": 123,
  "meta": {
    "telegram_source_channel": "canale",
    "telegram_message_id": "123",
    "offer_fingerprint": "hash",
    "offer_url": "https://...",
    "rehub_offer_product_url": "https://...",
    "rehub_offer_product_price": "19.99",
    "rehub_offer_product_price_old": "39.99",
    "rehub_offer_btn_text": "Vai all'offerta",
    "rehub_offer_discount": "-50%",
    "rehub_offer_product_desc": "Descrizione...",
    "rehub_offer_disclaimer": "Prezzo e disponibilità possono variare."
  }
}
```

### Nota pratica

- se il messaggio ha più media, usa il primo
- se hai solo URL immagine, devi prima scaricarla oppure passare il binario a WordPress
- **Non impostare `Content-Disposition` manualmente** in `headerParameters` del nodo HTTP Request: n8n imposta automaticamente l'header dal `fileName` del binary data. Le espressioni JS/`{{ }}` non vengono valutate in `headerParameters`.

## Debug

### Check container

```bash
docker ps
docker logs -f offer-memory
docker logs -f offer-telegram-listener
```

### Check memoria

```bash
curl http://127.0.0.1:8080/health
```

### Test deduplica

```bash
curl -X POST http://127.0.0.1:8080/v1/offers/assess \
  -H 'Content-Type: application/json' \
  -d '{"title":"Test offerta","raw_text":"Test offerta a 10€","url":"https://example.com","source_channel":"test","message_id":"1"}'
```

### Test remember

```bash
curl -X POST http://127.0.0.1:8080/v1/offers/remember \
  -H 'Content-Type: application/json' \
  -d '{"title":"Test offerta","raw_text":"Test offerta a 10€","url":"https://example.com","source_channel":"test","message_id":"1"}'
```

### Test WordPress API

```bash
curl -X POST https://logiogio.click/wp-json/wp/v2/posts \
  -H 'Content-Type: application/json' \
  -H 'Authorization: Bearer $WP_JWT_TOKEN' \
  -d '{"title":"Test","content":"Hello","status":"draft"}'
```

### Errori comuni

- `401 Unauthorized` su WordPress: token JWT errato o scaduto
- `404 not found` su webhook n8n: workflow non attivo o path errato
- `duplicate = true` sempre: fingerprint troppo aggressivo o payload incompleto
- `offer-memory` non raggiungibile: rete Docker sbagliata o nome container errato
- `TELEGRAM_SESSION` invalida: rigenerare sessione con Telethon
- `N8N_BLOCK_ENV_ACCESS_IN_NODE`: n8n impedisce l'uso di `$env` nei nodi, quindi usa URL statici nel workflow oppure chiedi all'amministratore di rimuovere il blocco
- URL offerta troncato (`ps://...` invece di `https://...`): il listener ora valida che l'URL inizi con `http`, e il nodo Normalize in n8n sanifica l'URL con regex

## Configurazione n8n per JWT

Per autenticare WordPress via JWT senza mettere il token nel workflow:

1. In n8n vai su `Credentials`.
2. Crea una nuova credenziale di tipo `HTTP Header Auth`.
3. Imposta:
   - `Name`: `Authorization`
   - `Value`: `Bearer <TOKEN_JWT>`
4. Assegna questa credenziale ai nodi `Upload Featured Image` e `Publish WordPress`.

Se l'interfaccia del nodo non mostra la credenziale, usa la sezione `Authentication` del nodo e seleziona la credenziale HTTP Header appena creata.

### Cosa incollare in n8n

Credenziale `HTTP Header Auth`:

```text
Name: Authorization
Value: Bearer eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9....
```

Nel nodo `Publish WordPress` e `Upload Featured Image` lascia:

```text
Authentication: Generic Credential Type
Generic Auth Type: HTTP Header Auth
```

Poi seleziona la credenziale che hai creato.

Nel nodo `Upload Featured Image` devi anche abilitare:

```text
Send Binary Data: ON
Binary Property Name: data
```

e nel nodo `Prepare Publish Payload` devi passare il JSON generato dal `Code` node, non il payload del webhook grezzo.

### Test veloce

Se vuoi verificare che la credenziale funzioni, usa un nodo HTTP Request verso:

```text
GET https://logiogio.click/wp-json/wp/v2/users/me
```

con header `Authorization: Bearer <TOKEN_JWT>`.

## Avvio

```bash
python3 app.py
```

### Relay Telegram opzionale

```bash
python3 telegram_listener.py
```

Env richieste:

- `TELEGRAM_API_ID`
- `TELEGRAM_API_HASH`
- `TELEGRAM_SESSION`
- `TELEGRAM_CHANNELS`
- `N8N_INGEST_URL`
