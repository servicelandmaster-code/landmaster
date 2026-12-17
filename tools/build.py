"""Builds the static LAND-MASTER site from the pre-rendered pages captured from the old site.

Input:  tools/source/pages/*.html (the old site's server-rendered HTML), tools/source/assets/* (images),
        tools/source/app.css (its compiled stylesheet).
Output: the repository root (index.html, ro/, horeca/, ..., assets/, robots.txt, sitemap.xml, 404.html).

What changes compared with the old site:
- the 843 KB React bundle is removed (the HTML is already complete); a small site.js handles the mobile
  menu and the lead forms;
- forms post to Netlify Forms (with a thank-you message), no server needed;
- RU/RO switch is plain links; only the hero image is preloaded; images are WebP with srcset;
- JSON-LD phone fixed (the old one was a +37360000000 placeholder);
- charset first in <head>; real 404 page; robots.txt lets search and AI-search bots in.
Run:  python3 tools/build.py
"""
import hashlib, json, re, shutil
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / 'tools' / 'source'
SITE = 'https://landmaster.md'
PHONE = '+37360255173'
PAGES = {  # source file -> output path
    'home': '', 'horeca': 'horeca/', 'hospitality': 'hospitality/', 'office': 'office/',
    'retail': 'retail/', 'kitchens': 'kitchens/', 'projects': 'projects/', 'privacy': 'privacy/',
}
LANGS = {'ru': '', 'ro': 'ro/'}
# site.js is cached for a year: its URL carries a content hash so a change reaches visitors at once
SITE_JS_V = hashlib.sha1((ROOT / 'assets' / 'site.js').read_bytes()).hexdigest()[:10]

# ---------- images: WebP in several widths ----------
IMG_OUT = ROOT / 'assets' / 'img'
IMG_OUT.mkdir(parents=True, exist_ok=True)
WIDTHS = [480, 640, 960, 1280, 1920]
images = {}  # old /assets/name.jpg -> dict(srcset, src, w, h)
for f in sorted((SRC / 'assets').glob('*')):
    if f.suffix.lower() not in ('.jpg', '.jpeg', '.png') or f.name.startswith(('favicon', 'apple-touch', 'og')):
        continue
    stem = re.sub(r'-[A-Za-z0-9_-]{8}$', '', f.stem)  # drop the old build hash
    im = Image.open(f)
    if 'logo' in stem:
        im = im.convert('RGBA'); im.thumbnail((128, 128))
        im.save(IMG_OUT / f'{stem}.webp', 'WEBP', quality=90)
        im.save(IMG_OUT / f'{stem}.png', optimize=True)
        images['/assets/' + f.name] = {'src': f'/assets/img/{stem}.webp', 'srcset': '', 'w': im.width, 'h': im.height}
        continue
    im = im.convert('RGB')
    made = []
    for w in WIDTHS:
        if w > im.width and made:
            break
        ww = min(w, im.width); hh = round(im.height * ww / im.width)
        im.resize((ww, hh), Image.LANCZOS).save(IMG_OUT / f'{stem}-{ww}.webp', 'WEBP', quality=78, method=6)
        made.append(ww)
    images['/assets/' + f.name] = {
        'src': f'/assets/img/{stem}-{made[-1]}.webp',
        'srcset': ', '.join(f'/assets/img/{stem}-{w}.webp {w}w' for w in made),
        'w': im.width, 'h': im.height}

shutil.copy(SRC / 'app.css', ROOT / 'assets' / 'app.css')
for f in ['favicon.ico', 'favicon-16x16.png', 'favicon-32x32.png', 'favicon-96x96.png', 'apple-touch-icon.png']:
    if (SRC / 'assets' / f).exists():
        shutil.copy(SRC / 'assets' / f, ROOT / f)
# logo for structured data (Google wants at least 112x112; favicon.png was 96px and never copied)
_logo = Image.open(next((SRC / 'assets').glob('logo-mark-*.png'))).convert('RGB')
_logo.thumbnail((512, 512)); _logo.save(ROOT / 'assets' / 'img' / 'logo-512.png', optimize=True)
LOGO_URL = SITE + '/assets/img/logo-512.png'
if (SRC / 'assets' / 'og.jpg').exists():
    shutil.copy(SRC / 'assets' / 'og.jpg', ROOT / 'og.jpg')

T = {
    'ru': {'menu': 'Меню', 'close': 'Закрыть', 'ok': 'Заявка отправлена. Менеджер свяжется с вами в течение рабочего дня.',
           'err': 'Не удалось отправить. Позвоните нам или напишите в WhatsApp.', 'sending': 'Отправляем…',
           'need': 'Заполните имя, телефон, тип объекта и отметьте согласие.'},
    'ro': {'menu': 'Meniu', 'close': 'Închide', 'ok': 'Cererea a fost trimisă. Managerul vă va contacta în cursul zilei lucrătoare.',
           'err': 'Nu s-a putut trimite. Sunați-ne sau scrieți pe WhatsApp.', 'sending': 'Se trimite…',
           'need': 'Completați numele, telefonul, tipul obiectului și bifați acordul.'},
}

