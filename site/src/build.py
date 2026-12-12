"""Build site/index.html from src/index.tpl.html + data/inventory.json.
Every price, mileage, owner count, description and link comes from the dealer's own listings."""
import json, html, re, pathlib
from collections import Counter
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
d = json.loads((ROOT / 'data/inventory.json').read_text(encoding='utf-8'))
cars = d['cars']
# Lead photos where the feed's first photo is not the car: M5 -0 carries "SALE PENDING" in the image,
# C 300 -0 is the window sticker, Defender -0 is a door card, X5 0-3 are interior only.
# X5 48/54 fetched 2026-12-11 from the dealer's own CDN; 48 is the cover their VDP uses.
FIRST = {'Defender': ['3246393-20', '3246393-17'], 'M5 CS': ['3244841-1', '3244841-2'],
         'C 300': ['3193720-1', '3193720-2'], 'X5': ['3232064-48', '3232064-54'],
         'XJL': ['3230031-2', '3230031-1']}
DROP = {'3244841-0', '3193720-0', '3230031-0'}   # never shown: sale-pending stamps (M5, XJL), window sticker
LAZY = 'loading="lazy" '
HINT = ' aria-describedby="galleryHint"'   # each card is one tab stop; arrow keys step its photos
# Reviews shown on the page: verbatim from assets/sourced/reviews.json (Google, fetched 2026-12-11), chosen by name.
REVIEWS = ('Kostiantyn M.', 'Chris Drives Cars', 'Chris')
GALLERY = 5                          # photos per card; the rest live on the car's own page
# Body type by model keyword (first match wins). Counts on the strip are computed from this, never typed.
BODY = [('sport', 'Sports & convertibles', 'body-sport', ('911', 'SL-Class', 'Corvette', ' TT ')),
        ('suv', 'SUVs', 'body-suv', ('Defender', 'Cayenne', 'Range Rover', 'SANTA FE', 'Q7', 'RDX', 'Q3', 'Q5', 'X5', 'Escape')),
        ('sedan', 'Sedans', 'body-sedan', ('M5', 'S-Class', 'S5 Sportback', 'Accord', 'XJL', 'C-Class'))]
STRIP = ('suv', 'sedan', 'sport')   # left-to-right order on the strip           # the car in the hero photo (stock/3245920-0)
# Models whose name is two words; everything after the model is the trim line.
MODEL2 = ('Range Rover', 'SANTA FE', 'S5 Sportback', 'Defender 110')
MAKES2 = ('Land Rover',)

def esc(s): return html.escape(s or '', quote=True)
def money(n): return f'${n:,}'
def img(iid, w=720):
    p = ROOT / f'assets/img/{iid}-{w}.webp'
    assert p.exists(), p
    return f'assets/img/{iid}-{w}.webp'

def split_name(title):
    """'2019 Audi S5 Sportback 3.0T quattro Premium Plus' -> ('2019', 'Audi', 'S5 Sportback', '3.0T quattro Premium Plus')"""
    year, rest = title.split(' ', 1)
    make = next((m for m in MAKES2 if rest.startswith(m + ' ')), rest.split(' ', 1)[0])
    rest = rest[len(make):].strip()
    model = next((m for m in MODEL2 if rest.startswith(m)), rest.split(' ', 1)[0])
    trim = rest[len(model):].strip()
    if model.isupper() and len(model) > 3: model = model.title()   # 'SANTA FE' -> 'Santa Fe' (case only)
    return year, make, model, trim

def owners(c):
    n = re.match(r'(\d+)', c['owners'] or '')
    return f"{n.group(1)} owner{'s' if n.group(1) != '1' else ''}" if n else None

def record(c, full=False):
    r = []
    if owners(c): r.append(('i-key', ('Local, ' if c['local'] else '') + owners(c)))
    elif c['local']: r.append(('i-key', 'Local car'))
    if c['carfax']: r.append(('i-doc', 'Clean Carfax'))
    if full and c['serviced']: r.append(('i-wrench', 'Serviced & inspected'))
    return r

def color(c):
    s = (c['color'] or '').strip().rstrip('!').strip()
    if not s or re.match(r'\d{4} ', s): return ''        # feed sometimes repeats the title here
    return s.replace('/', ' over ', 1)

def excerpt(c):
    """The dealer's own description, cleaned of feed debris. Nothing is added."""
    s = (c['desc'] or '').replace('�', ' ').replace('\xa0', ' ')
    s = re.sub(r',? and comes equipped with this great list of features[.!]?', '.', s)   # the list itself is not in the feed
    s = re.sub(r'[^.!?]*features:\s*', '', s)                                          # same, mid-text
    s = re.sub(r'\s+', ' ', s).strip()
    s = re.sub(r'(^|[.!?] )([a-z])', lambda m: m.group(1) + m.group(2).upper(), s)
    return s

def body(c):
    t = f" {c['title']} "
    hit = [k for k, _, _, keys in BODY if any(x in t for x in keys)]
    assert hit, f'no body type for {c["title"]}'
    return hit[0]

def gallery(c):
    have = [i for i in c['img_ids'] if (ROOT / f'assets/img/{i}-720.webp').exists() and i not in DROP]
    lead = next((v for k, v in FIRST.items() if k in c['title']), [])
    return (lead + [i for i in have if i not in lead])[:GALLERY]

