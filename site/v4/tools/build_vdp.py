"""v4 · build one page per car (the VDP) from the approved homepage's parts, data/inventory.json (price, miles, photo
ids) and data/vdp.json (the dealer's own specs, description and equipment; tools/scrape_vdp.py). Writes
car-<year-make-model>-<id>.html into site/v4 and points every car card on these pages at its page.
Run from site/v4:  python3 tools/build_vdp.py
"""
import html, json, re
from pathlib import Path

V4 = Path(__file__).resolve().parent.parent
home = (V4 / 'index.html').read_text(encoding='utf-8')
inv = json.loads((V4.parent / 'data/inventory.json').read_text(encoding='utf-8'))
vdp = json.loads((V4 / 'data/vdp.json').read_text(encoding='utf-8'))
esc = lambda s: html.escape(s or '', quote=True)
CDN = 'https://cf-img.autorevo.com'


def cut(a, b, s=home, incl=True):
    i = s.index(a); j = s.index(b, i) + (len(b) if incl else 0)
    return s[i:j]


def cid_of(url): return url.rstrip('/').rsplit('/', 1)[-1]


# ---- the cards as the homepage has them, keyed by the dealer's id
cards = {}
for li in re.findall(r'<li class="car[ "].*?(?=<li class="car[ "]|</ul>\n)', cut('<ul class="cars" id="cars">', '</ul>\n'), re.S):
    cards[re.search(r'data-id="(\d+)"', li).group(1)] = li


def slug(t): return re.sub(r'[^a-z0-9]+', '-', t.lower()).strip('-')


cars = []
for c in inv['cars']:
    cid = cid_of(c['url'])
    li = cards[cid]
    name = html.unescape(re.sub(r'<[^>]+>', '', re.search(r'class="car__link"[^>]*>(.*?)</a>', li, re.S).group(1))).replace('\xa0', ' ')
    trim = re.search(r'<p class="car__trim">(.*?)</p>', li)
    badge = re.search(r'<span class="car__badge([^"]*)">(.*?)</span>', li)
    cars.append(dict(c, cid=cid, li=li, name=name, trim=html.unescape(trim.group(1)) if trim else '',
                     badge=(badge.group(1), badge.group(2)) if badge else None,
                     make=re.search(r'data-make="([^"]*)"', li).group(1), body=re.search(r'data-body="([^"]*)"', li).group(1),
                     file=f"car-{slug(name)}-{cid}.html", **vdp['cars'][cid]))
by_id = {c['cid']: c for c in cars}
FLOOR = ' '.join(c['cid'] for c in cars)     # the cars on the floor: a saved car that has sold is not counted (vdp.js)


def relink(s):
    """every card link to the dealer's car page -> our car page"""
    for c in cars:
        s = s.replace(f'href="{c["url"]}"', f'href="{c["file"]}"')
    return s


# ---- shared parts (as the inventory page builds them)
head0 = cut('<!doctype html>', '</head>')
head0 = re.sub(r'<script>.*?</script>', "<script>document.documentElement.classList.add('js');</script>", head0, flags=re.S)
top = cut('<body>', '<main id="main">', incl=False).replace('<body>', '<body class="vdp">')
top = top.replace('<header class="hdr" id="hdr" data-s="top">', '<header class="hdr" id="hdr" data-s="solid">')


def nav(s):
    s = s.replace('<a href="./" aria-current="page">Home</a>', '<a href="./">Home</a>')
    s = s.replace('<a href="#floor">Inventory</a>', '<a href="inventory.html">Inventory</a>')
    return s.replace('href="#sell"', 'href="./#sell"').replace('href="#financing"', 'href="./#financing"')


top = nav(top)
rest = nav(cut('<!-- 8 · Visit.', '</html>'))
rest = re.sub(r'<script src="(spread|ig|rev)\.js\?v=\d+" defer></script>\n', '', rest)
rest = rest.replace('<script src="motion.js', '<script src="vdp.js?v=6" defer></script>\n<script src="motion.js')