ICONS = json.load(open(Path(__file__).with_name('brand-icons.json')))
SOCIAL = [('whatsapp', 'WhatsApp', 'https://wa.me/37360255173', '#25D366'),
          ('telegram', 'Telegram', 'https://t.me/Akervan', '#229ED9'),
          ('instagram', 'Instagram', 'https://www.instagram.com/landmaster.md/', 'radial-gradient(circle at 30% 107%,#fdf497 0%,#fd5949 45%,#d6249f 60%,#285AEB 90%)'),
          ('viber', 'Viber', 'viber://chat?number=%2B37360255173', '#7360F2')]
SOC_CSS = ('<style>.lm-soc{display:flex;flex-wrap:wrap;align-items:center;gap:12px}.lm-soc-l{font-size:12px;letter-spacing:.2em;text-transform:uppercase;color:hsl(var(--muted-foreground));margin-right:4px}'
           '@media(max-width:640px){.lm-soc-l{flex-basis:100%}}.lm-sb{width:44px;height:44px;border-radius:50%;display:inline-flex;align-items:center;justify-content:center;color:#fff;transition:transform .2s,box-shadow .2s}'
           '.lm-sb:hover,.lm-sb:focus-visible{transform:translateY(-2px);box-shadow:0 8px 22px -8px rgba(255,255,255,.35)}</style>')

def icon(k, size=22):
    tr = ' transform="translate(-0.7 0.2)"' if k == 'telegram' else ''
    return f'<svg viewBox="0 0 24 24" width="{size}" height="{size}" fill="currentColor" aria-hidden="true"><path{tr} d="{ICONS[k]}"/></svg>'

def add_social(html, lang):
    label = 'Мы в соцсетях' if lang == 'ru' else 'Suntem pe rețele'
    row = f'<div class="lm-soc"><span class="lm-soc-l">{label}</span>' + ''.join(
        f'<a class="lm-sb" style="background:{bg}" href="{href}"' + (' target="_blank" rel="noopener me"' if href.startswith('http') else '') +
        f' aria-label="{name}" title="{name}">{icon(k)}</a>' for k, name, href, bg in SOCIAL) + '</div>'
    html = re.sub(r'<div class="md:col-span-12 mb-10 md:mb-12 flex items-center gap-3">(<img[^>]*>)(<div class="leading-none">.*?</div></div>)</div>',
                  lambda m: f'<div class="md:col-span-12 mb-10 md:mb-12" style="display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:20px"><div class="flex items-center gap-3">{m.group(1)}{m.group(2)}</div>{row}</div>',
                  html, count=1, flags=re.S)
    tg = ('<a href="https://t.me/Akervan" target="_blank" rel="noopener noreferrer" aria-label="Telegram" class="inline-flex items-center justify-center h-12 w-12 rounded-full shrink-0" style="background:#229ED9;color:#fff">' + icon('telegram', 24) + '</a>')
    html = re.sub(r'(<div class="flex items-center gap-2 justify-center md:justify-end"><a href="https://wa\.me/[^"]*"[^>]*>.*?</a>)', lambda m: m.group(1) + tg, html, count=1, flags=re.S)
    # each phone number: small WhatsApp + Telegram buttons next to it
    def msg_btns(num, size=32):
        d = num.lstrip('+')
        b = lambda k, name, href, bg: (f'<a href="{href}" target="_blank" rel="noopener" aria-label="{name} {num}" title="{name}" '
             f'style="width:{size}px;height:{size}px;border-radius:50%;display:inline-flex;align-items:center;justify-content:center;flex:none;color:#fff;background:{bg}">{icon(k, size*0.55)}</a>')
        return b('whatsapp', 'WhatsApp', f'https://wa.me/{d}', '#25D366') + b('telegram', 'Telegram', 'https://t.me/Akervan', '#229ED9')
    html = re.sub(r'<li><a href="tel:(\+\d+)"([^>]*)>(.*?)</a></li>',
                  lambda m: f'<li style="display:flex;align-items:center;gap:8px;flex-wrap:wrap"><a href="tel:{m.group(1)}"{m.group(2)}>{m.group(3)}</a><span style="display:inline-flex;gap:6px">{msg_btns(m.group(1), 26)}</span></li>',
                  html, flags=re.S)
    def card(m):
        num, cls, inner = m.group(1), m.group(2), m.group(3)
        inner = re.sub(r'<div class="font-medium break-all">(.*?)</div>',
                       lambda x: f'<a href="tel:{num}" class="font-medium break-all hover:text-primary">{x.group(1)}</a><div style="display:flex;gap:8px;margin-top:10px">{msg_btns(num)}</div>', inner, count=1)
        return f'<div class="{cls}">{inner}</div>'
    html = re.sub(r'<a href="tel:(\+\d+)" class="(group rounded-2xl[^"]*)">(.*?)</a>', card, html, flags=re.S)
    html = html.replace('</head>', SOC_CSS + '</head>', 1)
    return html