items = []
for i, c in enumerate(cars):
    year, make, model, trim = split_name(c['title'])
    photos = gallery(c)
    url = esc(c['url'])
    label = esc(f"{c['title']}, {money(c['price'])}, {c['miles']:,} miles")
    track = ''.join(f'<a href="{url}" tabindex="-1" aria-hidden="true"><img src="{img(p)}" alt="" '
                    f'{LAZY}decoding="async" width="720" height="540"></a>'
                    for k, p in enumerate(photos))
    nav = '' if len(photos) < 2 else (
        f'<button class="car__nav car__nav--prev" type="button" tabindex="-1" aria-label="Previous photo, {esc(c["title"])}"><svg aria-hidden="true"><use href="#i-back"/></svg></button>'
        f'<button class="car__nav car__nav--next" type="button" tabindex="-1" aria-label="Next photo, {esc(c["title"])}"><svg aria-hidden="true"><use href="#i-arrow"/></svg></button>'
        f'<span class="car__dots" aria-hidden="true">{"".join("<i></i>" for _ in photos)}</span>')
    rec = ''.join(f'<li>{esc(t)}</li>' for _, t in record(c, full=True))
    ex, col = excerpt(c), color(c)
    spec = ' · '.join(x for x in (col, f'VIN {c["vin"]}' if c['vin'] else '') if x)
    items.append(
        f'<li class="car" data-seam data-body="{body(c)}" data-i="{i}" data-price="{c["price"]}" data-miles="{c["miles"]}" data-year="{year}">'
        f'<div class="car__media"><div class="car__track" tabindex="-1" data-seam-target>{track}</div>{nav}</div>'
        f'<div class="car__body">'
        f'<h3 class="car__name"><a class="car__a" href="{url}" aria-label="{label}"{HINT if len(photos) > 1 else ""}><i>{esc(make)}</i> <i>{esc(model)}</i></a></h3>'
        + f'<p class="car__trim"><span>{year}</span>{" · " + esc(trim) if trim else ""}</p>'
        + f'<p class="car__price"><b>{money(c["price"])}</b><span>{c["miles"]:,} mi</span></p>'
        + (f'<p class="car__desc">{esc(ex)}</p>' if ex else '')
        + (f'<p class="car__spec">{esc(spec)}</p>' if spec else '')
        + (f'<ul class="car__rec" aria-label="Record">{rec}</ul>' if rec else '')
        + f'<span class="car__go" aria-hidden="true">View car <svg><use href="#i-arrow"/></svg></span>'
        f'</div></li>')

# The grid's last tile hands off to the full SRP (a photo tile the size of a card). JS shows it only where it fills an
# open slot in the last row; otherwise the plain link under the grid does the job. In list view it is a link row.
items.append('<li class="inv__end" hidden><a class="inv__tile" href="https://executivemotorcarz.com/inventory">'
             '<span class="inv__tile-img"><img src="assets/art/tile-floor-720.webp" alt="" loading="lazy" decoding="async" width="720" height="480"></span>'
             '<span class="inv__tile-t">Full inventory, every photo <svg aria-hidden="true"><use href="#i-arrow"/></svg></span></a></li>')

bodies = Counter(body(c) for c in cars)
assert sum(bodies.values()) == len(cars)
meta = {k: (label, art) for k, label, art, _ in BODY}
strip = ''.join(
    f'<li><button type="button" class="bt" data-body="{k}" aria-pressed="false">'
    f'<img src="assets/art/{meta[k][1]}-900.webp" srcset="assets/art/{meta[k][1]}-900.webp 900w, assets/art/{meta[k][1]}-1400.webp 1400w" '
    f'sizes="(max-width: 760px) 100vw, 34vw" alt="" loading="lazy" decoding="async" width="900" height="675">'
    f'<span class="bt__t">{esc(meta[k][0])}</span><span class="bt__n">{bodies[k]} car{"s" if bodies[k] != 1 else ""} '
    f'<svg aria-hidden="true"><use href="#i-arrow"/></svg></span></button></li>'
    for k in STRIP)

rv = json.loads((ROOT / 'assets/sourced/reviews.json').read_text(encoding='utf-8'))
by = {r['display_name']: r for r in rv['reviews']}
reviews = ''.join(
    f'<li class="quote"><blockquote>{esc(r["text"])}</blockquote>'
    f'<p class="quote__by"><b>{esc(r["display_name"])}</b> <span>Google · {esc(r["date_label"].replace("Edited ", ""))}</span>'
    f'<a class="quote__more" href="{esc(rv["source_url"])}">Read on Google</a></p></li>'
    for r in (by[n] for n in REVIEWS))

tpl = (ROOT / 'src/index.tpl.html').read_text(encoding='utf-8')
out = (tpl.replace('{{COUNT}}', str(len(cars)))
          .replace('{{BODY}}', strip).replace('{{REVIEWS}}', reviews).replace('{{CARS}}', ''.join(items))
          .replace('{{DATE}}', 'Dec 10, 2026'))
assert '{{' not in out, re.findall(r'\{\{\w+\}\}', out)
(ROOT / 'index.html').write_text(out, encoding='utf-8')
print('ok', len(cars), 'cars;', 'body', dict(bodies),
      '; empty desc:', [c['title'] for c in cars if not excerpt(c)])
