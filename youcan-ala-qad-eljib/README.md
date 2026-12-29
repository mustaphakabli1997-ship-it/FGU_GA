# على قد الجيب — YouCan

- `src/` + `build.py` → `sections.json`, the homepage sections for the YouCan page builder. `preview.html` is a local mock with sample cards.
- Draft page in YouCan: slug `home-2026`, now the live homepage. The previous homepage is the page `accueil`, untouched.
- `product-sections.json` (from the same `build.py`): product page template with the real YouCan order form. Saved hidden in YouCan as `product-template`; copy it per product and change the product in the `aq-item` block and in its description block.
- Font: IBM Plex Sans Arabic, in the sections and in the classic theme.
- Native `/products/<slug>` pages only take colours, fonts and settings from the classic theme.
- Test with a normal browser User-Agent: YouCan can serve old cached pages to bots.
- `theme-new.json`: blue identity for the classic theme (product page, checkout, header, footer). Applied.
- `theme-backup.json`: previous values of the same keys, to roll back.
- YouCan adds each section id as a class on its `<section>`; never reuse a section id as an inner class (see `src/hero.css`).