# fonts: self-hosted (assets/fonts/, variable WebFonts from Google Fonts), @font-face inlined in <head>,
# so there is no render-blocking request to fonts.googleapis.com. Each subset loads only if the page uses it.
FONT_CSS = (ROOT / 'assets' / 'fonts' / 'fonts.css').read_text(encoding='utf-8').replace('\n', '')
FONT_PRELOAD = {  # the files the first screen needs: body (Manrope) and headings (Playfair Display)
    'ru': ['manrope-cyrillic', 'playfairdisplay-cyrillic'],
    'ro': ['manrope-latin', 'playfairdisplay-latin'],
}
def fonts_head(lang):
    pre = ''.join(f'<link rel="preload" as="font" type="font/woff2" href="/assets/fonts/{n}.woff2" crossorigin>' for n in FONT_PRELOAD[lang])
    return pre + f'<style>{FONT_CSS}</style>'

# image slots (CSS px) for the srcset: the browser picks the smallest file that covers the slot.
# Square photos in 4:5 cards are cropped by object-cover, so the needed width is the card height (1.25x width).
def img_sizes(ctx):
    tags = re.findall(r'<(?:div|a)\b[^>]*class="([^"]*)"', ctx)
    par = tags[-1] if tags else ''
    gp = tags[-2] if len(tags) > 1 else ''
    if 'min-w-[85%]' in par:                 # mobile carousel card (hidden from md up)
        return '100vw'
    if 'aspect-[4/5]' in par:                # segment cards: 2 columns on mobile, 3 from md
        return '(max-width: 767px) 63vw, (max-width: 1399px) 42vw, 540px'
    if 'md:col-span-7' in gp:                # big tile in the desktop portfolio grid
        return '(max-width: 1399px) 56vw, 770px'
    if 'md:col-span-5' in gp:                # small tile in the desktop portfolio grid
        return '(max-width: 1399px) 40vw, 550px'
    return '(max-width: 768px) 100vw, 1280px'  # full-width section background

# Google Tag Manager for landmaster.md. gtm.js (~80 KB, mostly unused on first paint) is loaded after the
# visitor's first interaction, or 4 s after the page has loaded, so it stays off the critical path and does not
# block the main thread during load. gtag() calls made earlier (site.js events) wait in dataLayer.
GTAG = ("<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}gtag('js',new Date());"
        "(function(){var d=0;function l(){if(d)return;d=1;dataLayer.push({'gtm.start':new Date().getTime(),event:'gtm.js'});"
        "var s=document.createElement('script');s.async=true;s.src='https://www.googletagmanager.com/gtm.js?id=GTM-KNK3MQ4V';"
        "document.head.appendChild(s);}['pointerdown','keydown','touchstart','scroll'].forEach(function(e){"
        "addEventListener(e,l,{once:true,passive:true});});addEventListener('load',function(){setTimeout(l,4000);});})();</script>")

FAQ_H2 = {'ru': 'Часто задаваемые вопросы', 'ro': 'Întrebări frecvente'}
CRUMBS = {'ru': {'': 'Главная', 'horeca/': 'Мебель для HoReCa', 'hospitality/': 'Мебель для отелей', 'office/': 'Мебель для офисов',
                 'retail/': 'Мебель для магазинов', 'kitchens/': 'Кухни на заказ', 'projects/': 'Проекты', 'privacy/': 'Политика конфиденциальности'},
          'ro': {'': 'Acasă', 'horeca/': 'Mobilier HoReCa', 'hospitality/': 'Mobilier pentru hoteluri', 'office/': 'Mobilier pentru birouri',
                 'retail/': 'Mobilier pentru magazine', 'kitchens/': 'Bucătării la comandă', 'projects/': 'Proiecte', 'privacy/': 'Politica de confidențialitate'}}

