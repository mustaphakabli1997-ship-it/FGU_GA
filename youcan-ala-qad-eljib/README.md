# على قد الجيب — YouCan

- `src/` + `build.py` → `sections.json`, the homepage sections for the YouCan page builder. `preview.html` is a local mock with sample cards.
- Draft page in YouCan: slug `home-2026`, now the live homepage. The previous homepage is the page `accueil`, untouched.
- `theme-new.json`: blue identity for the classic theme (product page, checkout, header, footer). Applied.
- `theme-backup.json`: previous values of the same keys, to roll back.
- YouCan adds each section id as a class on its `<section>`; never reuse a section id as an inner class (see `src/hero.css`).
