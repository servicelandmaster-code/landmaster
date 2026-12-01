# LAND-MASTER — landmaster.md

Static site (RU/RO) on Netlify. Lead forms go to Netlify Forms (`lead`, `lead-quick`).

- `tools/source/` — page HTML, images and CSS taken from the previous site.
- `python3 tools/build.py` — rebuilds every page, the WebP images, sitemap.xml and robots.txt into the repo root (needs Pillow).
- `assets/site.js` — mobile menu, header on scroll, form sending.
