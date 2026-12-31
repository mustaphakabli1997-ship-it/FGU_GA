# على قد الجيب — YouCan storefront

Everything on the store that is ours, as source. YouCan stays the engine: products, prices, options, the order form, cash on delivery and shipping are its own blocks and pages; nothing here replaces them and there is no script of ours.

## What is live

| On the store | Source | Sent with |
| --- | --- | --- |
| Homepage, page `home-2026` | `home.json` | page builder |
| Product landing page `/pages/rgb-lamp` | `item.json` | page builder |
| Header, footer and colours of YouCan's own pages (product, category, search, cart, thank-you, text pages) | `theme.py` → `theme-new.json` | classic theme |
| Six short text pages and the lamp's description, same words as before | `pages.py` → `pages-new.json` | pages, product |
| Name of the delivery zone, shown on the thank-you page: «سعر التوصيل نؤكده معك بالهاتف» | none, set in YouCan | shipping zones |

## Build

```bash
python3 build.py
```

Writes `home.json` and `item.json` from `src/`. `theme.py` and `pages.py` write their own files.

To work on the pages before publishing: `python3 build.py --slots home` (or `item`) prints the skeleton of a page. Preview it in YouCan, save the page as `DIR/s-home.html` (`s-item.html`), then `python3 build.py --dev DIR` writes `dev-home.html` and `dev-item.html`: our blocks inside YouCan's real markup.

## How the pages are made

- Our own blocks are `html-editor` sections (`aq-top`, `aq-hero`, `aq-look`, …): `src/<name>.html` + `src/<name>.css`. The `CSS` map in `build.py` says which css file goes with which block.
- YouCan's own blocks (gallery, title, price, options, order form, buttons, image comparison) are only styled, from `aq-top`: `gallery`, `shop` (homepage card and grid), `item` (product page and order form), `buy` (the bar).
- A section's `css-content` is printed after `#<section id> `, so the first rule of `aq-top` has no selector: it styles the section itself. Every later rule is page-wide.
- YouCan adds each section id as a class on its element: never reuse a section id as an inner class.
- The product grid on the homepage shows by itself once the category الإكسسوارات holds two products or more.
- Options (colour, size…) appear at the top of the order card as soon as the product has them. Use the button or colour type; the dropdown type starts empty and the price only follows once something is chosen.
- `aq-look`, `aq-more` and the hero talk about the lamp: write them again for another product.
- `{{LAND}}` in a css file means a phone held sideways (600 to 999px wide, at most 500px high); `build.py` replaces it. Each css file ends with its own sideways block.
- The film at the top of the homepage: the photos and the words are `position:fixed` layers, and each scene (`.aq-sc`, `clip-path:inset(0)`) is a window onto them. The scenes scroll, the words hold still, so there is time to read them. With reduced motion they are plain full-screen pictures.
- Colours: `--nt #090C17`, `--nv #101827`, `--bl #2563EB`, `--cy #22D3EE`, paper `#F4F6FB`. Type: Alexandria 700 for titles, IBM Plex Sans Arabic for text, DSEG7 for the price and the numbers.

## Rules that save time

- Test with a normal browser User-Agent: YouCan serves old cached pages to bots.
- Hidden products do not render, not even in a preview.
- Builder pages take page-wide css; the classic theme and the text pages drop `<style>`, so those are inline styles only.
- The header and footer of YouCan's own pages live in the notice-bar and footer fields of the classic theme: the visual theme editor would overwrite them.
- YouCan prints fixed sizes for its own blocks after our css (the image comparison: `height:420px`). An equally strong rule of ours loses, so sizes on its blocks need `!important`; look at the page, not only at the css.
- Do not animate the opacity of `#aq-buy`: it turns off the blur of the bar.
- Respect `prefers-reduced-motion`: every animation has its still version.

## Going back

- Homepage: set the page `accueil` as homepage again; it was never touched.
- Classic theme: send `theme-backup.json`.
- Text pages: `pages-backup.json`.
- Delivery zone: it was named «Livraison gratuite». Delivery is paid and its price depends on the wilaya, so do not put that name back; the zone itself is unchanged (all countries, price 0).
- `sections.json` and `product-sections.json` are an older design, kept for reference.
