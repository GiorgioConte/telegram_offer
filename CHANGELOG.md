# Changelog

## 2026-06-06

### Added
- PHP snippet `wp-functions-snippet.php`: registra tutte le meta keys Rehub (`rehub_offer_product_*`) e custom per REST API WordPress.
- CHANGELOG.md
- **Categorizzazione automatica**: mapping keyword → categorie WordPress (19 categorie: Tech, Casa, Giochi, Auto, Salute, Viaggi, ecc.). Fallback a "Uncategorized" (ID 1).

### Fixed
- Meta Rehub ora salvate correttamente via REST API (Rehub v19.9.9.7 non esponeva i campi).
- `Prepare Publish Payload`: meta keys corrette Rehub (`rehub_offer_product_url`, `rehub_offer_product_price`, `rehub_offer_product_price_old`, `rehub_offer_btn_text`, `rehub_offer_discount`, `rehub_offer_product_desc`, `rehub_offer_disclaimer`).
- `content` in formato HTML (`<p>` tags) invece di testo grezzo.
- Discount badge da `promo_pct`, disclaimer, fonte canale in fondo al contenuto.
- **URL offerta troncato** (`ps://...` invece di `https://...`): `extract_best_url` ora valida `https?://`, `Normalize` sanifica con regex defense-in-depth.
- **Default image non funzionante**: rimosso `=` iniziale in `Content-Disposition` header di `Upload Featured Image`.

### Fixed
- **Upload immagine bloccato** "Non hai i permessi per caricare questo tipo di file": rimosso `Content-Disposition` manuale da `headerParameters` del nodo `Upload Featured Image`. n8n imposta automaticamente l'header dal `fileName` del binary data. L'espressione JS/moustache non veniva valutata in `headerParameters`.

### Changed
- Listener v1.0.4: fix `extract_best_url` con validazione scheme.
- Immagine Docker `gioconte/offer-telegram-listener:latest` → v1.0.4.
- README.md: payload esempio aggiornato, sezione categorizzazione aggiunta.