# stage 04 (keywords): title/description/headings aimed at the queries in the SEO plan's keyword table
# (query first, city in the title, a call to action in the description). Applied over the captured pages.
SEO_META = {
    ('ru', ''): ('Коммерческая мебель на заказ в Кишинёве · LAND-MASTER',
                 'Мебель на заказ в Кишинёве для ресторанов, отелей, офисов, магазинов и кухонь. Собственный цех с 2012 года, 350+ объектов в Молдове и Румынии. Запросите расчёт.'),
    ('ru', 'horeca/'): ('Мебель для ресторанов, кафе и баров на заказ · LAND-MASTER',
                        'Мебель для ресторанов, кафе, кофеен и баров на заказ в Кишинёве: барные стойки, диваны, столы, стулья. Свой цех, 350+ объектов в Молдове и Румынии. Монтаж под ключ.'),
    ('ru', 'hospitality/'): ('Мебель для отелей и гостиниц на заказ в Кишинёве · LAND-MASTER',
                             'Мебель для отелей и гостиниц на заказ: номера, лобби, ресепшн, рестораны отеля. Производство в Кишинёве, объекты в Молдове и Румынии. От mock-up номера до оснащения.'),
    ('ru', 'office/'): ('Офисная мебель на заказ в Кишинёве · LAND-MASTER',
                        'Офисная мебель на заказ: open-space, переговорные, ресепшн, рабочие места. Производство в Кишинёве, монтаж в нерабочее время. Запросите расчёт.'),
    ('ru', 'retail/'): ('Торговое оборудование и витрины для магазинов · LAND-MASTER',
                        'Торговое оборудование на заказ: витрины, стеллажи, кассовые зоны, мебель для магазинов одежды, бутиков, ювелирных салонов. Производство в Кишинёве.'),
    ('ru', 'kitchens/'): ('Кухни на заказ премиум-класса в Кишинёве · LAND-MASTER',
                          'Изготовление кухонь на заказ по индивидуальному проекту: встроенная техника, столешницы из кварца, шпон, фурнитура Blum. Свой цех в Кишинёве, монтаж под ключ.'),
    ('ru', 'projects/'): ('Портфолио мебели на заказ: 350+ объектов · LAND-MASTER',
                          'Портфолио LAND-MASTER: 350+ объектов с 2012 года. Мебель на заказ для ресторанов, отелей, офисов, магазинов и кухни в Молдове и Румынии. Кейсы с цифрами.'),
    ('ro', ''): ('Mobilier comercial și mobilă la comandă, Chișinău · LAND-MASTER',
                 'Mobilă la comandă în Chișinău pentru restaurante, hoteluri, birouri, magazine și bucătării. Atelier propriu din 2012, 350+ obiecte în Moldova și România. Cereți un calcul.'),
    ('ro', 'horeca/'): ('Mobilier pentru restaurante și cafenele la comandă · LAND-MASTER',
                        'Mobilier pentru restaurante, cafenele și baruri la comandă: baruri, canapele, mese, scaune. Atelier propriu în Chișinău, 350+ obiecte în Moldova și România.'),
    ('ro', 'hospitality/'): ('Mobilier hotelier la comandă în Chișinău · LAND-MASTER',
                             'Mobilier hotelier la comandă: camere, lobby, recepție, restaurantul hotelului. Producție în Chișinău, obiecte în Moldova și România. De la mock-up la dotare completă.'),
    ('ro', 'office/'): ('Mobilier de birou la comandă în Chișinău · LAND-MASTER',
                        'Mobilier de birou la comandă: open-space, săli de ședință, recepție, posturi de lucru. Producție în Chișinău, montaj în afara orelor de lucru. Cereți un calcul.'),
    ('ro', 'retail/'): ('Mobilier comercial pentru magazine la comandă · LAND-MASTER',
                        'Mobilier comercial pentru magazine, boutique-uri, showroom-uri, bijuterii și optică, la comandă. Producție în Chișinău, roll-out etapizat în Moldova și România.'),
    ('ro', 'kitchens/'): ('Bucătării la comandă în Chișinău, premium · LAND-MASTER',
                          'Bucătării la comandă în Chișinău: PAL E1, furnir, cuarț, feronerie Blum. Atelier propriu, proiect 3D, montaj și instalarea tehnicii. Moldova și România.'),
    ('ro', 'projects/'): ('Portofoliu mobilă la comandă: 350+ obiecte · LAND-MASTER',
                          'Portofoliul LAND-MASTER: 350+ obiecte din 2012. Mobilă la comandă pentru restaurante, hoteluri, birouri, magazine și bucătării în Moldova și România.'),
}
# visible headings: generic ones get the page's query
SEO_HEADINGS = {
    ('ru', ''): [('<span class="text-foreground">Коммерческая мебель</span>', '<span class="text-foreground">Коммерческая мебель на заказ</span>')],
    ('ro', ''): [('<span class="text-foreground">Mobilier comercial</span>', '<span class="text-foreground">Mobilier comercial la comandă</span>')],
    ('ru', 'horeca/'): [('>Кейсы в сегменте<', '>Кейсы: мебель для ресторанов, кафе и баров<')],
    ('ru', 'office/'): [('>Кейсы в сегменте<', '>Кейсы: офисная мебель на заказ<')],
    ('ru', 'retail/'): [('>Кейсы в сегменте<', '>Кейсы: торговое оборудование для магазинов<'),
                        ('>Что входит в проект<', '>Что входит: витрины, стеллажи, кассовые зоны<')],
    ('ru', 'kitchens/'): [('>Кейсы в сегменте<', '>Кейсы: кухни на заказ<'),
                          ('>Как мы работаем над проектом<', '>Как проходит изготовление кухни на заказ<'),
                          ('>Материалы и фурнитура<', '>Материалы, столешницы и фурнитура<')],
    ('ro', 'horeca/'): [('>Cazuri din segment<', '>Cazuri: mobilier pentru restaurante și cafenele<')],
    ('ro', 'office/'): [('>Cazuri din segment<', '>Cazuri: mobilier de birou la comandă<')],
    ('ro', 'retail/'): [('>Cazuri din segment<', '>Cazuri: mobilier comercial pentru magazine<')],
    ('ro', 'kitchens/'): [('>Cazuri din segment<', '>Cazuri: bucătării la comandă<'),
                          ('>Cum lucrăm la proiect<', '>Cum realizăm bucătăria la comandă<'),
                          ('>Materiale și feronerie<', '>Materiale, blaturi și feronerie<')],
}

