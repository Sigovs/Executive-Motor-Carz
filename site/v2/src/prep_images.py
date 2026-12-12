"""Derive the v2 photo set (Instagram tiles, featured-car circles) into site/v2/img/ from the dealer's own photos (site/assets, see
assets/sourced/PROVENANCE.md). One grade for every mood photo: slightly desaturated, mids pulled down,
highlights held under paper white, a faint cool cast — the Aolk reference's moody photography without
black-and-white or selective colour. Nothing is generated, retouched or upscaled past its source.

Run: python site/v2/src/prep_images.py
"""
import pathlib
from PIL import Image, ImageEnhance

SITE = pathlib.Path(__file__).resolve().parents[2]
A = SITE / 'assets'
OUT = SITE / 'v2/img'
OUT.mkdir(parents=True, exist_ok=True)

LUT = [round(10 + ((i / 255) ** 1.32) * 196) for i in range(256)]           # lift blacks to 10, cap whites at 206


def grade(im, sat=0.72, cool=True):
    im = im.convert('RGB')
    im = ImageEnhance.Color(im).enhance(sat)
    r, g, b = im.split()
    r = r.point(LUT).point(lambda v: round(v * 0.97)) if cool else r.point(LUT)
    g = g.point(LUT)
    b = b.point(LUT).point(lambda v: min(255, round(v * 1.03))) if cool else b.point(LUT)
    return Image.merge('RGB', (r, g, b))


def crop_aspect(im, aspect, fx=0.5, fy=0.5):
    """Largest crop of the given aspect (w/h), centred on the focal point (fx, fy) as fractions."""
    w, h = im.size
    if w / h > aspect:
        cw, ch = round(h * aspect), h
    else:
        cw, ch = w, round(w / aspect)
    x = min(max(round(fx * w - cw / 2), 0), w - cw)
    y = min(max(round(fy * h - ch / 2), 0), h - ch)
    return im.crop((x, y, x + cw, y + ch))


def save(im, name, widths, q=80):
    for wd in widths:
        out = im if im.width <= wd else im.resize((wd, round(im.height * wd / im.width)), Image.LANCZOS)
        out.save(OUT / f'{name}-{out.width}.webp', 'WEBP', quality=q, method=6)
        print(name, out.size)


# Instagram tiles — square crops of their own posts (previous build), same grade.
for n in ('dbx-trailer', 'gt4rs', 'spectre-int', 'nsx-trailer', 'gt3rs', 'boxster-trailer'):
    save(grade(Image.open(A / f'social/hi-{n}.webp')), f'ig-{n}', [720])

# 3 Stepper — one detail frame per featured car, from that car's own feed photo set (2048x1536, fetched 2026-12-11
# from the dealer's image CDN into v2/img/feed/, see v2/PROVENANCE.md). Tight square crop, the shared grade, a
# radial vignette. (cx, cy) are fractions of the frame, s the square side as a fraction of its height.
DETAIL = {
    '3217376-20': (.485, .60, .72),   # 911 Targa 4S — "targa 4S" script under the engine-lid louvres
    '3245920-28': (.64, .47, .95),   # S 580 — wheel hub star, ambient light, cluster
    '3229966-31': (.49, .42, .62),   # Cayenne S — Sport Chrono clock between the dash vents
    '3194449-15': (.50, .47, .92),   # Range Rover HSE — wheel
    '3223239-33': (.66, .50, .90),   # SL 550 — wood-rim wheel and gauges
    '3231865-34': (.50, .36, .62),   # Corvette — CORVETTE script on the dash
}
FEED = SITE / 'v2/img/feed'


def vignette(im, strength=.62):
    w, h = im.size
    m = Image.radial_gradient('L').resize((w, h), Image.LANCZOS)       # 0 centre -> 255 corners
    m = m.point(lambda v: round(255 - min(255, max(0, (v - 90) * 1.6)) * strength))
    dark = Image.new('RGB', (w, h), (8, 8, 10))
    return Image.composite(im, dark, m)


for iid, (fx, fy, fs) in DETAIL.items():
    im = Image.open(FEED / f'{iid}.jpg').convert('RGB')
    s = round(im.height * fs)
    x = min(max(round(fx * im.width - s / 2), 0), im.width - s); y = min(max(round(fy * im.height - s / 2), 0), im.height - s)
    out = vignette(grade(im.crop((x, y, x + s, y + s)), sat=0.78))
    if out.width > 800: out = out.resize((800, 800), Image.LANCZOS)      # never upscaled
    out.save(OUT / f'c2-{iid}.webp', 'WEBP', quality=82, method=6); print('c2', iid, out.size)

