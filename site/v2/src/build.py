"""Build site/v2/index.html from site/v2/src/index.tpl.html + site/data/inventory.json.

Every price, mileage, owner count and link comes from the dealer's own listings (scraped 2026-12-10).
Generated atmosphere images (site/v2/img/gen/*.jpg, masters, untouched) get web-sized webp derivatives in
site/v2/img/. The car photos (cards, featured circle) are the dealer's own feed photos.

Run: python site/v2/src/build.py   (after python site/v2/src/prep_images.py when photo crops change)
"""
import json, html, re, pathlib
from collections import Counter
from PIL import Image

V2 = pathlib.Path(__file__).resolve().parents[1]
SITE = V2.parent
VERSION = '16'
DATE, DATESHORT = 'Dec 10, 2026', 'Dec 10'

d = json.loads((SITE / 'data/inventory.json').read_text(encoding='utf-8'))
cars = d['cars']

# Lead photos where the feed's first photo is not the car (same rules as the v1 build, site/src/build.py):
# M5 -0 carries "SALE PENDING", C 300 -0 is the window sticker, Defender -0 a door card, X5 0-3 interiors.
# The Defender's 25 feed photos hold no front three-quarter exterior; -20 (side profile) is the only exterior frame.
FIRST = {'Defender': '3246393-20', 'M5 CS': '3244841-1', 'C 300': '3193720-1', 'X5': '3232064-48', 'XJL': '3230031-2'}
# Card crop (16:10 of a 4:3 frame): object-position per car, chosen on the render to push the red wall script and
# neighbouring cars out of frame where the photo allows. Default keeps the floor line and drops the top band.
CARD_POS = {'M5 CS': '50% 72%', 'Defender': '22% 70%', 'X5': '50% 60%'}
CARD_POS_DEFAULT = '50% 92%'
BODY = [('sport', 'Sports & convertibles', 'Sports', ('911', 'SL-Class', 'Corvette', ' TT ')),
        ('suv', 'SUVs', 'SUVs', ('Defender', 'Cayenne', 'Range Rover', 'SANTA FE', 'Q7', 'RDX', 'Q3', 'Q5', 'X5', 'Escape')),
        ('sedan', 'Sedans', 'Sedans', ('M5', 'S-Class', 'S5 Sportback', 'Accord', 'XJL', 'C-Class'))]
ORDER = ('suv', 'sedan', 'sport')
TYPE_IMG = {'suv': 'body-suv', 'sedan': 'body-sedan', 'sport': 'body-sports'}
TYPE_POS = {'suv': '50% 74%', 'sedan': '58% 74%', 'sport': '30% 70%'}   # car clear of the frame edges at 1440 and 390
# Featured stepper: six listed cars; each circle is a detail frame from that car's own feed (prep_images.py).
FEAT = (('911 Targa 4S', '3217376-20'), ('S 580', '3245920-28'), ('Cayenne S', '3229966-31'),
        ('Range Rover HSE', '3194449-15'), ('SL 550', '3223239-33'), ('Corvette', '3231865-34'))
REVIEWS = ('Martin D.', 'Chris', 'Marie T.')
EXCERPT = {
    'Martin D.': 'They offer a selection of high-quality, meticulously maintained vehicles with full Carfax reports at fair prices.',
    'Chris': 'I had a fantastic experience buying my dream car at EMC. Matt was patient, knowledgeable, and transparent.',
    'Marie T.': 'Throughout the process, it never felt like we were being “sold” a car.',
}
GURL = ('https://www.google.com/maps/place/Executive+Motor+Carz/@42.2676841,-87.9031003,17z/data=!4m8!3m7!1s0x880f936782f4f357:'
        '0x5bfc4921f824f3e!8m2!3d42.2676841!4d-87.9031003!9m1!1b1')
MODEL2 = ('Range Rover', 'SANTA FE', 'S5 Sportback', 'Defender 110')
MAKES2 = ('Land Rover',)

SLOTS = {'hero-wide': (1280, 1920, 2720), 'hero-tall': (1080, 1530), 'about-forest': (700, 1000, 1400),
         'detail-red': (800, 1200, 1600), 'detail-interior': (800, 1200, 1600), 'road-wide': (1200, 1920, 2560),
         'body-suv': (700, 1000, 1400), 'body-sedan': (700, 1000, 1400), 'body-sports': (700, 1000, 1400),
         'band-skyline': (1280, 1920, 2560)}


def esc(s): return html.escape(s or '', quote=True)
def money(n): return f'${n:,}'
def nbh(s): return s.replace('-', '‑')                  # non-breaking hyphen: "S‑Class" never splits
def tail(s):                                                 # no orphan: bind the last two words
    a, _, b = s.rpartition(' ')
    return f'{a}&nbsp;{b}' if a else s