FIRST, LAZY, CUR = ' fetchpriority="high"', ' loading="lazy"', ' aria-current="true"'
# Save and Share (ported from the approved Gold Coast build): stroke icons drawn on the gallery's 24 grid
ICO_SAVE = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6.5 4h11v16L12 16l-5.5 4z"/></svg>'
ICO_SHARE = ('<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="17.5" cy="5.5" r="2.5"/><circle cx="6.5" cy="12" r="2.5"/>'
             '<circle cx="17.5" cy="18.5" r="2.5"/><path d="m8.7 10.7 6.6-3.9M8.7 13.3l6.6 3.9"/></svg>')
SPEC_KEYS = ['Mileage', 'Exterior', 'Interior', 'Engine', 'Transmission', 'Drivetrain']
# Details (under the gallery, above the description; the Gold Coast order): the dealer's facts the panel does not carry,
# in this order, each only where the dealer lists it. Location is always the dealership itself, so it is left out.
DETAIL_KEYS = [('City / Hwy', 'Fuel economy'), ('Title', 'Title'), ('Stock', 'Stock #'), ('VIN', 'VIN')]  # Warranty out (Alex)


def detail(k, v):
    if k == 'City / Hwy':
        m = re.fullmatch(r'(\d+) / (\d+)', v.strip())
        if m:
            return f'{m.group(1)} / {m.group(2)} mpg <span class="vdp__u">city / highway</span>'
        return esc(v)
    return esc(v)


def photos(c):
    base = c['img_base']
    # ten at most (Alex): the dealer's first ten, in its own order
    return [(f'{CDN}/{base}/640x640/{i}-revo.jpg', f'{CDN}/{base}/2048x2048/{i}-revo.jpg') for i in c['img_ids'][:10]]


def more(c):
    """four others, the same make first, then the nearest in price. Four, as on the homepage: the row is four across from
    1800px and three below (the styles hide data-n="4" there), so it is always full, never three cards and a hole."""
    rest_ = [o for o in cars if o['cid'] != c['cid']]
    same = [o for o in rest_ if o['make'] == c['make']]
    near = sorted([o for o in rest_ if o not in same], key=lambda o: abs(o['price'] - c['price']))
    pick = (same + near)[:4]
    out = []
    for n, o in enumerate(pick, 1):
        li = re.sub(r'data-n="\d+"', f'data-n="{n}"', o['li'], count=1)
        li = li.replace(' fetchpriority="high"', ' loading="lazy"')
        li = re.sub(r' style="view-transition-name:[^"]*"', '', li)
        out.append(li)
    title = f'More from {c["make"]}' if same else 'More on the floor'
    if same and len(same) < 4:                 # the title holds for all four (they all show from 1800px)
        title = 'More on the floor'
    return title, ''.join(out)


