"""Build site/v3/index.html from site/v3/src/index.tpl.html + site/data/inventory.json + assets/sourced/reviews.json.

Every price, mileage, owner count, flag, link and count is read from the dealer's own listings; nothing is typed by
hand. The build stops (assert) when the inventory is missing or empty, when a walk-around frame is missing, or when a
quoted review sentence is not found verbatim in the source.

Run: python site/v3/src/prep_images.py   (frames, hero, band; once, or when inventory changes)
     python site/v3/src/build.py
"""
import json, html, re, pathlib, sys, datetime
from collections import Counter

SRC = pathlib.Path(__file__).resolve().parent
V3 = SRC.parent
SITE = V3.parent
sys.path.insert(0, str(SRC))
from frames import frames, listing_id  # noqa: E402

VERSION = '74'

inv = json.loads((SITE / 'data/inventory.json').read_text(encoding='utf-8'))
cars = inv['cars']
assert len(cars) > 0, 'inventory.json is empty: nothing ships empty'
SCRAPED = datetime.date.fromisoformat(inv['scraped'])
def fmt(d): return f'{d:%b} {d.day}, {d.year}'


DATE = fmt(SCRAPED)

# Body types (same mapping as v2). A tab whose count is 0 is not rendered.
BODY = [('suv', 'SUVs', ('Defender', 'Cayenne', 'Range Rover', 'SANTA FE', 'Q7', 'RDX', 'Q3', 'Q5', 'X5', 'Escape')),
        ('sedan', 'Sedans', ('M5', 'S-Class', 'S5 Sportback', 'Accord', 'XJL', 'C-Class')),
        ('sport', 'Sports & convertibles', ('911', 'SL-Class', 'Corvette', ' TT '))]
MODEL2 = ('Accord Hybrid', 'Range Rover', 'SANTA FE', 'S5 Sportback', 'Defender 110', 'S-Class', 'SL-Class', 'C-Class')
MAKES2 = ('Land Rover',)
# Cars whose own lead photo (-0) carries the dealer's red "SALE PENDING" ribbon (scan of all 25 leads, feed of Dec 10,
# 2026): never shown as available. Re-check against the live feed before launch.
SALE_PENDING = ('7528484', '7515499')      # BMW M5 CS, Jaguar XJL
GRID = 8                     # cards shown: 8 from 1800px (four across), CSS trims to 6 / 4 / 3 below

# The floor's running order (curated 2026-12-12, from the lead photos). "All" shows FEATURED: the strongest cars shot
# on their own white floor under the sign, light and dark alternating, sports / sedan / SUV mixed. Each body-type tab
# keeps the same logic: featured cars of that type first, then the rest of the floor-shot cars newest first, and the
# cars whose photos are weakest for a first look last (LAST).
FEATURED = ('7515494',   # 2019 Audi S5 Sportback, grey (the 911 Targa 4S moved to the spread below the floor)
            '7526606',   # 2021 Mercedes-Benz S 580, white
            '7488230',   # 2018 Range Rover HSE, blue-grey
            '7511488',   # 2009 Mercedes-Benz SL 550, black
            '7513356',   # 2019 Porsche Cayenne S, silver
            '7511489',   # 2000 Chevrolet Corvette, black
            '7507830',   # 2016 Range Rover Supercharged, white (7 and 8: shown from 1800px, four across)
            '7515500')   # 2000 Porsche 911 Carrera 4, silver
import os as _os  # noqa: E402
if _os.environ.get('FLOOR_STRESS'):          # layout testing only: other cars on the floor
    FEATURED = tuple(_os.environ['FLOOR_STRESS'].split(','))
LAST = ('7528484',       # BMW M5 CS: shot outdoors; its feed's first photo carries a "SALE PENDING" stamp
        '7515499',       # Jaguar XJL: "SALE PENDING" stamp in the feed
        '7530303',       # Honda Accord Hybrid: shot outdoors against a warehouse wall
        '7528837')       # Land Rover Defender: no exterior three-quarter in the feed, only a side profile

GURL = ('https://www.google.com/maps/place/Executive+Motor+Carz/@42.2676841,-87.9031003,17z/data=!4m8!3m7!1s0x880f936782f4f357:'
        '0x5bfc4921f824f3e!8m2!3d42.2676841!4d-87.9031003!9m1!1b1')
BBB = 'https://www.bbb.org/us/il/lake-forest/profile/imported-car-dealers/executive-motor-carz-inc-0654-88360529'

