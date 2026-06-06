# Changelog

## 2026-06-06

### Added
- PHP snippet `wp-functions-snippet.php`: registra tutte le meta keys Rehub (`rehub_offer_product_*`) e custom (`telegram_source_channel`, `offer_fingerprint`, ecc.) per REST API WordPress.
- CHANGELOG.md

### Fixed
- Meta Rehub ora vengono salvate correttamente via REST API (bloccato su Rehub v19.9.9.7 che non esponeva i campi).
- `Prepare Publish Payload` workflow n8n: meta keys corrette (`rehub_offer_product_url`, `rehub_offer_product_price`, `rehub_offer_product_price_old`, `rehub_offer_btn_text`, `rehub_offer_discount`, `rehub_offer_product_desc`, `rehub_offer_disclaimer`).
- `content` ora in formato HTML (`<p>` tags) invece di testo grezzo.
- Discount badge calcolato da `promo_pct`.
- Disclaimer incluso nel payload.

### Changed
- Immagine Docker `gioconte/offer-telegram-listener` tag `:latest` ora punta a v1.0.3 (pushata su Docker Hub).
- README.md: aggiornato payload esempio con meta keys corrette.

### Fixed
- URL offerta troncato (`ps://...` invece di `https://...`): `extract_best_url` ora valida che l'URL inizi con `http`, `Normalize` sanifica con regex come defense-in-depth.
- `rehub_offer_product_url` ora contiene URL pulito (senza `\n` o emoji in coda).
- Canale sorgente (`@canale`) aggiunto in fondo al contenuto HTML.
- Listener v1.0.4: fix `extract_best_url` con validazione scheme.