def seo_meta(html, lang, path):
    if (lang, path) in SEO_META:
        title, desc = SEO_META[(lang, path)]
        html = re.sub(r'(<title[^>]*>)[^<]*(</title>)', lambda m: m.group(1) + title + m.group(2), html, count=1)
        for attr, val in [('name="description"', desc), ('property="og:description"', desc), ('name="twitter:description"', desc),
                          ('property="og:title"', title), ('name="twitter:title"', title)]:
            html = re.sub(r'(<meta[^>]*' + re.escape(attr) + r' content=")[^"]*(")', lambda m: m.group(1) + val + m.group(2), html, count=1)
    for old, new in SEO_HEADINGS.get((lang, path), []):
        assert old in html, (lang, path, old)
        html = html.replace(old, new, 1)
    return html

def ld_json(data):
    return '<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False) + '</script>'

def page_ld(html, lang, path):
    """FAQPage from the visible FAQ block, BreadcrumbList for inner pages."""
    out = ''
    m = re.search(r'<h2[^>]*>' + FAQ_H2[lang] + r'[^<]*</h2>', html)
    if m:
        end = html.find('</section>', m.end())
        qa = re.findall(r'<h3[^>]*>(.*?)</h3><p[^>]*>(.*?)</p>', html[m.end():end if end > 0 else None], re.S)
        clean = lambda t: re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', t)).strip()
        if qa:
            out += ld_json({'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [
                {'@type': 'Question', 'name': clean(q), 'acceptedAnswer': {'@type': 'Answer', 'text': clean(a)}} for q, a in qa]})
    if path:
        home = SITE + '/' + LANGS[lang]
        out += ld_json({'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
            {'@type': 'ListItem', 'position': 1, 'name': CRUMBS[lang][''], 'item': home},
            {'@type': 'ListItem', 'position': 2, 'name': CRUMBS[lang][path], 'item': home + path}]})
    return out