# Reviews: verbatim excerpts; a trim is marked with an ellipsis. The first is the section's lead quote; the rest are the
# rail of cards (round S: every review in reviews.json is used, five in all; none is repeated, none paraphrased).
REVIEWS = (
    ('Marie T.', ('Throughout the process, it never felt like we were being \u201csold\u201d a car.',
                  'It felt more like we were with a friend who knows everything about luxury cars, down to every last detail,')),
    ('Kostiantyn M.', ('I bought a Porsche Cayenne for my wife, and she is extremely happy with the purchase!',
                       'The service was very professional, and they took the time to answer all of our questions and make everything easy.')),
    ('Kay', ('Small shop so you get very personal attention. They contacted me promptly and since I was out of state, they offered a Zoom call to look at the car in detail.',
             'Like buying a car from your knowledgeable cousin.')),
    ('Chris', ('I had a fantastic experience buying my dream car at EMC. Matt was patient, knowledgeable, and transparent. '
               'My paperwork was easy and stress free. I will always remember buying my dream car. I highly recommend this dealership!',)),
    ('irrigatorsllc', ('I bought a rare decked out 2021 Evora Gt from these guys.',
                       'The car was exactly as described. I bought this car sight unseen.')),
    ('Martin D.', ('A fantastic car dealership; I am very happy with my new purchase.',
                   'They offer a selection of high-quality, meticulously maintained vehicles with full Carfax reports at fair prices.',
                   'They gave us time to think and did not push for a sale.')),
    ('j.weber', ('Not only did I get the car I always wanted but the whole experience was a lot of fun and a memorable experience for my wife and I.',)),
    ('JJF', ('In my 35 years of car shopping/buying/selling (roughly 20 cars), I have never gotten the quality of service, clarity and responsiveness I received from EMC.',
             'The car was exactly as explained, no surprises, and no games.')),
    ('Chris Drives Cars', ('Bought a fantastic Porsche 911 Carrera 4 from these guys.',
                           'Some of the most professional people I\u2019ve dealt with, fantastic car, was better quality than I expected and I could not be happier.')),
    ('E Bublitz', ('I made the drive down from WI to view and drive the car and found the vehicle to be even better than expected.',
                   'Arsh was fantastic throughout the process, very responsive, informative, and not pushy, making the purchase a great experience.')),
)

def esc(s): return html.escape(s or '', quote=True)
def money(n): return f'${n:,}'
def nbh(s): return s.replace('-', '‑')            # non-breaking hyphen: "S‑Class" never splits


def tail(s, short=None):                               # no orphan: bind the last two words
    a, _, b = s.rpartition(' ')
    if short and len(b) > short:                       # names: bind only a short last word ("Defender 110")
        return s
    return f'{a}&nbsp;{b}' if a else s


def split_name(title):
    year, rest = title.split(' ', 1)
    make = next((m for m in MAKES2 if rest.startswith(m + ' ')), rest.split(' ', 1)[0])
    rest = rest[len(make):].strip()
    model = next((m for m in MODEL2 if rest.startswith(m)), rest.split(' ', 1)[0])
    trim = rest[len(model):].strip()
    if model.isupper() and len(model) > 3:
        model = model.title()
    return year, make, model, trim


def owners(c):
    n = re.match(r'(\d+)', c['owners'] or '')
    return f"{n.group(1)} owner{'s' if n.group(1) != '1' else ''}" if n else None


def clean_carfax(c):
    """True only where the dealer's own listing text says 'clean Carfax'."""
    return bool(re.search(r'clean carfax', c['desc'] or '', re.I))


def facts(c):
    r = [f"{c['miles']:,}&nbsp;mi"]
    if owners(c): r.append(owners(c).replace(' ', '&nbsp;'))
    if clean_carfax(c): r.append('Clean&nbsp;Carfax')
    if c['serviced']: r.append('Serviced &amp;&nbsp;inspected')
    return r


BODY_ONE = {'suv': 'SUV', 'sedan': 'Sedan', 'convertible': 'Convertible', 'coupe': 'Coupe'}


def specs(c):
    """The card's spec grid: (icon, text, screen-reader label). Only fields the listing has and that are true."""
    r = [('i-miles', f"{c['miles']:,}&nbsp;mi", 'Mileage: ')]
    o = owners(c)
    # one owner is the card's badge, so it is said once; when the badge slot holds "Sale pending", it is a spec instead
    if o and (not o.startswith('1 ') or listing_id(c) in SALE_PENDING):
        r.append(('i-owner', o.replace(' ', '&nbsp;'), 'Owners: '))
    r.append(('i-body', BODY_ONE[body(c)], 'Body: '))
    if clean_carfax(c): r.append(('i-doc', 'Clean&nbsp;Carfax', ''))
    if c['serviced']: r.append(('i-wrench', 'Serviced &amp;&nbsp;inspected', ''))
    return r


def badge(c):
    if listing_id(c) in SALE_PENDING: return ('Sale pending', 'car__badge car__badge--pending')
    o = owners(c)
    if o and o.startswith('1 '): return ('One owner', 'car__badge')
    return None


# The sports cars are split the way the dealer's own inventory classifies them (their vehicle_type filter, fetched
# 2026-12-12: Convertible = Corvette, 911 Carrera 4, SL 550, TT; Coupe = 911 Targa 4S). A new sports car stops the build.
SPORT_SPLIT = {'7511489': 'convertible', '7515500': 'convertible', '7511488': 'convertible', '7513357': 'convertible',
               '7472018': 'coupe'}


def body(c):
    t = f" {c['title']} "
    hit = [k for k, _, keys in BODY if any(x in t for x in keys)]
    assert hit, c['title']
    if hit[0] == 'sport':
        assert listing_id(c) in SPORT_SPLIT, ('classify this sports car in SPORT_SPLIT', c['title'])
        return SPORT_SPLIT[listing_id(c)]
    return hit[0]


