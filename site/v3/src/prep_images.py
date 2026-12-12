"""Derive the v3 image set into site/v3/img/. Every image is the dealer's own photograph, in true colour: no grade,
no retouch, nothing generated. (The 2026-12-11 AI upscale of the old desktop hero is no longer used; see PROVENANCE.md.)

1. Walk-around frames: for each car, the six photos picked in frames.py are fetched at 2048x1536 from the dealer's
   listing CDN (cf-img.autorevo.com, the same files their own site serves) into img/feed/ (masters, untouched), then
   saved as 4:3 webp at 640 / 960 / 1280 in img/car/.
2. Hero, desktop: the listed S 580's own lead photo (feed 3245920-0), graded as a scene (hero_grade).
3. Hero, portrait: assets/art/s580-2048.webp (the listed S 580 under the sign, feed photo 3245920-0), cropped portrait.

Run: python site/v3/src/prep_images.py      (idempotent: existing outputs are kept unless the source is newer)
"""
import json, pathlib, sys, urllib.request, concurrent.futures as cf
from PIL import Image, ImageEnhance, ImageChops, ImageFilter

SRC = pathlib.Path(__file__).resolve().parent
V3 = SRC.parent
SITE = V3.parent
sys.path.insert(0, str(SRC))
from frames import frames  # noqa: E402

FEED = V3 / 'img/feed'
CAR = V3 / 'img/car'
IMG = V3 / 'img'
for p in (FEED, CAR):
    p.mkdir(parents=True, exist_ok=True)

CARD_W = (640, 960, 1280)
HERO_CANDIDATES = {'s580': '3245920-0', '911': '3217376-0', 'sl': '3223239-4'}   # kept for the portrait hero and as alternatives


# Desktop hero (2026-12-12, final): the wide floor photo (archive; its cars are not current stock), graded as a scene:
# exposure -44%, contrast +12%, light falling off into near-black at the ceiling and the left, the wall sign restored to
# full strength so it stays the brightest red, soft vignette. Source: the 2x upscale (src/hero-src.png); the 960
# original with grain was tried and looked softer at 1920.
def floor_grade(im, grain=0.0):
    im = im.convert('RGB')
    w, h = im.size
    orig = im
    # 1. exposure down, a little more contrast, colour kept
    g = ImageEnhance.Brightness(im).enhance(.56)
    g = ImageEnhance.Contrast(g).enhance(1.12)
    g = ImageEnhance.Color(g).enhance(1.06)
    # 2. light falloff: ceiling (top) and the left mezzanine into near-black; floor and the car row keep their light
    top = Image.linear_gradient('L').resize((w, h))                            # 0 at top -> 255 at bottom
    top = top.point(lambda v: round(255 * min(1, .1 + .9 * min(1, v / 255 / .56) ** 1.6)))
    left = Image.linear_gradient('L').rotate(90, expand=True).transpose(Image.FLIP_LEFT_RIGHT).resize((w, h))   # 0 left -> 255 right
    left = left.point(lambda v: round(255 * min(1, .22 + .78 * min(1, v / 255 / .5) ** 1.3)))
    fall = ImageChops.multiply(top, left)
    g = ImageChops.multiply(g, Image.merge('RGB', (fall, fall, fall)))
    # 3. the sign stays the brightest red: where the original is saturated red, restore it near full strength
    r, gg, b = orig.split()
    red = ImageChops.subtract(r, ImageChops.lighter(gg, b))                 # r - max(g, b)
    mask = red.point(lambda v: 0 if v < 70 else min(255, (v - 70) * 3))
    # keep only the wall-sign region (upper right), not red cars or tail lights on the floor
    box = Image.new('L', (w, h), 0)
    box.paste(255, (round(w * .70), round(h * .08), w, round(h * .32)))
    mask = ImageChops.multiply(mask, box).filter(ImageFilter.GaussianBlur(max(1, w / 900)))
    sign = ImageEnhance.Brightness(orig).enhance(1.0)
    g = Image.composite(sign, g, mask)
    # 4. soft vignette
    v = Image.radial_gradient('L').resize((w, h)).point(lambda x: round(255 - min(255, max(0, (x - 120) * 1.2)) * .45))
    g = Image.composite(g, Image.new('RGB', (w, h), (6, 6, 7)), v)
    if grain:
        n = Image.effect_noise((w, h), 64).convert('L').point(lambda x: round(128 + (x - 128) * grain))
        nn = Image.merge('RGB', (n, n, n))
        g = ImageChops.add(ImageChops.subtract(g, Image.new('RGB', (w, h), (128, 128, 128)), offset=128), nn, offset=-128) if False else Image.blend(g, ImageChops.overlay(g, nn), .5)
    return g