def fix_page(html, lang, path):
    html = seo_meta(html, lang, path)
    url = SITE + '/' + LANGS[lang] + path
    other = 'ro' if lang == 'ru' else 'ru'
    other_url = '/' + LANGS[other] + path
    # head: charset first, drop the React bundle, hydration data and image preloads
    html = re.sub(r'<meta charset="[^"]*">', '', html)
    html = re.sub(r'<head>(?=<)', '<head><meta charset="utf-8">' + GTAG, html, count=1)
    html = re.sub(r'<script type="module"[^>]*></script>', '', html)
    html = re.sub(r'<link rel="modulepreload"[^>]*>', '', html)
    html = re.sub(r'<script>window\.__(?:staticRouterHydrationData|VITE_REACT_SSG_HASH__)[^<]*</script>', '', html)
    html = re.sub(r'<link rel="preload" as="image"[^>]*>', '', html)
    html = re.sub(r'<link rel="(?:preconnect|preload|stylesheet)"[^>]*href="https://fonts\.(?:googleapis|gstatic)\.com[^"]*"[^>]*>\s*', '', html)
    html = re.sub(r'<link rel="stylesheet" crossorigin="" href="/assets/app-[^"]+\.css">', fonts_head(lang) + '<link rel="stylesheet" href="/assets/app.css"><style>@media(max-width:419px){header a.group>.leading-none{display:none}}</style>', html)
    # structured data: the old site shipped a placeholder phone
    html = html.replace('+37360000000', PHONE).replace('wa.me/37360000000', 'wa.me/' + PHONE[1:])
    # address: the real workshop (matches the Google Business Profile)
    html = html.replace('"streetAddress": "str. Industrială, 25"', '"streetAddress": "str. Tineretii, 23A", "postalCode": "MD-2055"')
    html = html.replace('"addressLocality": "Chișinău"', '"addressLocality": "Vatra, Chișinău"')
    html = re.sub(r',\s*"geo": \{[^}]*\}', '', html)
    # stage 02 (Google Maps): hours as on the site and the Google Business Profile link
    html = html.replace('"areaServed": [', '"hasMap": "https://g.page/r/CXLk8r0YGBXrEBM",\n          "openingHoursSpecification": [{ "@type": "OpeningHoursSpecification", "dayOfWeek": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"], "opens": "09:00", "closes": "18:00" }],\n          "areaServed": [', 1)
    html = html.replace('Chișinău+Industrială+25', 'LAND-MASTER+Tineretii+23A+Vatra+Chișinău')
    html = html.replace('Moldova, Chișinău, str. Industrială, 25', 'Moldova, Chișinău (Vatra), str. Tineretii, 23A')
    html = html.replace('Молдова, Кишинёв, ул. Индустриальная, 25', 'Молдова, Кишинёв (Ватра), ул. Тинеретий, 23A')
    # the old @landmaster_md Telegram does not exist: use @Akervan everywhere
    html = html.replace('https://t.me/landmaster_md', 'https://t.me/Akervan').replace('@landmaster_md', '@Akervan')
    # social icons: footer row + Telegram in the floating buttons
    html = add_social(html, lang)
    # images: WebP + srcset; hero stays eager, the rest lazy
    seen = {'high': False}
    def img(m):
        tag = m.group(0); src = m.group(1)
        if 'fetchpriority="high"' in tag:  # only the first (hero) image keeps high priority
            if seen['high']:
                tag = tag.replace('fetchpriority="high"', 'fetchpriority="auto"').replace('loading="eager"', 'loading="lazy"')
            seen['high'] = True
        if src not in images:
            return tag
        i = images[src]
        sizes = img_sizes(m.string[max(0, m.start() - 3000):m.start()])
        tag = tag.replace(f'src="{src}"', f'src="{i["src"]}"' + (f' srcset="{i["srcset"]}" sizes="{sizes}"' if i['srcset'] else ''))
        if 'width=' not in tag and i['srcset']:
            tag = tag.replace('<img ', f'<img width="{i["w"]}" height="{i["h"]}" ', 1)
        if 'logo' in src and 'width=' not in tag:
            tag = tag.replace('<img ', '<img width="40" height="40" ', 1)
        if 'fetchpriority="high"' not in tag and 'loading=' not in tag and 'logo' not in src:
            tag = tag.replace('<img ', '<img loading="lazy" decoding="async" ', 1)
        return tag
    html = re.sub(r'<img [^>]*src="(/assets/[^"]+)"[^>]*>', img, html)
    # descriptive alt text for content photos (decorative aria-hidden ones stay empty)
    ALTS = {'ru': {'hero-restaurant': 'Интерьер ресторана с мебелью LAND-MASTER',
                   'portfolio-restaurant': 'Мебель для ресторана в центре Кишинёва — LAND-MASTER',
                   'portfolio-hotel': 'Мебель для бутик-отеля — LAND-MASTER',
                   'portfolio-office': 'Мебель для open-space офиса — LAND-MASTER'},
            'ro': {'hero-restaurant': 'Interior de restaurant cu mobilier LAND-MASTER',
                   'portfolio-restaurant': 'Mobilier pentru restaurant în centrul Chișinăului — LAND-MASTER',
                   'portfolio-hotel': 'Mobilier pentru hotel boutique — LAND-MASTER',
                   'portfolio-office': 'Mobilier pentru birou open-space — LAND-MASTER'}}[lang]
    def set_alt(m):
        tag = m.group(0)
        if 'aria-hidden' in tag:
            return tag
        for key, text in ALTS.items():
            if f'/assets/img/{key}-' in tag:
                return re.sub(r'alt="[^"]*"', f'alt="{text}"', tag, count=1)
        return tag
    html = re.sub(r'<img [^>]*>', set_alt, html)
    # profiles Google should link to this business
    html = html.replace('"https://t.me/Akervan"\n          ],', '"https://t.me/Akervan",\n            "https://www.instagram.com/landmaster.md/",\n            "https://g.page/r/CXLk8r0YGBXrEBM"\n          ],', 1)
    first = re.search(r'<img [^>]*fetchpriority="high"[^>]*>', html)
    if first:
        ss = re.search(r'srcset="([^"]+)"', first.group(0))
        if ss:
            html = html.replace('</title>', f'</title><link rel="preload" as="image" type="image/webp" imagesrcset="{ss.group(1)}" imagesizes="100vw" fetchpriority="high">', 1)
    html = html.replace('/assets/logo-mark-UDT4xpIU.png', images['/assets/logo-mark-UDT4xpIU.png']['src'])
    # language switch: buttons -> links to the same page in the other language
    def lang_btn(m):
        code = m.group(2).lower()
        href = '/' + LANGS[code] + path
        attrs = re.sub(r'\s*aria-pressed="[^"]*"', '', m.group(1))
        cur = ' aria-current="page"' if code == lang else ''
        return f'<a{attrs} href="{href}" hreflang="{code}"{cur}>{m.group(2)}</a>'
    html = re.sub(r'<button([^>]*aria-label="(?:Русский|Română)"[^>]*)>(RU|RO)</button>', lang_btn, html)
    # forms -> Netlify Forms
    n = {'i': 0}
    def form(m):
        n['i'] += 1
        name = 'lead-quick' if 'mlf-consent' in m.group(0) else 'lead'
        f = m.group(0)
        f = re.sub(r'<form([^>]*?) novalidate=""', lambda x: f'<form{x.group(1)} name="{name}" method="POST" action="/{LANGS[lang]}thanks/" data-netlify="true" netlify-honeypot="company_website" data-lead-form', f, count=1)
        f = f.replace('>', f'><input type="hidden" name="form-name" value="{name}"><input type="hidden" name="page" value="/{LANGS[lang]}{path}"><input type="hidden" name="lang" value="{lang}"><p hidden><label>Не заполнять <input name="company_website" tabindex="-1" autocomplete="off"></label></p>', 1)
        f = re.sub(r'<input id="mlf-consent" type="checkbox"', '<input id="mlf-consent" name="consent" value="yes" type="checkbox" required', f)
        f = re.sub(r'(<input id="lf-consent" name="consent" type="checkbox")', r'\1 value="yes" required', f)
        f = re.sub(r'(<input id="lf-(?:name|phone)"[^>]*?)( value="")', r'\1 required\2', f)
        return f
    html = re.sub(r'<form\b.*?</form>', form, html, flags=re.S)
    # structured data: real logo, FAQ and breadcrumbs
    html = html.replace('"logo": "https://landmaster.md/favicon.png"', f'"logo": "{LOGO_URL}"')
    html = html.replace('</head>', page_ld(html, lang, path) + '</head>', 1)
    # small runtime: mobile menu + forms
    html = html.replace('</body>', f'<script>window.LM={json.dumps(T[lang], ensure_ascii=False)};</script><script src="/assets/site.js?v={SITE_JS_V}" defer></script></body>', 1)
    return html