def srcset(iid):
    return ', '.join(f'img/car/{iid}-{w}.webp {w}w' for w in (640, 960, 1280))


SIZES = '(min-width: 1800px) calc((min(100vw, 1840px) - 240px - 96px) / 4), (min-width: 1024px) calc((min(100vw, 1840px) - 11vw - 64px) / 3), (min-width: 768px) calc((100vw - 11vw - 24px) / 2), calc(100vw - 40px)'

assert all(any(listing_id(c) == f for c in cars) for f in FEATURED), 'a featured car is no longer in inventory.json'
def rank(c):
    lid = listing_id(c)
    if lid in FEATURED:
        return (0, FEATURED.index(lid))
    if lid in SALE_PENDING:
        return (3, -int(lid))                                  # sale pending: always last, badged
    return (2 if lid in LAST else 1, -int(lid))                # then newest first
cars.sort(key=rank)
COUNT = len(cars)
bodies = Counter(body(c) for c in cars)
assert sum(bodies.values()) == COUNT
label = {'suv': 'SUVs', 'sedan': 'Sedans', 'convertible': 'Convertibles', 'coupe': 'Coupes'}
ORDER = [k for k in ('suv', 'sedan', 'convertible', 'coupe') if bodies[k]]

cards = []
for i, c in enumerate(cars):
    year, make, model, trim = split_name(c['title'])
    lid = listing_id(c)
    fr = frames(c)
    for iid in fr:
        assert (V3 / f'img/car/{iid}-960.webp').exists(), f'missing frame {iid}: run prep_images.py'
    n = i + 1 if i < GRID else 0                                   # position in the "All" filter; 0 = not shown
    eager = i < 3                                                  # first row only
    slides = []
    for j, iid in enumerate(fr):
        if j == 0:
            img = (f'<img src="img/car/{iid}-960.webp" srcset="{srcset(iid)}" sizes="{SIZES}" alt="" width="1280" height="960" '
                   f'decoding="async"{"" if eager else " loading=\"lazy\""}{" fetchpriority=\"high\"" if i == 0 else ""}>')
        else:
            img = f'<img data-srcset="{srcset(iid)}" sizes="{SIZES}" alt="" width="1280" height="960" decoding="async">'
        slides.append(f'<a class="walk__f" href="{esc(c["url"])}" tabindex="-1" aria-hidden="true">{img}</a>')
    segs = ''.join(f'<li{" aria-current=\"true\"" if j == 0 else ""}><span class="sr">Photo {j + 1} of {len(fr)}</span></li>'
                   for j in range(len(fr)))
    name = f'{year} {make} {model}'
    keep = f"{year} {make.replace(' ', chr(160))} {model.replace(' ', chr(160))}"
    bdg = badge(c)
    lbl = f'{c["title"]}, {money(c["price"])}' + (', sale pending' if listing_id(c) in SALE_PENDING else '')
    spec_html = ''.join(f'<li><svg class="ico" aria-hidden="true"><use href="#{ic}"/></svg><span>{f"<span class={chr(34)}sr{chr(34)}>{sr}</span>" if sr else ""}{t}</span></li>'
                        for ic, t, sr in specs(c))
    cards.append(
        f'<li class="car{" car--pending" if lid in SALE_PENDING else ""}" data-body="{body(c)}" data-n="{n}" data-id="{lid}" '
        f'data-make="{esc(make)}" data-model="{esc(model)}" data-price="{c["price"]}" data-year="{year}" style="view-transition-name:c{lid}">'
        f'<div class="walk" data-walk>'
        f'<div class="walk__track">{"".join(slides)}</div>'
        f'<ol class="walk__seg" aria-label="Photos of the {esc(name)}">{segs}</ol>'
        f'{f"<span class={chr(34)}{bdg[1]}{chr(34)}>{bdg[0]}</span>" if bdg else ""}'
        f'</div>'
        f'<div class="car__body">'
        f'<h3 class="car__name"><a class="car__link" href="{esc(c["url"])}" aria-label="{esc(lbl)}" aria-describedby="walkHint">{esc(nbh(keep)).replace(chr(160), '&nbsp;')}</a></h3>'
        f'{f"<p class={chr(34)}car__trim{chr(34)}>{esc(nbh(trim))}</p>" if trim else ""}'
        f'<ul class="car__specs">{spec_html}</ul>'
        f'<div class="car__foot">'
        f'<p class="car__price"><span class="sr">Price </span>{money(c["price"])}</p>'
        f'<span class="car__cta" aria-hidden="true">View this car <span class="car__arrow">→</span></span>'
        f'</div>'
        f'</div></li>')

tabs = (f'<button type="button" class="tab" data-body="all" aria-pressed="true">All <span class="n">{COUNT}</span></button>'
        + ''.join(f'<button type="button" class="tab" data-body="{k}" aria-pressed="false">{esc(label[k])} <span class="n">{bodies[k]}</span></button>'
                  for k in ORDER))