def slot(name):
    """Derive webp sizes from the master (re-derived when the master is newer); return (srcset, w, h, largest)."""
    master = V2 / f'img/gen/{name}.jpg'
    assert master.exists(), master
    im = None
    out = []
    W = H = 0
    for w in SLOTS[name]:
        p = V2 / f'img/{name}-{w}.webp'
        if not p.exists() or p.stat().st_mtime < master.stat().st_mtime:
            im = im or Image.open(master).convert('RGB')
            if w > im.width: continue
            im.resize((w, round(im.height * w / im.width)), Image.LANCZOS).save(p, 'WEBP', quality=78, method=6)
        with Image.open(p) as x: W, H = x.size
        out.append((f'img/{name}-{w}.webp', w))
    return ', '.join(f'{u} {w}w' for u, w in out), W, H, out[-1][0]


def SRC(name):
    srcset, w, h, big = slot(name)
    return f'src="{big}" srcset="{srcset}" width="{w}" height="{h}"'


def SRCSET(name):
    srcset, w, h, _ = slot(name)
    return f'srcset="{srcset}" width="{w}" height="{h}"'


def split_name(title):
    year, rest = title.split(' ', 1)
    make = next((m for m in MAKES2 if rest.startswith(m + ' ')), rest.split(' ', 1)[0])
    rest = rest[len(make):].strip()
    model = next((m for m in MODEL2 if rest.startswith(m)), rest.split(' ', 1)[0])
    trim = rest[len(model):].strip()
    if model.isupper() and len(model) > 3: model = model.title()
    return year, make, model, trim


def owners(c):
    n = re.match(r'(\d+)', c['owners'] or '')
    return f"{n.group(1)} owner{'s' if n.group(1) != '1' else ''}" if n else None


def clean_carfax(c):
    """True only where the dealer's own listing text says 'clean Carfax'."""
    return bool(re.search(r'clean carfax', c['desc'] or '', re.I))


def facts(c):
    r = [f"{c['miles']:,} mi"]
    if owners(c): r.append(owners(c).replace(' ', ' '))
    if clean_carfax(c): r.append('Clean Carfax')
    return r


def body(c):
    t = f" {c['title']} "
    hit = [k for k, _, _, keys in BODY if any(x in t for x in keys)]
    assert hit, c['title']
    return hit[0]


def lead(c):
    iid = next((v for k, v in FIRST.items() if k in c['title']), c['img_ids'][0])
    assert (SITE / f'assets/img/{iid}-720.webp').exists(), iid
    return iid


prices = [c['price'] for c in cars]
COUNT = len(cars)
bodies = Counter(body(c) for c in cars)
assert sum(bodies.values()) == COUNT
label = {k: lbl for k, lbl, _, _ in BODY}
short = {k: s for k, _, s, _ in BODY}

# Cards (section 7): the dark "all cars" card (static total, true under any filter), then every car.
cards = [f'<li class="cc cc--all"><a href="https://executivemotorcarz.com/inventory">'
         f'<span class="cc__t">All cars <svg aria-hidden="true"><use href="#i-arrow"/></svg></span>'
         f'<span class="cc__sub">Lake Forest, IL</span>'
         f'<span class="cc__foot"><span class="cc__price">{COUNT}</span>'
         f'<span class="cc__meta">Full inventory, every&nbsp;photo</span></span></a></li>']
for c in cars:
    year, make, model, trim = split_name(c['title'])
    lbl = esc(f"{c['title']}, {money(c['price'])}, {c['miles']:,} miles")
    pos = next((v for k, v in CARD_POS.items() if k in c['title']), CARD_POS_DEFAULT)
    cards.append(
        f'<li class="cc" data-body="{body(c)}"><a href="{esc(c["url"])}" aria-label="{lbl}">'
        f'<span class="cc__img"><img src="../assets/img/{lead(c)}-720.webp" alt="" loading="lazy" decoding="async" width="720" height="540" style="object-position:{pos}"></span>'
        f'<span class="cc__t">{esc(nbh(make))} {esc(nbh(model))} <svg aria-hidden="true"><use href="#i-arrow"/></svg></span>'
        f'<span class="cc__sub">{year}{" · " + esc(nbh(trim)) if trim else ""}</span>'
        f'<span class="cc__foot"><span class="cc__price">{money(c["price"])}</span>'
        f'<span class="cc__meta">{" · ".join(esc(x) for x in facts(c))}</span></span></a></li>')

filters = (f'<button type="button" class="chip chip--f" data-body="all" aria-pressed="true">All <span class="n">{COUNT}</span></button>'
           + ''.join(f'<button type="button" class="chip chip--f" data-body="{k}" aria-pressed="false" aria-label="{esc(label[k])}, {bodies[k]}">'
                     f'{esc(short[k])} <span class="n">{bodies[k]}</span></button>' for k in ORDER))

