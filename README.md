# LAND-MASTER — landmaster.md

Static site (RU/RO) on Netlify. Lead forms go to Netlify Forms (`lead`, `lead-quick`).

- `tools/source/` — page HTML, images and CSS taken from the previous site.
- `python3 tools/build.py` — rebuilds every page, the WebP images, sitemap.xml and robots.txt into the repo root (needs Pillow).
- `assets/site.js` — mobile menu, header on scroll, form sending.
- CSS is inlined into each page at build time (only the rules that page uses, from `assets/app.css`), so there is no render-blocking stylesheet request.
- Fonts (Manrope, Playfair Display) are self-hosted in `assets/fonts/`; `fonts.css` there is inlined into `<head>`.
- `/assets/*` is cached for a year (`_headers`). site.js gets a `?v=` content hash at build time; if you replace an image or font, give it a new file name.