# ---------- pages ----------
sitemap = []
for lang, prefix in LANGS.items():
    for src, path in PAGES.items():
        fname = ('ro_' if lang == 'ro' else '') + src + '.html'
        if src == 'home' and lang == 'ro':
            fname = 'ro.html'
        f = SRC / 'pages' / fname
        if not f.exists():
            print('missing', fname); continue
        html = fix_page(f.read_text(encoding='utf-8'), lang, path)
        out = ROOT / prefix / path / 'index.html'
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(html, encoding='utf-8')
        if src != 'privacy':
            sitemap.append((prefix + path, src))

# thank-you pages (no-JS form fallback) and 404, built from the privacy page shell
def shell(lang, title, body_html, noindex=True):
    base = (ROOT / LANGS[lang] / 'privacy' / 'index.html').read_text(encoding='utf-8')
    main = re.search(r'<main\b[^>]*>.*?</main>', base, re.S)
    page = base[:main.start()] + f'<main class="container mx-auto px-5 md:px-8 py-24 md:py-32 min-h-[60vh]">{body_html}</main>' + base[main.end():]
    page = re.sub(r'<title[^>]*>.*?</title>', f'<title>{title}</title>', page, flags=re.S)
    page = re.sub(r'<link[^>]*rel="(?:canonical|alternate)"[^>]*>', '', page)
    page = re.sub(r'<script type="application/ld\+json">\{"@context": "https://schema.org", "@type": "BreadcrumbList".*?</script>', '', page)
    if noindex:
        page = page.replace('<meta charset="utf-8">', '<meta charset="utf-8"><meta name="robots" content="noindex">', 1)
    return page

for lang in LANGS:
    ok = T[lang]['ok']
    home = '/' + LANGS[lang]
    thanks = ('Спасибо!' if lang == 'ru' else 'Mulțumim!')
    back = ('На главную' if lang == 'ru' else 'Pagina principală')
    body = f'<h1 class="font-display text-4xl md:text-6xl mb-6">{thanks}</h1><p class="text-lg text-muted-foreground max-w-xl mb-10">{ok}</p><a class="inline-flex items-center rounded-full bg-primary text-primary-foreground px-6 py-3 font-semibold" href="{home}">{back} →</a>'
    out = ROOT / LANGS[lang] / 'thanks' / 'index.html'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(shell(lang, 'LAND-MASTER — ' + thanks, body), encoding='utf-8')

nf_ru = '<h1 class="font-display text-4xl md:text-6xl mb-6">Страница не найдена</h1><p class="text-lg text-muted-foreground max-w-xl mb-10">Возможно, адрес изменился. Выберите раздел или вернитесь на главную.</p><a class="inline-flex items-center rounded-full bg-primary text-primary-foreground px-6 py-3 font-semibold" href="/">На главную →</a>'
(ROOT / '404.html').write_text(shell('ru', 'Страница не найдена — LAND-MASTER', nf_ru), encoding='utf-8')
nf_ro = '<h1 class="font-display text-4xl md:text-6xl mb-6">Pagina nu a fost găsită</h1><p class="text-lg text-muted-foreground max-w-xl mb-10">Adresa s-a schimbat probabil. Alegeți o secțiune sau reveniți la pagina principală.</p><a class="inline-flex items-center rounded-full bg-primary text-primary-foreground px-6 py-3 font-semibold" href="/ro/">Pagina principală →</a>'
(ROOT / 'ro' / '404.html').write_text(shell('ro', 'Pagina nu a fost găsită — LAND-MASTER', nf_ro), encoding='utf-8')

# ---------- landing page for clients in Romania (RO only) ----------
def landing(lang, slug, title, desc, body_file):
    page = shell(lang, title, open(ROOT / 'tools' / 'pages' / body_file, encoding='utf-8').read(), noindex=False)
    page = page.replace('<main class="container mx-auto px-5 md:px-8 py-24 md:py-32 min-h-[60vh]">', '<main>', 1)
    url = f'{SITE}/{LANGS[lang]}{slug}/'
    for attr, val in [('name="description"', desc), ('property="og:description"', desc), ('name="twitter:description"', desc),
                      ('property="og:title"', title), ('name="twitter:title"', title), ('property="og:url"', url)]:
        page = re.sub(r'<meta[^>]*' + re.escape(attr) + r'[^>]*>', f'<meta {attr} content="{val}">', page)
    page = re.sub(r'<script type="application/ld\+json">(?:(?!</script>).)*privacy(?:(?!</script>).)*</script>', '', page, flags=re.S)
    page = page.replace('</title>', f'</title><link rel="canonical" href="{url}">', 1)
    # the language switch has no RU counterpart: send RU to the RU home page
    page = re.sub(r'href="/privacy/" hreflang="ru"', 'href="/" hreflang="ru"', page)
    out = ROOT / LANGS[lang] / slug / 'index.html'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page, encoding='utf-8')
    sitemap.append((LANGS[lang] + slug + '/', slug))