# Featured stepper (section 3)
slides, circles = [], []
for i, (key, det) in enumerate(FEAT):
    c = next(c for c in cars if key in c['title'])
    cw = Image.open(V2 / f'img/c2-{det}.webp').width
    year, make, model, trim = split_name(c['title'])
    on = ' is-on' if i == 0 else ''
    slides.append(
        f'<li class="slide{on}" data-i="{i}"><h3 class="t-l slide__t">{esc(nbh(make))} {esc(nbh(model))}</h3>'
        f'<p class="byline">{year}{" · " + esc(nbh(trim)) if trim else ""} · <span class="acc">{money(c["price"])}</span></p>'
        f'<p class="body">{" · ".join(esc(x) for x in facts(c)).replace(chr(160) + "mi", chr(160) + "miles", 1)}</p>'
        f'<a class="chip" href="{esc(c["url"])}">View this car<span class="sr">: {esc(c["title"])}</span></a></li>')
    circles.append(f'<img class="{on.strip()}" src="img/c2-{det}.webp" alt="" width="{cw}" height="{cw}"'
                   f'{"" if i == 0 else " loading=\"lazy\""}>')

# Section 2: body-type rail (three dots are the selector) + the swapping image
railbtns = ''.join(
    f'<button type="button" class="rail__b" data-body="{k}" data-n="{bodies[k]}" data-label="{esc(label[k])}" aria-pressed="{"true" if i == 0 else "false"}">'
    f'<span>{esc(label[k])}</span> <span class="n">{bodies[k]}</span></button>' for i, k in enumerate(ORDER))
typeimg = ''.join(f'<img class="{"is-on" if i == 0 else ""}" data-body="{k}" style="object-position:{TYPE_POS[k]}" {SRC(TYPE_IMG[k])} sizes="(max-width: 700px) 86vw, 34vw" alt="" loading="lazy">'
                  for i, k in enumerate(ORDER))

# Section 9 points — counted from the listing text in data/inventory.json; BBB from the BBB profile (read 2026-12-11).
n_carfax = sum(clean_carfax(c) for c in cars)
n_one = sum(1 for c in cars if re.match(r'1[- ]owner', c['owners'] or '', re.I))
# No denominators: a fraction tells the buyer the rest failed. Counts stay computed.
points = [(f'{n_one} one-owner cars in stock', f'Owner count from each car’s listing, as of {DATE.replace(" ", chr(160), 1)}.', None),
          ('Apply for financing online, before you visit', 'One form on our financing page.', 'https://executivemotorcarz.com/financing'),
          ('BBB accredited since 2015', 'Rated A+ by the Better Business Bureau.', None)]
points_html = ''.join(
    f'<li><i aria-hidden="true"></i><h3 class="t-pt">{f"<a href={chr(34)}{u}{chr(34)}>{esc(nbh(h))}</a>" if u else esc(nbh(h))}</h3><p>{esc(p)}</p></li>'
    for h, p, u in points)

# Reviews (section 5) — no relative dates (they go stale)
rv = json.loads((SITE / 'assets/sourced/reviews.json').read_text(encoding='utf-8'))
by = {r['display_name']: r for r in rv['reviews']}
for n in REVIEWS: assert EXCERPT[n] in by[n]['text'], n          # verbatim, or the build stops
reviews = ''.join(f'<li><blockquote><p>“{tail(esc(EXCERPT[n]))}”</p></blockquote>'
                  f'<p class="byline">{esc(n).replace(" ", "&nbsp;")} · Google</p></li>' for n in REVIEWS)

tpl = (V2 / 'src/index.tpl.html').read_text(encoding='utf-8')
tpl = re.sub(r'\{\{SRC:([\w-]+)\}\}', lambda m: SRC(m.group(1)), tpl)
tpl = re.sub(r'\{\{SRCSET:([\w-]+)\}\}', lambda m: SRCSET(m.group(1)), tpl)
k0 = ORDER[0]
out = (tpl.replace('{{COUNT}}', str(COUNT)).replace('{{DATESHORT}}', DATESHORT).replace('{{FEATN}}', f'{len(FEAT):02d}').replace('{{MIN}}', money(min(prices))).replace('{{MAX}}', money(max(prices))).replace('{{DATE}}', DATE)
          .replace('{{GURL}}', esc(GURL)).replace('{{V}}', VERSION)
          .replace('{{CARDS}}', ''.join(cards)).replace('{{FILTERS}}', filters)
          .replace('{{FEAT}}', ''.join(slides)).replace('{{FEATIMG}}', ''.join(circles))
          .replace('{{RAILBTNS}}', railbtns).replace('{{TYPEIMG}}', typeimg).replace('{{TYPE0}}', k0)
          .replace('{{TYPEGO}}', f'View the {bodies[k0]} {label[k0]}')
          .replace('{{POINTS}}', points_html).replace('{{REVIEWS}}', reviews))
assert '{{' not in out, re.findall(r'\{\{[\w:-]+\}\}', out)
(V2 / 'index.html').write_text(out, encoding='utf-8')
print('ok', COUNT, 'cars', dict(bodies), 'clean Carfax', n_carfax, 'one-owner', n_one)