types = '<span class="dot" aria-hidden="true"> · </span>'.join(
    f'<a href="#floor" data-filter="{k}">{esc(label[k]).replace(" ", "&nbsp;")}&nbsp;<span class="n">{bodies[k]}</span></a>' for k in ORDER)

# Reviews
rv = json.loads((SITE / 'assets/sourced/reviews.json').read_text(encoding='utf-8'))
by = {r['display_name']: r for r in rv['reviews']}
REV_COUNT = rv['aggregate']['count']
REV_RATING = f"{rv['aggregate']['rating']:.1f}"
REV_FETCHED = datetime.date.fromisoformat(rv['fetched'])
def excerpt(who, parts):
    src = by[who]['text']
    for p in parts:
        assert p in src, (who, p)
    # Segments that are not adjacent in the source are joined with an ellipsis; the check below refuses a join
    # that drops text without one.
    q = parts[0]
    for prev, nxt in zip(parts, parts[1:]):
        end = src.index(prev) + len(prev)
        gap = src[end:src.index(nxt)]
        assert src.index(nxt) >= end, (who, 'segments out of order')
        q += (' ' if not gap.strip() else ' \u2026 ') + nxt
    for prev, nxt in zip(parts, parts[1:]):
        if src[src.index(prev) + len(prev):src.index(nxt)].strip():
            assert f'{prev} \u2026 {nxt}' in q, (who, 'a cut between segments has no ellipsis')
    lead_cut = not src.lstrip().startswith(parts[0])
    end_cut = not src.rstrip().endswith(parts[-1])
    if q.endswith(','):
        q = q[:-1]
    # A cut mid-sentence is marked; an excerpt that ends on a full sentence needs no trailing mark.
    text = ('\u2026' if lead_cut else '') + q + ('\u2026' if end_cut and not q.endswith(('.', '!', '?')) else '')
    assert by[who]['rating'] == 5, who                     # the star mark on each card is the review's own rating
    return text


STARS = '<p class="rev__stars"><span aria-hidden="true">\u2605\u2605\u2605\u2605\u2605</span><span class="sr">5 out of 5 stars</span></p>'
def rev_src(who): return by[who].get('source', 'Google')
def rev_url(who): return by[who].get('source_url') if rev_src(who) != 'Google' else GURL
def rev_by(who): return f'{esc(who).replace(" ", "&nbsp;")} <span aria-hidden="true">\u00b7</span> {esc(rev_src(who))}, {esc(by[who]["date_label"])}'
assert len({w for w, _ in REVIEWS}) == len(REVIEWS) == len(rv['reviews']), 'every review once'
lw, lp = REVIEWS[0]
REV_LEAD = (f'<figure class="rev__lead">{STARS}<blockquote><p>\u201c{tail(esc(excerpt(lw, lp)))}\u201d</p></blockquote>'
            f'<figcaption class="rev__by">{rev_by(lw)}</figcaption></figure>')
REV_CARDS = ''.join(
    f'<li class="rev__card">{STARS}<blockquote><p>\u201c{tail(esc(excerpt(w, p)))}\u201d</p></blockquote>'
    f'<p class="rev__by">{rev_by(w)}</p>'
    f'<a class="rev__read" href="{esc(rev_url(w))}" aria-label="Read {esc(w)}\u2019s review on {esc(rev_src(w))}">Read on {esc(rev_src(w))} <span aria-hidden="true">\u2192</span></a></li>'
    for w, p in REVIEWS[1:]) + (
    f'<li class="rev__card rev__card--all"><a class="rev__all" href="{esc(GURL)}"><span class="rev__allN">{REV_COUNT} reviews</span>'
    f'<span class="rev__allL">Read them all on Google <span aria-hidden="true">\u2192</span></span></a></li>')

# Make list for the sell form (no claim: a picker, plus "Other").
MAKES = ('Acura', 'Alfa Romeo', 'Aston Martin', 'Audi', 'Bentley', 'BMW', 'Cadillac', 'Chevrolet', 'Ferrari', 'Ford', 'Genesis',
         'GMC', 'Honda', 'Hyundai', 'Infiniti', 'Jaguar', 'Jeep', 'Kia', 'Lamborghini', 'Land Rover', 'Lexus', 'Lincoln',
         'Lotus', 'Maserati', 'McLaren', 'Mercedes-Benz', 'MINI', 'Nissan', 'Porsche', 'Ram', 'Rivian', 'Rolls-Royce',
         'Subaru', 'Tesla', 'Toyota', 'Volkswagen', 'Volvo', 'Other')
YEAR_TOP = SCRAPED.year + 1


def options(values, prefix):
    return ''.join(f'<li role="option" id="{prefix}-{i}" data-value="{esc(v)}" aria-selected="false">{esc(v)}</li>'
                   for i, v in enumerate(values))


years = [str(y) for y in range(YEAR_TOP, 1959, -1)]