landing('ro', 'mobilier-horeca-romania',
        'Mobilier HoReCa la comandă pentru România · LAND-MASTER',
        'Producem, livrăm și instalăm mobilier pentru restaurante, hoteluri, birouri și magazine din România. Atelier propriu în Chișinău, din 2012, 350+ obiecte.',
        'ro_romania.html')

# internal link from every RO page footer
for f in (ROOT / 'ro').rglob('index.html'):
    h = f.read_text(encoding='utf-8')
    if '/ro/mobilier-horeca-romania/">' not in h.split('<footer', 1)[-1]:
        h = re.sub(r'(<li><a class="text-sm text-muted-foreground hover:text-primary transition-colors" href="/ro/projects/">[^<]*</a></li>)',
                   r'\1<li><a class="text-sm text-muted-foreground hover:text-primary transition-colors" href="/ro/mobilier-horeca-romania/">Mobilier pentru România</a></li>', h)
        f.write_text(h, encoding='utf-8')

# ---------- CSS: inline only the rules each page uses (no render-blocking stylesheet request) ----------
APP_CSS = (ROOT / 'assets' / 'app.css').read_text(encoding='utf-8')

def css_blocks(css):
    """Split CSS into top-level (prelude, body) pairs; body is None for statements like @charset."""
    out, i, n = [], 0, len(css)
    while i < n:
        while i < n and css[i] in ' \t\r\n':
            i += 1
        if i >= n:
            break
        if css.startswith('/*', i):
            i = css.index('*/', i) + 2; continue
        j, q = i, None
        while j < n and (q or css[j] not in '{;'):
            if q:
                if css[j] == '\\': j += 1
                elif css[j] == q: q = None
            elif css[j] in '"\'': q = css[j]
            j += 1
        if j >= n or css[j] == ';':
            out.append((css[i:j].strip(), None)); i = j + 1; continue
        depth, k, q = 1, j + 1, None
        while depth:
            c = css[k]
            if q:
                if c == '\\': k += 1
                elif c == q: q = None
            elif c in '"\'': q = c
            elif c == '{': depth += 1
            elif c == '}': depth -= 1
            k += 1
        out.append((css[i:j].strip(), css[j + 1:k - 1])); i = k
    return out

def split_selectors(sel):
    parts, depth, cur = [], 0, ''
    for c in sel:
        if c in '([': depth += 1
        elif c in ')]': depth -= 1
        if c == ',' and depth == 0:
            parts.append(cur); cur = ''
        else:
            cur += c
    return parts + [cur]

def sel_classes(sel):
    sel = re.sub(r':not\((?:[^()]|\([^()]*\))*\)', '', sel)  # :not(.x) matches without .x
    out = []
    for m in re.finditer(r'\.((?:\\[0-9a-fA-F]{1,6} ?|\\.|[\w-])+)', sel):
        out.append(re.sub(r'\\([0-9a-fA-F]{1,6}) ?|\\(.)', lambda x: chr(int(x.group(1), 16)) if x.group(1) else x.group(2), m.group(1)))
    return out

def prune_css(css, used):
    keep = []
    for pre, body in css_blocks(css):
        if body is None:
            keep.append(pre + ';')
        elif pre.startswith(('@media', '@supports', '@layer')):
            inner = prune_css(body, used)
            if inner:
                keep.append(pre + '{' + inner + '}')
        elif pre.startswith('@'):
            keep.append(pre + '{' + body + '}')       # @keyframes, @font-face, @property: keep
        else:
            sels = [x for x in split_selectors(pre) if all(c in used for c in sel_classes(x))]
            if sels:
                keep.append(','.join(x.strip() for x in sels) + '{' + body + '}')
    return ''.join(keep)

# classes that site.js adds at run time
JS_CLASSES = set(re.findall(r"classList\.(?:toggle|add|remove)\('([^']+)'", (ROOT / 'assets' / 'site.js').read_text(encoding='utf-8')))
LINK = '<link rel="stylesheet" href="/assets/app.css">'
for f in sorted(ROOT.rglob('*.html')):
    if 'tools' in f.relative_to(ROOT).parts:
        continue
    h = f.read_text(encoding='utf-8')
    if LINK not in h:
        continue
    used = set(JS_CLASSES)
    for v in re.findall(r'\bclass="([^"]*)"', h):
        used.update(v.split())
    h = h.replace(LINK, '<style>' + prune_css(APP_CSS, used) + '</style>', 1)
    f.write_text(h, encoding='utf-8')

# ---------- sitemap, robots ----------
today = '2026-12-01'
urls = []
for p, src in sitemap:
    urls.append(f'  <url><loc>{SITE}/{p}</loc><lastmod>{today}</lastmod></url>')
(ROOT / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + '\n'.join(urls) + '\n</urlset>\n', encoding='utf-8')
(ROOT / 'robots.txt').write_text(f'User-agent: *\nAllow: /\nDisallow: /thanks/\nDisallow: /ro/thanks/\n\nSitemap: {SITE}/sitemap.xml\n', encoding='utf-8')
print('pages', len(sitemap), 'images', len(images))