def page(c):
    spec = dict(c['specs'])
    ph = photos(c)
    n = len(ph)
    alt = f'{c["name"]} {c["trim"]}'.strip()
    share_t = alt                     # the shared title: "2022 BMW M5 CS · Executive Motor Carz"
    slides = ''.join(
        f'<li class="gal__s" id="p{i + 1}"><img src="{lo if i else hi}" srcset="{lo} 640w, {hi} 2048w" '
        f'sizes="(min-width: 1180px) 62vw, 100vw" alt="{esc(alt)}, photo {i + 1} of {n}" width="2048" height="1536" '
        f'decoding="async"{FIRST if i == 0 else LAZY}></li>'
        for i, (lo, hi) in enumerate(ph))
    thumbs = ''.join(
        f'<li><a class="gal__t" href="#p{i + 1}" data-i="{i}"{CUR if i == 0 else ""}>'
        f'<img src="{lo}" alt="" width="160" height="120" loading="lazy" decoding="async"><span class="sr">Photo {i + 1}</span></a></li>'
        for i, (lo, hi) in enumerate(ph))
    # Gallery (GCM's live VDP): its own full-width section after the photos/panel block. Whole rows of four only (ten
    # photos: 8 tiles, two full rows; phones 2 x 4), each opening the viewer at its photo; "View all photos" opens all ten.
    gn = n - n % 4 if n >= 4 else n
    gtiles = ''.join(
        f'<li><button class="gp__t" type="button" data-pv="{i}" aria-label="Photo {i + 1} of {n}, open full screen">'
        f'<img src="{lo}" srcset="{lo} 640w, {hi} 2048w" sizes="(min-width: 768px) 25vw, 50vw" alt="" width="640" height="480" '
        f'loading="lazy" decoding="async"></button></li>'
        for i, (lo, hi) in enumerate(ph[:gn]))
    keyrows = ''.join(f'<div><dt>{k}</dt><dd>{esc(spec[k] + (" mi" if k == "Mileage" else ""))}</dd></div>' for k in SPEC_KEYS if spec.get(k))
    detrows = ''.join(f'<div><dt>{lab}</dt><dd>{detail(k, spec[k])}</dd></div>'
                      for k, lab in DETAIL_KEYS if (spec.get(k) or '').strip())   # the panel already carries the key six
    ps = [p for p in c['desc'].split('\n') if p.strip()]
    # the dealer's opening line is usually the car's name ("2022 BMW M5 CS!"): set as the plate's lead. A first
    # paragraph that is real text (one car opens with 341 characters) stays text.
    paras = ''.join(f'<p{" class=\"vdp__lead\"" if i == 0 and len(p) <= 80 else ""}>{esc(p)}</p>' for i, p in enumerate(ps))
    eq_n = sum(len(g[1]) for _, gs in c['equipment'] for g in gs)
    eq = ''
    for cat, groups in c['equipment']:
        items = ''.join(f'<li>{esc(x)}</li>' for g in groups for x in g[1])
        if items:
            eq += f'<div class="eq__cat"><h3 class="eq__h">{esc(cat)}</h3><ul class="eq__list">{items}</ul></div>'
    badge = ''
    if c['badge']:
        badge = f'<p class="vdp__badge{c["badge"][0].replace("car__badge", "vdp__badge")}">{esc(c["badge"][1])}</p>'
    mt, mcards = more(c)
    price = f'${c["price"]:,}'
    msg = f'Hi, I am interested in the {c["name"]} {c["trim"]} ({price}, VIN {c["vin"]}). Is it still available?'.replace('  ', ' ')
    head = re.sub(r'<title>.*?</title>', f'<title>{esc(c["name"])} {esc(c["trim"])} | {price} | Executive Motor Carz, Lake Forest, IL</title>', head0)
    head = re.sub(r'<meta name="description" content="[^"]*">',
                  f'<meta name="description" content="{esc(c["name"])} {esc(c["trim"])}, {c["miles"]:,} miles, {price}. {len(ph)} photos, specs and equipment at Executive Motor Carz in Lake Forest, IL.">', head)
    head = head.replace('</head>', f'<link rel="preload" as="image" href="{ph[0][1]}" imagesrcset="{ph[0][0]} 640w, {ph[0][1]} 2048w" imagesizes="(min-width: 1180px) 62vw, 100vw">\n</head>')
    main = f'''<main id="main">

  <!-- VDP · {esc(c["name"])}. Every photo the dealer lists, the facts it publishes, one way to act. Built by tools/build_vdp.py. -->
  <section class="vdp__top" aria-labelledby="car-h">
    <div class="wrap">
      <!-- the saved cars are one link away from any car page: inventory.html?saved opens the floor on them (vdp.js shows it) -->
      <div class="vdp__back"><a class="lnk" href="inventory.html"><span aria-hidden="true">←</span> All cars on the floor</a><a class="lnk vdp__saved" href="inventory.html?saved" data-saved-link data-floor="{FLOOR}" hidden><span>Saved cars (<span data-saved-n>0</span>)</span> <span aria-hidden="true">→</span></a></div>
      <div class="vdp__grid">
        <div class="gal" data-gal>
          <div class="gal__view">
            <ul class="gal__track" tabindex="0" aria-label="Photos of the {esc(alt)}, {n} photos. Use the arrow keys to move.">{slides}</ul>
            <!-- the photo's controls, top right in one row: Save (kept in this browser by the dealer's stock id; inventory.html
                 filters on it), Share (the system sheet, or the address copied), full screen. The copy status opens to their
                 left. Top right, because the dealer bakes ribbons ("Sale pending") into the first photo's top left corner.
                 Before the arrows, so the keys follow the eye. Shown by vdp.js; without scripts, not at all. -->
            <div class="gal__acts">
              <p class="gal__say" role="status" aria-live="polite"></p>
              <button class="gal__act" type="button" data-save="{c["cid"]}" aria-pressed="false">{ICO_SAVE}<span class="gal__actT"><span class="gal__off">Save</span><span class="gal__on">Saved</span></span><span class="sr"> the {esc(share_t)}</span></button>
              <button class="gal__act" type="button" data-share="{c["file"]}" data-title="{esc(share_t)} · Executive Motor Carz">{ICO_SHARE}<span class="gal__actT">Share</span><span class="sr"> the {esc(share_t)}</span></button>
              <button class="gal__full" type="button" hidden><span class="sr">View photos full screen</span><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/></svg></button>
            </div>
            <button class="gal__btn gal__btn--prev" type="button" hidden><span class="sr">Previous photo</span><svg viewBox="0 0 24 24" aria-hidden="true"><path d="m15 6-6 6 6 6"/></svg></button>
            <button class="gal__btn gal__btn--next" type="button" hidden><span class="sr">Next photo</span><svg viewBox="0 0 24 24" aria-hidden="true"><path d="m9 6 6 6-6 6"/></svg></button>
            <p class="gal__pos" aria-hidden="true"><span data-pos>1</span> / {n}</p>
          </div>
          <ul class="gal__thumbs" aria-label="All photos">{thumbs}</ul>
        </div>
        <dialog class="pv" aria-label="Photos of the {esc(alt)}">
          <ul class="pv__track" tabindex="0"></ul>
          <p class="pv__pos" aria-live="polite"><span data-lbpos>1</span> / {n}</p>
          <button class="pv__btn pv__btn--prev" type="button"><span class="sr">Previous photo</span><svg viewBox="0 0 24 24" aria-hidden="true"><path d="m15 6-6 6 6 6"/></svg></button>
          <button class="pv__btn pv__btn--next" type="button"><span class="sr">Next photo</span><svg viewBox="0 0 24 24" aria-hidden="true"><path d="m9 6 6 6-6 6"/></svg></button>
          <button class="pv__x" type="button"><span class="sr">Close full screen</span><svg viewBox="0 0 24 24" aria-hidden="true"><path d="m6 6 12 12M18 6 6 18"/></svg></button>
        </dialog>
        <aside class="vdp__panel" aria-labelledby="car-h">
          {badge}
          <h1 class="vdp__h" id="car-h">{esc(c["name"])}</h1>
          {f'<p class="vdp__trim">{esc(c["trim"])}</p>' if c["trim"] else ''}
          <p class="vdp__price"><span class="sr">Price </span>{price}</p>
          <dl class="vdp__key">{keyrows}</dl>
          <p class="vdp__cfx"><img src="img/carfax.svg" width="123" height="24" alt="CARFAX"></p>
          <div class="vdp__acts">
            <a class="btn btn--red" href="#ask">Ask about this car</a>
            <a class="btn btn--line" href="tel:+18475493333">Call (847) 549&#8209;3333</a>
          </div>
          <p class="vdp__fin"><a class="lnk lnk--d" href="./#financing">Financing options <span aria-hidden="true">→</span></a></p>
        </aside>
        <!-- under the gallery, beside the panel (which stays in view down the column): the facts, the dealer's own
             words, then the full equipment list (folded). The panel comes first on tablets and phones. -->
        <div class="vdp__main">
          {f'<section class="vdp__sec" aria-labelledby="det-h"><h2 class="vdp__h2" id="det-h">Details</h2><dl class="vdp__plate vdp__det">{detrows}</dl></section>' if detrows else ''}
          {f'<section class="vdp__sec" aria-labelledby="desc-h"><h2 class="vdp__h2" id="desc-h">About this car</h2><div class="vdp__plate vdp__desc">{paras}</div></section>' if paras else ''}
          {f"""<section class="vdp__sec" aria-labelledby="eq-h"><h2 class="vdp__h2" id="eq-h">Installed equipment</h2>
            <details class="vdp__plate eq">
              <summary class="eq__sum"><span class="eq__n">{eq_n} items</span><span class="eq__t"><span class="eq__off">Show the list</span><span class="eq__on">Hide the list</span></span><svg class="eq__chev" viewBox="0 0 24 24" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg></summary>
              <div class="eq__body">{eq}</div>
            </details>
          </section>""" if eq else ''}
        </div>
      </div>
    </div>
  </section>

  <!-- Gallery: the photos as whole rows of four, full width; each opens the full-screen viewer at its photo, the button opens
       all of them. Without scripts the section is hidden: the photo track above already carries every photo. -->
  <section class="gp" aria-labelledby="gp-h">
    <div class="wrap">
      <div class="floor__head gp__head">
        <div><p class="gp__kick">{n} photos</p><h2 class="h2" id="gp-h">Gallery</h2></div>
        <button class="btn btn--line gp__all" type="button" data-pv="0">View all photos <span aria-hidden="true">→</span></button>
      </div>
      <ul class="gp__grid">{gtiles}</ul>
    </div>
  </section>

  <!-- Ask: no lead endpoint yet (the dealer's own form is a modal on their platform). Until it is wired, sending opens the
       visitor's email with the message filled in (vdp.js); without scripts the form posts nowhere and the phone stays. -->
  <section class="ask" id="ask" aria-labelledby="ask-h">
    <div class="wrap ask__grid">
      <div class="ask__copy">
        <h2 class="h2" id="ask-h">Ask about this&nbsp;car.</h2>
        <p class="ask__car">{esc(c["name"])} {esc(c["trim"])} · {price}</p>
        <p class="ask__or">Or call <a href="tel:+18475493333">(847) 549&#8209;3333</a></p>
      </div>
      <form class="ask__form" action="mailto:sales@executivemotorcarz.com" method="get" data-to="sales@executivemotorcarz.com" data-subject="{esc(c["name"])} {esc(c["trim"])} ({price})">
        <div class="fld"><label class="fld__l" for="aName">Name</label><input class="fld__i" id="aName" name="name" autocomplete="name" required></div>
        <div class="ask__two">
          <div class="fld"><label class="fld__l" for="aEmail">Email</label><input class="fld__i" id="aEmail" name="email" type="email" autocomplete="email" required></div>
          <div class="fld"><label class="fld__l" for="aPhone">Phone <span class="ask__opt">optional</span></label><input class="fld__i" id="aPhone" name="phone" type="tel" autocomplete="tel"></div>
        </div>
        <div class="fld"><label class="fld__l" for="aMsg">Message</label><textarea class="fld__i ask__msg" id="aMsg" name="body" rows="4">{esc(msg)}</textarea></div>
        <button class="btn btn--red ask__go" type="submit">Send</button>
        <p class="ask__note" role="status" aria-live="polite"></p>
      </form>
    </div>
  </section>

  <section class="vdp__more floor" aria-labelledby="more-h">
    <div class="wrap">
      <div class="floor__head"><h2 class="h2" id="more-h">{mt}.</h2><a class="lnk lnk--d" href="inventory.html">All cars on the floor <span aria-hidden="true">→</span></a></div>
      <ul class="cars">{mcards}</ul>
    </div>
  </section>

  '''
    return relink(head + '\n' + top + main + rest + '\n')


for c in cars:
    (V4 / c['file']).write_text(page(c), encoding='utf-8')
print(len(cars), 'car pages, e.g.', cars[0]['file'])
json.dump({c['cid']: c['file'] for c in cars}, open(V4 / 'data/car-pages.json', 'w'), indent=1)