# Desktop and landscape hero: the wide floor photo, an archive photo of their showroom (its cars are not current stock,
# so the lead line speaks about the place, not the inventory), graded as a scene in prep_images.py (floor_grade).
HERO_ALT = 'The Executive Motor Carz showroom in Lake Forest: cars on the white floor under the red neon sign (archive photo)'
hero_w = sorted(int(m.group(1)) for p in V3.glob('img/hero-floor-*.webp') if (m := re.fullmatch(r'hero-floor-(\d+)\.webp', p.name)))
assert hero_w, 'run prep_images.py'
HERO_SRCSET = ', '.join(f'img/hero-floor-{w}.webp {w}w' for w in hero_w)
HERO_SRC = f'img/hero-floor-{hero_w[-1]}.webp'
from PIL import Image  # noqa: E402
with Image.open(V3 / HERO_SRC) as im:
    HERO_WH = f'width="{im.width}" height="{im.height}"'

# ---------- the featured spread (round G): one car in depth. Every line of its spec list is a field of its own listing.
SPREAD_ID = '7472018'                      # 2008 Porsche 911 Targa 4S: the highest-priced car not marked sale pending
SPREAD_FRAMES = (('3217376-0', 'front three-quarter, on the floor under the sign'),
                 ('3217376-6', 'rear three-quarter'),
                 ('3217376-20', 'the Targa 4S script on the engine lid'),
                 ('3217376-22', 'Carrera Red leather, seen from the driver’s door'),
                 ('3217376-29', 'steering wheel and instruments'),
                 ('3217376-14', 'the glass roof'))
# round V: the featured card is built from whatever the listing actually has, so any car can be featured. A row is
# emitted only when its field exists and parses; nothing is padded with dashes. FEAT_STRESS=<listing id> builds the
# page with another car featured (its own walk-around photos), for layout testing only.
import os  # noqa: E402
SPREAD_ID = os.environ.get('FEAT_STRESS', SPREAD_ID)
sp = next(c for c in cars if listing_id(c) == SPREAD_ID)
if 'FEAT_STRESS' not in os.environ:
    assert SPREAD_ID not in SALE_PENDING and SPREAD_ID not in FEATURED
s_year, s_make, s_model, s_trim = split_name(sp['title'])


def feat_rows(c):
    """Interior, Exterior, Engine, Transmission (art director's order), each only if the listing has it."""
    rows = []
    col = (c.get('color') or '').strip(' !')
    if col and '/' in col and c['title'] not in col:          # some feeds repeat the title in the colour field: skip it
        ext, inn = [x.strip() for x in col.split('/', 1)]
        if inn:
            rows.append(('Interior', esc(inn[0] + inn[1:].replace(' Natural Leather', ' natural leather'))))
        if ext:
            rows.append(('Exterior', esc(ext.replace('-', ' ', 1) if ext.startswith('GT-') else ext)))
    e = re.search(r'(\d\.\dL [HVIW]\d+)', c.get('desc') or '')
    if e:
        rows.append(('Engine', esc(e.group(1))))
    # The Targa's listing says "five speed manual" while its gear-knob photo shows six: only the word both agree on.
    b = re.search(r'\b(manual|automatic)\b', c.get('desc') or '', re.I)
    if b:
        rows.append(('Transmission', b.group(1).capitalize()))
    return rows


spec_rows = feat_rows(sp)
FEAT_SPECS = ('<dl class="feat__specs">' + ''.join(f'<div><dt>{k}</dt><dd>{v}</dd></div>' for k, v in spec_rows) + '</dl>') if spec_rows else ''   # no list at all when a car has none of the fields
# the listing's 'serviced' flag is a single line above the actions, not a spec row
FEAT_COND = '<p class="feat__cond"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="m5 12.5 4.5 4.5L19 7.5"/></svg>Serviced and inspected</p>' if sp['serviced'] else ''
# the name: year and make on the first line, model and trim on the second; a long name (over 28 characters) is set a step
# smaller and flows freely, so it stays within three lines at every width
FEAT_LONG = len(sp['title']) > 28
FEAT_NAME = (tail(esc(nbh(sp['title']))) if FEAT_LONG else
             f"{s_year} {esc(nbh(s_make))}<br> {tail(esc(nbh(f'{s_model} {s_trim}'.strip())))}")
FEAT_NAME_CLS = ' feat__name--long' if FEAT_LONG else ''
meta = ([f'<span>VIN {esc(sp["vin"])}</span>'] if sp.get('vin') else []) + ([f'<span class="n">{int(sp["miles"]):,}&nbsp;mi</span>'] if sp.get('miles') else [])
FEAT_VIN_P = f'<p class="feat__vin">{"".join(meta)}</p>' if meta else ''     # VIN · mileage, each only if present
FEAT_SIZES = '(min-width: 1280px) 770px, (min-width: 768px) 720px, 100vw'   # round S: the photo is capped by height (styles.css --feat-w)
if 'FEAT_STRESS' in os.environ:      # another car: its own walk-around frames from img/car
    SPREAD_FRAMES = tuple((i, f'photo {n + 1}') for n, i in enumerate(frames(sp)))
    def fsrc(i): return ', '.join(f'img/car/{i}-{w}.webp {w}w' for w in (640, 960, 1280))
    def fone(i): return f'img/car/{i}-960.webp'
    def tsrc(i): return f'img/car/{i}-640.webp'