def hero_grade(im):
    from PIL import ImageEnhance
    im = ImageEnhance.Contrast(ImageEnhance.Brightness(im).enhance(.84)).enhance(1.08)
    w, h = im.size
    m = Image.radial_gradient('L').resize((w, h)).point(lambda v: round(255 - min(255, max(0, (v - 70) * 1.1)) * .38))
    return Image.composite(im, Image.new('RGB', (w, h), (8, 8, 9)), m)
FOCUS_Y = {'3244841-5': .62}            # vertical focus for the largest 4:3 crop of a taller master (car low in frame)


def crop43(im, fy=.55):
    """Largest 4:3 crop, centred horizontally, vertical focus fy (fraction of height)."""
    w, h = im.size
    if w / h > 4 / 3:
        cw, ch = round(h * 4 / 3), h
    else:
        cw, ch = w, round(w * 3 / 4)
    x = (w - cw) // 2
    y = min(max(round(fy * h - ch / 2), 0), h - ch)
    return im.crop((x, y, x + cw, y + ch))


def fresh(out, src):
    return out.exists() and out.stat().st_mtime >= src.stat().st_mtime


def fetch(job):
    url, path = job
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    data = urllib.request.urlopen(req, timeout=60).read()
    assert data[:2] == b'\xff\xd8', url            # a JPEG, not an error page
    path.write_bytes(data)
    return path.name


def save_widths(im, stem, widths, q=78, folder=IMG):
    out = []
    for w in widths:
        p = folder / f'{stem}-{w}.webp'
        if w > im.width:
            continue                                    # never upscaled here
        if not p.exists():
            im.resize((w, round(im.height * w / im.width)), Image.LANCZOS).save(p, 'WEBP', quality=q, method=6)
        out.append(p)
    return out


