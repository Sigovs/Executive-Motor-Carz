"""Walk-around frame picker, shared by prep_images.py and build.py.

EMC shoots every car in the same order, in the same room. Checked on contact sheets of all 25 feeds (2026-12-11):
  0 front three-quarter · 1 front · 2 front three-quarter, other side · 3-5 close side crops (wheel, doors, wheel)
  6 rear three-quarter · 7 rear · 8 rear three-quarter, other side · 9-11 close side crops · 12 front three-quarter again
So the walk-around is 0 > 1 > 2 > 6 > 7 > 8: one lap of the car. The close side crops (3-5, 9-11) are skipped on
purpose; they are fragments of a door or a wheel and break the lap.

OVERRIDE lists the cars where that order does not hold, each picked by hand from the photos.
"""

STANDARD = (0, 1, 2, 6, 7, 8)

# listing id -> photo indexes in walk-around order (first one is the card's lead photo)
OVERRIDE = {
    '7528484': (11, 5, 1, 8, 2, 7),        # BMW M5 CS: shot outdoors on a road; -0 carries a "SALE PENDING" stamp
    '7530303': (0, 4, 3, 9, 8, 5),         # Honda Accord Hybrid: shot outdoors; own order (front 4, side 9, rear 3/4 8, 5)
    '7528837': (20, 17, 11, 1, 16, 18),    # Defender: no front or three-quarter exterior in the feed; side, open tailgate, cabin
    '7513355': (48, 49, 50, 54, 55, 56),   # BMW X5: 0-47 are interior and engine; the exterior lap starts at 48
    '7485323': (1, 2, 6, 7, 8, 12),        # C 300: -0 is the window sticker; no second front three-quarter, 12 closes the lap
    '7515499': (12, 1, 2, 6, 7, 8),        # Jaguar XJL: -0 carries a "SALE PENDING" stamp; 12 is the same angle, clean
    '7511489': (0, 2, 3, 17, 18, 19),      # Corvette: 1 repeats 0; the rear lap is 17-19
    '7511488': (4, 5, 6, 10, 11, 12),      # SL 550: 0-2 roof down, 4-12 roof up; the lap stays roof up (one state)
}


def listing_id(car):
    return car['url'].rsplit('/', 1)[1]


def frames(car):
    """Photo ids for this car's walk-around, lead first."""
    idx = OVERRIDE.get(listing_id(car), STANDARD)
    base = car['img_ids'][0].rsplit('-', 1)[0]
    ids = [f'{base}-{i}' for i in idx]
    have = set(car['img_ids'])
    missing = [i for i in ids if i not in have]
    assert not missing, (car['title'], missing)
    return ids