else:
    def fsrc(i): return ', '.join(f'img/feat/{i}-{w}.webp {w}w' for w in (960, 1440, 2048))
    def fone(i): return f'img/feat/{i}-1440.webp'
    def tsrc(i): return f'img/feat/{i}-t-240.webp'
feat_stage, feat_thumbs = [], []
for j, (i, what) in enumerate(SPREAD_FRAMES):
    alt = f'{sp["title"]}: {what}'
    if j == 0:
        feat_stage.append(f'<img class="feat__f is-on" src="{fone(i)}" srcset="{fsrc(i)}" sizes="{FEAT_SIZES}" width="2048" height="1536" alt="{esc(alt)}" loading="lazy" decoding="async">')
    else:
        feat_stage.append(f'<img class="feat__f" data-srcset="{fsrc(i)}" sizes="{FEAT_SIZES}" width="2048" height="1536" alt="{esc(alt)}" aria-hidden="true" decoding="async">')
    feat_thumbs.append(f'<li><button class="feat__t" type="button" aria-pressed="{"true" if j == 0 else "false"}"{"" if j == 0 else " tabindex=\"-1\""}>'
                       f'<img src="{tsrc(i)}" width="240" height="180" alt="" loading="lazy" decoding="async">'
                       f'<span class="sr">Photo {j + 1} of {len(SPREAD_FRAMES)}: {esc(what)}</span></button></li>')

# ---------- the floor's search bar (round I). Every option comes from the listings, with its count; the button goes to
# the dealer's own inventory search (their GET form #srp_filter on /inventory). Parameters verified 2026-12-12 by
# fetching each one and reading the result set: make[], model[] (every make/model pair below returned that model only),
# vehicle_type[] (Sedan, SUV, Convertible, Coupe), end_price, start_year.
from urllib.parse import quote, urlencode  # noqa: E402
INV = 'https://executivemotorcarz.com/inventory'
MAKE_FILTER = ('Acura', 'Audi', 'BMW', 'Chevrolet', 'Ford', 'Honda', 'Hyundai', 'Jaguar', 'Land Rover', 'Mercedes-Benz',
               'Porsche', 'Volkswagen', 'Volvo')                   # make[] values in their form, captured 2026-12-12
BODY_Q = {'suv': (('vehicle_type[]', 'SUV'),), 'sedan': (('vehicle_type[]', 'Sedan'),),
          'convertible': (('vehicle_type[]', 'Convertible'),), 'coupe': (('vehicle_type[]', 'Coupe'),)}   # their own types
parsed = [(c, *split_name(c['title'])) for c in cars]
mk = Counter(m for _, _, m, _, _ in parsed)
assert sum(mk.values()) == COUNT and all(m in MAKE_FILTER for m in mk), mk
md = Counter((m, d) for _, _, m, d, _ in parsed)
# Shop by make leads with the luxury marques (art director, 2026-12-12), then the rest by count; all makes in stock shown
LUX_FIRST = ('Porsche', 'Mercedes-Benz', 'BMW', 'Land Rover', 'Audi', 'Jaguar', 'Chevrolet', 'Acura')
MAKES_SORTED = sorted(mk.items(), key=lambda kv: (LUX_FIRST.index(kv[0]) if kv[0] in LUX_FIRST else 99, -kv[1], kv[0]))


def opt(oid, value, label, n, q, extra='', pre=''):
    return (f'<li role="option" id="{oid}" data-value="{esc(value)}" data-label="{esc(label)}" data-q="{esc(q)}" data-filter{extra} '
            f'aria-selected="false">{pre}<span class="lb__t">{esc(nbh(label))}</span><span class="lb__n n">{n}</span></li>')


def any_opt(oid, label):
    return (f'<li role="option" id="{oid}" data-value="" data-label="" data-q="" data-filter aria-selected="true">'
            f'<span class="lb__t">{label}</span></li>')


S_MAKE = any_opt('sm-any', 'Any make') + ''.join(opt(f'sm-{i}', m, m, n, urlencode({'make[]': m})) for i, (m, n) in enumerate(MAKES_SORTED))
S_MODEL = any_opt('sd-any', 'Any model') + ''.join(
    opt(f'sd-{i}', d, d, n, urlencode({'model[]': d}), f' data-make="{esc(m)}"', f'<span class="lb__pre">{esc(nbh(m))}</span>')
    for i, ((m, d), n) in enumerate(sorted(md.items())))
S_BODY = any_opt('sb-any', 'Any type') + ''.join(
    opt(f'sb-{k}', k, label[k], bodies[k], urlencode(BODY_Q[k])) for k in ORDER)