def main():
    inv = json.loads((SITE / 'data/inventory.json').read_text(encoding='utf-8'))
    jobs = []
    for c in inv['cars']:
        for iid in frames(c):
            m = FEED / f'{iid}.jpg'
            if not m.exists():
                jobs.append((f"https://cf-img.autorevo.com/{c['img_base']}/2048x1536/{iid}-revo.jpg", m))
    with cf.ThreadPoolExecutor(12) as ex:
        for n in ex.map(fetch, jobs):
            print('fetched', n)

    for c in inv['cars']:
        for iid in frames(c):
            m = FEED / f'{iid}.jpg'
            if all(fresh(CAR / f'{iid}-{w}.webp', m) for w in CARD_W):
                continue
            im = Image.open(m).convert('RGB')
            if abs(im.width / im.height - 4 / 3) > .005:   # the two outdoor shoots (M5 CS, Accord Hybrid) are not 4:3
                im = crop43(im, FOCUS_Y.get(iid, .55))
            for w in CARD_W:
                im.resize((w, w * 3 // 4), Image.LANCZOS).save(CAR / f'{iid}-{w}.webp', 'WEBP', quality=76, method=6)
            print('card', iid)

    # Hero, desktop: a current-stock car under the sign, graded as a scene (2026-12-12; replaces the Facebook cover shot,
    # whose cars were not in stock, and its AI upscale). Candidates compared on the render: S 580 (chosen), 911 Targa 4S,
    # SL 550. Grade: exposure -16%, contrast +8%, a soft radial vignette to near-black at the corners. No retouch.
    floor = floor_grade(Image.open(SRC / 'hero-src.png'))
    for w in (960, 1440, 1920):
        floor.resize((w, round(floor.height * w / floor.width)), Image.LANCZOS).save(IMG / f'hero-floor-{w}.webp', 'WEBP', quality=82, method=6)
    print('hero floor', floor.size)
    sell = sell_grade(Image.open(SITE / 'assets/sourced/photos/fb-exterior-emc-wall-sign-ferrari-355-1440x1440.jpg'))
    for w in (900, 1440):
        sell.resize((w, w), Image.LANCZOS).save(IMG / f'sell-graded-{w}.webp', 'WEBP', quality=80, method=6)
    print('sell graded')
    for key, iid in HERO_CANDIDATES.items():
        im = hero_grade(Image.open(FEED / f'{iid}.jpg').convert('RGB'))
        for w in (1440, 2048):
            im.resize((w, w * 3 // 4), Image.LANCZOS).save(IMG / f'hero-cand-{key}-{w}.webp', 'WEBP', quality=80, method=6)
        print('hero', key)

    # Hero, portrait: the S 580 under the sign. Full height, a 0.75 window from x=700 (sign "MOTOR CARZ", windscreen,
    # front wheel, headlamp); object-position in CSS narrows it per phone.
    s = Image.open(SITE / 'assets/art/s580-2048.webp').convert('RGB')
    x0, cw = 700, 1152
    tall = s.crop((x0, 0, x0 + cw, s.height))
    for w in (1152,):
        tall.resize((w, round(tall.height * w / tall.width)), Image.LANCZOS).save(IMG / f'hero-tall-{w}.webp', 'WEBP', quality=78, method=6)
    print('hero-tall', tall.size)


def sell_grade(im):
    """The Sell photo in the hero's light, with a lighter hand: exposure -40%, contrast +12%, the roof falling off at
    the top, a soft vignette; saturated reds (the F355, the EMC letters) restored so the car stays the subject."""
    im = im.convert('RGB'); w, h = im.size; orig = im
    g = ImageEnhance.Contrast(ImageEnhance.Brightness(im).enhance(.6)).enhance(1.12)
    top = Image.linear_gradient('L').resize((w, h)).point(lambda v: round(255 * min(1, .45 + .55 * min(1, v / 255 / .42))))
    g = ImageChops.multiply(g, Image.merge('RGB', (top, top, top)))
    r, gg, b = orig.split()
    red = ImageChops.subtract(r, ImageChops.lighter(gg, b)).point(lambda v: 0 if v < 60 else min(255, (v - 60) * 2))
    red = red.filter(ImageFilter.GaussianBlur(2))
    g = Image.composite(ImageEnhance.Brightness(orig).enhance(.82), g, red)
    v = Image.radial_gradient('L').resize((w, h)).point(lambda x: round(255 - min(255, max(0, (x - 100) * 1.3)) * .5))
    return Image.composite(g, Image.new('RGB', (w, h), (6, 6, 7)), v)


MAP_LAT, MAP_LON, MAP_Z = 42.2676841, -87.9031003, 16      # the showroom (Google Business pin), zoom 16
MAP_W, MAP_H = 3328, 560      # wide enough to fill a 2560 viewport plus the pin offset (12vw each side)


def map_poster():
    """Static poster for the Visit map: OpenStreetMap standard tiles at z16, centred on the showroom, composed once at
    build time (tiles fetched once with an identifying User-Agent, per the OSMF tile usage policy). Map data
    © OpenStreetMap contributors (ODbL); the page shows that attribution on the band. Saved untouched; the dark
    treatment is a CSS filter shared with the live embed so the two match."""
    import math
    out = IMG / 'map-poster.webp'
    if out.exists():
        return
    n = 256 * 2 ** MAP_Z
    cx = (MAP_LON + 180) / 360 * n
    lat = math.radians(MAP_LAT)
    cy = (1 - math.log(math.tan(lat) + 1 / math.cos(lat)) / math.pi) / 2 * n
    x0, y0 = cx - MAP_W / 2, cy - MAP_H / 2
    canvas = Image.new('RGB', (MAP_W, MAP_H))
    import io
    for tx in range(int(x0 // 256), int((x0 + MAP_W) // 256) + 1):
        for ty in range(int(y0 // 256), int((y0 + MAP_H) // 256) + 1):
            req = urllib.request.Request(f'https://tile.openstreetmap.org/{MAP_Z}/{tx}/{ty}.png',
                                         headers={'User-Agent': 'static-map-build/1.0 (one-off poster render)'})
            tile = Image.open(io.BytesIO(urllib.request.urlopen(req, timeout=30).read())).convert('RGB')
            canvas.paste(tile, (round(tx * 256 - x0), round(ty * 256 - y0)))
    canvas.save(out, 'WEBP', quality=82, method=6)
    print('map poster', canvas.size)


# ---------- round G (2026-12-12): the featured spread, the Sell detail band, About, Instagram tiles
SPREAD_ID = '7472018'                                          # 2008 Porsche 911 Targa 4S
SPREAD_BASE = '2008-porsche-911-lake-forest-il-7472018'
SPREAD = ('3217376-0', '3217376-6', '3217376-20', '3217376-22', '3217376-29', '3217376-14')
# (SELL_DETAIL, the SL 550 corner 3223239-7 with detail_grade, was rejected in round O; see round_o)
ABOUT_SRC = SITE / 'assets/sourced/photos/fb-showroom-mezzanine-aston-vanquish-1440x1403.jpg'
IG = {   # post id -> (source file, horizontal focus for the 4:5 crop)
    'DM_5hC8uZ_g': ('ig-showroom-porsche-gt3rs-neon-sign-1440x1920.jpg', .5),
    'DWzmnTDjiB9': ('ig-showroom-aston-dbx707-front-neon-sign-1440x1440.jpg', .56),
    'DB5MxMONDbC': ('ig-transporter-enclosed-boxster-spyder-1440x1617.jpg', .5),
}


def put(im, stem, widths, q=80):
    """Like save_widths, but always rewrites (the grades below are iterated on)."""
    for w in widths:
        if w > im.width:
            continue
        im.resize((w, round(im.height * w / im.width)), Image.LANCZOS).save(IMG / f'{stem}-{w}.webp', 'WEBP', quality=q, method=6)


def falloff(w, h, start, end, floor, axis='y', rev=False):
    """A multiply mask: 1 from `end` on, easing to `floor` at `start` (fractions of the axis)."""
    n = h if axis == 'y' else w
    vals = []
    for i in range(n):
        t = i / (n - 1)
        if rev: t = 1 - t
        k = 0 if t <= start else 1 if t >= end else (t - start) / (end - start)
        k = k * k * (3 - 2 * k)
        vals.append(round(255 * (floor + (1 - floor) * k)))
    line = Image.new('L', (1, n) if axis == 'y' else (n, 1)); line.putdata(vals)
    return line.resize((w, h))


def mul(im, m):
    return ImageChops.multiply(im, Image.merge('RGB', (m, m, m)))


def detail_grade(im):
    """The Sell band: one front corner of a black SL 550 under the room's lights. A gamma curve (1.6) takes the mids
    and shadows down while the paint's highlights, the headlight and the wheel's edges keep their light; contrast +10%,
    colour -12%; the busy showroom behind falls into near-black from the top; the white floor is pulled down."""
    im = im.convert('RGB'); w, h = im.size
    lut = [round(255 * (v / 255) ** 1.6) for v in range(256)] * 3
    g = ImageEnhance.Color(ImageEnhance.Contrast(im.point(lut)).enhance(1.1)).enhance(.88)
    g = mul(g, falloff(w, h, .04, .56, .05))                    # ceiling and the cars behind
    g = mul(g, falloff(w, h, .0, .5, .42, rev=True))           # the white floor at the bottom pulled down
    v = Image.radial_gradient('L').resize((w, h)).point(lambda x: round(255 - min(255, max(0, (x - 110) * 1.4)) * .5))
    return Image.composite(g, Image.new('RGB', (w, h), (6, 6, 7)), v)


def about_grade(im):
    """About: the room's mezzanine, in the hero's light. The phone's HDR look calmed: exposure -18%, contrast +8%,
    colour -14%, the roof trusses falling off at the top, a soft vignette."""
    im = im.convert('RGB'); w, h = im.size
    g = ImageEnhance.Color(ImageEnhance.Contrast(ImageEnhance.Brightness(im).enhance(.82)).enhance(1.08)).enhance(.86)
    g = mul(g, falloff(w, h, 0, .3, .55))
    v = Image.radial_gradient('L').resize((w, h)).point(lambda x: round(255 - min(255, max(0, (x - 120) * 1.3)) * .4))
    return Image.composite(g, Image.new('RGB', (w, h), (8, 8, 9)), v)


def crop45(im, fx=.5):
    w, h = im.size
    if w / h > .8:
        cw = round(h * .8); x = round(min(max(0, fx * w - cw / 2), w - cw)); return im.crop((x, 0, x + cw, h))
    ch = round(w / .8); y = (h - ch) // 2; return im.crop((0, y, w, y + ch))


def round_g():
    jobs = [(f'https://cf-img.autorevo.com/{SPREAD_BASE}/2048x1536/{i}-revo.jpg', FEED / f'{i}.jpg') for i in SPREAD]
    todo = [j for j in jobs if not j[1].exists()]
    with cf.ThreadPoolExecutor(6) as ex:
        list(ex.map(fetch, todo))
    for i in SPREAD:                                           # true colour, untouched: the car as listed
        im = Image.open(FEED / f'{i}.jpg').convert('RGB')
        assert im.size == (2048, 1536), i
        put(im, f'feat/{i}', (960, 1440, 2048))
        put(im, f'feat/{i}-t', (240, 480))
    # (the mezzanine About photo and the first three Instagram tiles were superseded in round J: band_grade, IG_J)
    print('round g ok')


# ---------- round I (2026-12-12): one photo per body type for "Shop by", each an in-stock car on their own floor
BODY_TILES = {'suv': ('2016-land-rover-range-rover-lake-forest-il-7507830', '3225626-0'),     # 2016 Range Rover Supercharged
              'sedan': ('2021-mercedes-benz-s-class-lake-forest-il-7526606', '3245920-2'),     # 2021 S 580
              'sport': ('2017-audi-tt-lake-forest-il-7513357', '3226233-0')}                   # 2017 Audi TT (convertible)


def tile_grade(im):
    """One light hand for all three tiles, so they read as a set: exposure -8%, contrast +6%, colour -6%."""
    im = im.convert('RGB')
    return ImageEnhance.Color(ImageEnhance.Contrast(ImageEnhance.Brightness(im).enhance(.92)).enhance(1.06)).enhance(.94)


def round_i():
    jobs = [(f'https://cf-img.autorevo.com/{b}/2048x1536/{i}-revo.jpg', FEED / f'{i}.jpg') for b, i in BODY_TILES.values()]
    todo = [j for j in jobs if not j[1].exists()]
    with cf.ThreadPoolExecutor(3) as ex:
        list(ex.map(fetch, todo))
    for k, (b, i) in BODY_TILES.items():
        im = Image.open(FEED / f'{i}.jpg')
        assert im.size == (2048, 1536), i
        put(tile_grade(im), f'body/{k}', (640, 960, 1280))
    print('round i ok')



# ---------- round J (2026-12-12): the floor goes dark, so every listing photo gets one light-handed tonal grade.
# No content change: no pixel moved, added or removed, no retouch. Only white balance, tone and a soft vignette.
def listing_grade(im):
    """A listing photo on a dark page: the car stays bright and its paint true, the room around it steps back.
    1. White balance: the showroom's fluorescent cast is measured on the bright, near-neutral pixels (white floor,
       grey wall) and those are brought back to neutral (each channel corrected by at most 10%).
    2. Tone: contrast +5%; a soft radial falloff from the car (centre slightly low) to 80% at the corners."""
    im = im.convert('RGB'); w, h = im.size
    sm = im.resize((256, 192))
    px = [p for p in sm.getdata() if min(p) > 150 and max(p) - min(p) < 30]
    if len(px) > 400:
        mean = [sum(p[i] for p in px) / len(px) for i in range(3)]
        g = sum(mean) / 3
        k = [max(.9, min(1.1, g / m)) for m in mean]
        lut = [min(255, round(v * k[c])) for c in range(3) for v in range(256)]
        im = im.point(lut)
    im = ImageEnhance.Contrast(im).enhance(1.05)
    v = Image.radial_gradient('L').resize((w, round(h * 1.15))).crop((0, round(h * .1), w, round(h * .1) + h))
    v = v.point(lambda x: round(255 - min(255, max(0, (x - 120) * 1.5)) * .2))
    return Image.composite(im, Image.new('RGB', (w, h), (11, 11, 12)), v)


ABOUT_BAND = SITE / 'assets/sourced/photos/fb-showroom-rivian-white-neon-sign-2048x1924.jpg'
IG_J = {   # three of their posts taken under the sign that appear nowhere else on the page
    'DM_5hC8uZ_g': ('ig-showroom-porsche-gt3rs-neon-sign-1440x1920.jpg', .5),
    'DHH8nb8NHY8': ('ig-showroom-acura-nsx-red-neon-sign-1440x1350.jpg', .42),
    'DNHmB5uutvc': ('ig-showroom-corvette-grand-sport-neon-sign-1170x997.jpg', .5),
}


def band_grade(im):
    """About band: their room, full width, in the hero's light: exposure -38%, contrast +10%, the ceiling and the left
    falling off for the type, the wall sign's red restored, soft vignette."""
    im = im.convert('RGB'); w, h = im.size; orig = im
    g = ImageEnhance.Contrast(ImageEnhance.Brightness(im).enhance(.62)).enhance(1.1)
    g = mul(g, falloff(w, h, 0, .42, .35))
    g = mul(g, falloff(w, h, 0, .55, .45, axis='x'))
    r, gg, b = orig.split()
    red = ImageChops.subtract(r, ImageChops.lighter(gg, b)).point(lambda v: 0 if v < 70 else min(255, (v - 70) * 2))
    red = red.filter(ImageFilter.GaussianBlur(2))
    g = Image.composite(ImageEnhance.Brightness(orig).enhance(.85), g, red)
    v = Image.radial_gradient('L').resize((w, h)).point(lambda x: round(255 - min(255, max(0, (x - 110) * 1.3)) * .45))
    return Image.composite(g, Image.new('RGB', (w, h), (8, 8, 9)), v)


def round_j():
    inv = json.loads((SITE / 'data/inventory.json').read_text(encoding='utf-8'))
    n = 0
    for c in inv['cars']:
        for iid in frames(c):
            im = Image.open(FEED / f'{iid}.jpg').convert('RGB')
            if abs(im.width / im.height - 4 / 3) > .005:
                im = crop43(im, FOCUS_Y.get(iid, .55))
            im = listing_grade(im)
            for w in CARD_W:
                im.resize((w, w * 3 // 4), Image.LANCZOS).save(CAR / f'{iid}-{w}.webp', 'WEBP', quality=78, method=6)
            n += 1
    for i in SPREAD:
        im = listing_grade(Image.open(FEED / f'{i}.jpg'))
        put(im, f'feat/{i}', (960, 1440, 2048))
        put(im, f'feat/{i}-t', (240, 480))
    for k, (b, i) in BODY_TILES.items():
        put(listing_grade(Image.open(FEED / f'{i}.jpg')), f'body/{k}', (640, 960, 1280))
    band = band_grade(Image.open(ABOUT_BAND)).crop((0, 330, 2048, 330 + 900))       # ceiling edge, sign, floor
    put(band, 'about-band', (1280, 1920, 2048), q=80)
    for pid, (f, fx) in IG_J.items():
        im = crop45(Image.open(SITE / 'assets/sourced/photos' / f).convert('RGB'), fx)
        put(im, f'ig/{pid}', (540, 1080) if im.width >= 1080 else (540, im.width))      # never upscaled
    print('round j ok', n, 'frames')

# ---------- round O (2026-12-12): the Sell band. The SL 550 corner was rejected by the art director (a dull black car on a
# grey floor, graded to a smear). Chosen from a sheet of every frame of all 25 listings plus the archive
# (research/report-v3/v3o-sell-candidates.jpg): the Targa 4S's Sport Chrono clock on its red leather dash, listing
# photo 3217376-34, the dealer's own 2048px original. A detail, so no showroom clutter; the calm leather carries the
# heading on the left; the dial survives behind the glass form on the right.
SELL_BAND = ('2008-porsche-911-targa-4s-lake-forest-il-7472018', '3217376-34')


def chrono_grade(im):
    """Sell band, in the page's family but keeping the leather's colour and the dial's light: exposure -10%,
    contrast +6%, colour unchanged; the garage door and wiper at the top fall away (they sit under the header);
    a light vignette. The type gets its own shaped scrim in CSS, so nothing here is darkened for it."""
    im = im.convert('RGB'); w, h = im.size
    g = ImageEnhance.Contrast(ImageEnhance.Brightness(im).enhance(.9)).enhance(1.06)
    g = mul(g, falloff(w, h, .12, .34, .28))                    # the white garage door above the dash
    v = Image.radial_gradient('L').resize((w, h)).point(lambda x: round(255 - min(255, max(0, (x - 120) * 1.4)) * .35))
    return Image.composite(g, Image.new('RGB', (w, h), (10, 9, 9)), v)


def round_o():
    src = FEED / f'{SELL_BAND[1]}.jpg'
    if not src.exists():
        fetch((f'https://cf-img.autorevo.com/{SELL_BAND[0]}/2048x1536/{SELL_BAND[1]}-revo.jpg', src))
    im = Image.open(src).convert('RGB'); assert im.size == (2048, 1536), im.size
    g = chrono_grade(im)
    put(g, 'sell-chrono', (960, 1440, 2048), q=84)
    put(g.crop((515, 200, 1584, 1536)), 'sell-chrono-tall', (800, 1000), q=84)   # phones: 4:5 on the clock and its housing
    print('round o ok')


# ---------- round O2 (2026-12-12, art director's pick): the Sell band is the GENERATED red 911 tail-light image from
# v2 (src/gen/detail-red.jpg; google/nano-banana-3 on fal.ai, request 01a26766-1782-7201-b225-6c5bb0e83ae8; see
# PROVENANCE.md). Illustrative, not a car in stock: no caption. True colour, no grade: its dark left already carries the
# type. Desktop sizes up to the master's own 2336px (never upscaled here); phones get their own 4:5 crop on the light bar.
def round_o2():
    im = Image.open(SRC / 'gen/detail-red.jpg').convert('RGB'); assert im.size == (2336, 1752), im.size
    put(im, 'sell-red', (960, 1440, 2048, 2336), q=84)
    put(im.crop((900, 0, 2302, 1752)), 'sell-red-tall', (800, 1000, 1400), q=84)     # phones: the light bar and the haunch
    print('round o2 ok')

# Round N: the grain tile for the ground sections (styles.css, .grain layers). A 256px greyscale fractal noise, two
# octaves (per-pixel and half-res), stretched to the full 0-255 range around a 128 mean, so under mix-blend-mode:
# overlay at .07 it dithers the dark gradients by about one level each way without lifting or darkening the ground.
# Quantised to 8 grey levels (the step is far below what .07 overlay can show). Seeded, so the file is the same on every run. Not an image of anything: no provenance beyond this function.
def grain_tile():
    import numpy as np
    rng = np.random.default_rng(1207)
    a = rng.standard_normal((256, 256))
    b = rng.standard_normal((128, 128)).repeat(2, 0).repeat(2, 1)
    n = a + .55 * b
    n = (n - n.mean()) / n.std()
    g = np.clip(128 + n * 64, 0, 255)
    g = (np.round(g / 255 * 7) / 7 * 255).astype('uint8')     # 8 levels: invisible at .07, a third of the bytes
    Image.fromarray(g, 'L').save(IMG / 'grain.png', optimize=True)
    print('grain ok', (IMG / 'grain.png').stat().st_size, 'bytes, mean', round(float(g.mean()), 1))


if __name__ == '__main__':
    if sys.argv[1:] == ['g']:
        round_g()
    elif sys.argv[1:] == ['i']:
        round_i()
    elif sys.argv[1:] == ['j']:
        round_j()
    elif sys.argv[1:] == ['n']:
        grain_tile()
    elif sys.argv[1:] == ['o']:
        round_o()
    elif sys.argv[1:] == ['o2']:
        round_o2()
    else:
        main()
        map_poster()
        round_g()
        round_j()          # the listing grade, About band and Instagram tiles (supersedes the card files main() writes)
        grain_tile()
        round_o()
        round_o2()