# Price: the steps are the dealer's own prices at each fifth of the list, rounded up to the next $5,000, plus the two
# highest prices rounded up to the next $10,000; each is a ceiling some cars really sit under.
prices = sorted(c['price'] for c in cars)
def up(v, step): return -(-v // step) * step
steps = sorted({up(prices[len(prices) * k // 5 - 1], 5000) for k in range(1, 5)} | {up(prices[-3], 10000), up(prices[-2], 10000)})
S_PRICE = any_opt('sp-any', 'Any price') + ''.join(
    opt(f'sp-{v}', str(v), f'Up to {money(v)}', sum(p <= v for p in prices), urlencode({'end_price': v})) for v in steps)
model_years = sorted({int(y) for _, y, _, _, _ in parsed}, reverse=True)
S_YEAR = any_opt('sy-any', 'Any year') + ''.join(
    opt(f'sy-{y}', str(y), f'{y} or newer', sum(int(yy) >= y for _, yy, _, _, _ in parsed), urlencode({'start_year': y})) for y in model_years if sum(int(yy) >= y for _, yy, _, _, _ in parsed) < COUNT)   # the oldest year would equal "Any"

# ---------- Shop by (round I): one tile per body type with a photo of an in-stock car of that type, and one cell per make
# with its marque (Simple Icons 16.40.0, CC0; single colour, scaled to equal optical area via logos/bbox.json).
# Body-type icons: the studio's own silver cut-outs from its Lux Cars build (C:/____WORK/LUX CARS/assets/img/bodytype,
# 170x108 transparent PNG, cropped here to the cars' common bounds, 149x51), illustrative category icons, not photos of stock.
BODY_ICON = {'suv': 'suv', 'sedan': 'sedan', 'convertible': 'sport_convertible', 'coupe': 'coupe'}
for k in ORDER:
    assert (V3 / f'img/bodytype/{BODY_ICON[k]}.png').exists(), k
BODY_SIZE = json.loads((SRC / 'bodytype-sizes.json').read_text())       # each icon cropped to its own car (round M)
BODY_W = max(w for w, _ in BODY_SIZE.values())
SHOP_BODY = ''.join(
    f'<li><a class="shop__tile" href="{INV}?{esc(urlencode(BODY_Q[k]))}" data-filter data-set-body="{k}">'
    f'<span class="shop__media"><img class="shop__car" src="img/bodytype/{BODY_ICON[k]}.png" width="{BODY_SIZE[BODY_ICON[k]][0]}" height="{BODY_SIZE[BODY_ICON[k]][1]}" '
    f'style="--r:{BODY_SIZE[BODY_ICON[k]][0] / BODY_W:.3f}" alt="" loading="lazy" decoding="async"></span>'
    f'<span class="shop__name">{esc(label[k])}</span><span class="shop__n n">{bodies[k]} car{"s" if bodies[k] != 1 else ""}</span></a></li>'
    for k in ORDER)
LOGO = {'Acura': 'acura', 'Audi': 'audi', 'BMW': 'bmw', 'Chevrolet': 'chevrolet', 'Ford': 'ford', 'Honda': 'honda',
        'Hyundai': 'hyundai', 'Jaguar': 'jaguar', 'Land Rover': 'landrover', 'Mercedes-Benz': 'mercedes', 'Porsche': 'porsche'}
bbox_f = SRC / 'logos/bbox.json'
BBOX = json.loads(bbox_f.read_text()) if bbox_f.exists() else {}


LOGO_AREA, LOGO_BOX = 1280, (72, 40)        # px²: every mark covers the same area, contained in one 72x40 box
LOGO_OPTICAL = {'jaguar': 1.3}               # the leaper is a thin silhouette: it needs more area to read at the same weight (checked by eye)


def logo(m):
    f = LOGO[m]
    svg = (SRC / f'logos/{f}.svg').read_text(encoding='utf-8')
    paths = ''.join(re.findall(r'<path [^>]*/>', svg))
    assert paths, f
    x, y, w, h = BBOX[f]                          # the mark's measured bounds (Jaguar: the leaper only, no wordmark)
    a = w / h
    pw, ph = (LOGO_AREA * a) ** .5, (LOGO_AREA / a) ** .5
    o = LOGO_OPTICAL.get(f, 1)
    pw, ph = pw * o, ph * o
    k = min(1, LOGO_BOX[0] / pw, LOGO_BOX[1] / ph)
    return (f'<svg class="shop__logo" viewBox="{x:.3f} {y:.3f} {w:.3f} {h:.3f}" width="{pw * k:.1f}" height="{ph * k:.1f}" '
            f'aria-hidden="true" focusable="false" fill="currentColor">{paths}</svg>')


# ---------- Shop by make (round P, art director): a full-bleed band of marks, no cards, no labels, moving slowly sideways.
# One focusable set (the middle one) between two aria-hidden copies, so the loop is seamless and keyboard users meet each
# make once. Marks at one optical size: equal area inside a 130x46 box (wide marks capped by width); phones scale them.
MAKE_LOOP = ('Porsche', 'Honda', 'Mercedes-Benz', 'Ford', 'BMW', 'Hyundai', 'Land Rover', 'Chevrolet', 'Audi', 'Acura', 'Jaguar')
assert set(MAKE_LOOP) == set(mk), set(MAKE_LOOP) ^ set(mk)       # luxury marques spread through the loop
MK_AREA, MK_BOX = 2300, (130, 46)
MK_GAP, MK_GAP_M, MK_K_M, MK_PAD = 104, 56, .72, 10      # desktop gap, phone gap, phone scale, link padding around a mark
MK_SPEED = 48                                            # px/s, both sizes


def mark(m):
    f = LOGO[m]
    svg = (SRC / f'logos/{f}.svg').read_text(encoding='utf-8')
    paths = ''.join(re.findall(r'<path [^>]*/>', svg))
    x, y, w, h = BBOX[f]
    a = w / h
    pw, ph = (MK_AREA * a) ** .5 * LOGO_OPTICAL.get(f, 1), (MK_AREA / a) ** .5 * LOGO_OPTICAL.get(f, 1)
    k = min(1, MK_BOX[0] / pw, MK_BOX[1] / ph)
    pw, ph = pw * k, ph * k
    return pw, (f'<svg class="mk__logo" viewBox="{x:.3f} {y:.3f} {w:.3f} {h:.3f}" style="--w:{pw:.1f};--h:{ph:.1f}" '
                f'aria-hidden="true" focusable="false" fill="currentColor">{paths}</svg>')


def mk_set(real):
    items = []
    for m in MAKE_LOOP:
        n = mk[m]
        _, svg = mark(m)
        attrs = (f'aria-label="{esc(m)}, {n} car{"s" if n != 1 else ""}"' if real else 'tabindex="-1"')
        items.append(f'<li><a class="mk__a" href="{INV}?{esc(urlencode({"make[]": m}))}" data-filter data-set-make="{esc(m)}" {attrs}>{svg}</a></li>')
    head = '<ul class="mk__set" aria-label="Shop by make">' if real else '<ul class="mk__set" aria-hidden="true">'
    return head + ''.join(items) + '</ul>'


MK_W = sum(mark(m)[0] + 2 * MK_PAD for m in MAKE_LOOP)                 # marks plus their link padding
MK_SET_D = MK_W + len(MAKE_LOOP) * MK_GAP                              # one set, desktop (each set ends with one gap)
MK_SET_M = MK_W * MK_K_M + len(MAKE_LOOP) * (MK_GAP_M + 2 * MK_PAD * (1 - MK_K_M))
SHOP_MAKES = mk_set(False) + mk_set(True) + mk_set(False)
MK_DUR = f'--mk-dur:{MK_SET_D / MK_SPEED:.1f}s;--mk-dur-m:{MK_SET_M / MK_SPEED:.1f}s'

# ---------- the Sell band's picture: a car on the floor today, named with its own price
# (round O2: the Sell band is an illustrative generated image, so it carries no 'Pictured' caption)

# ---------- About: one figure computed from the listings
SERVICED = sum(1 for c in cars if c['serviced'])


# ---------- About statement (round K): only the sourced About copy, every word its own span for the motion layer's
# scrubbed reveal. Real text with real spaces: a screen reader reads one sentence.
STATEMENT_TEXT = 'A boutique dealer of pre‑owned luxury cars in Lake Forest. The car in the listing is the car on our floor.'
STATEMENT = ' '.join(f'<span class="w">{esc(w)}</span>' for w in STATEMENT_TEXT.split(' '))

tpl = (SRC / 'index.tpl.html').read_text(encoding='utf-8')
rep = {
    'COUNT': str(COUNT), 'DATE': DATE, 'V': VERSION, 'GURL': esc(GURL), 'BBB': BBB,
    'CARDS': ''.join(cards), 'TABS': tabs, 'TYPES': types, 'REV_LEAD': REV_LEAD, 'REV_CARDS': REV_CARDS,
    'REV_COUNT': str(REV_COUNT), 'REV_RATING': REV_RATING, 'REV_FETCHED': fmt(REV_FETCHED),
    'YEARS': options(years, 'yr'), 'MAKES': options(MAKES, 'mk'), 'YEAR_TOP': str(YEAR_TOP),
    'FEAT_STAGE': ''.join(feat_stage), 'FEAT_THUMBS': ''.join(feat_thumbs), 'FEAT_SPECS': FEAT_SPECS, 'FEAT_COND': FEAT_COND,
    'FEAT_URL': esc(sp['url']), 'FEAT_NAME': FEAT_NAME, 'FEAT_NAME_CLS': FEAT_NAME_CLS,
    'FEAT_PRICE': money(int(sp['price'])), 'FEAT_VIN_P': FEAT_VIN_P, 'FEAT_TITLE': esc(sp['title']),
    'STATEMENT': STATEMENT,
    'S_MAKE': S_MAKE, 'S_MODEL': S_MODEL, 'S_BODY': S_BODY, 'S_PRICE': S_PRICE, 'S_YEAR': S_YEAR, 'INV': INV,
    'SHOP_BODY': SHOP_BODY, 'SHOP_MAKES': SHOP_MAKES, 'MK_DUR': MK_DUR, 'SERVICED': str(SERVICED),
    'HERO_SRCSET': HERO_SRCSET, 'HERO_ALT': esc(HERO_ALT), 'HERO_SRC': HERO_SRC, 'HERO_WH': HERO_WH,
}
out = re.sub(r'\{\{(\w+)\}\}', lambda m: rep[m.group(1)], tpl)
assert '{{' not in out
(V3 / 'index.html').write_text(out, encoding='utf-8')
print('ok', COUNT, 'cars', dict(bodies), 'date', DATE, 'hero', hero_w)
