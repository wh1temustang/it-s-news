"""Draw a locator map as SVG path data, deterministically.

The map is an equirectangular projection centred on the places, with
longitude scaled by cos(centre latitude) so shapes look right at the zoom
the story needs. Land and borders come from data/world.json (Natural Earth,
public domain) and are clipped to the view, so a page carries only the
coastline it shows. Reference names — countries and seas from
data/labels.json, in English and Traditional Chinese — are laid out as HTML
labels over the map, so a reader can always tell where the pin sits.
Towns and cities from data/cities.json (GeoNames, CC BY 4.0) come with a
zoom tier: the whole map names the main towns, and a reader who zooms in
sees smaller places appear (see _city_spots).

A frame that would show nothing a reader can place (no coastline, no
border and no name, as inland at a tight zoom) is widened step by step
until one shows, so a map never comes out as a blank box.

Known limit: views that cross the antimeridian (180°) are not supported.
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent / "data"

WIDTH = 800
ASPECT = 1.6          # width / height of a regional map
WORLD_ASPECT = 2.0    # a world map is wider
PAD = 0.35            # space around the places, as a fraction of their spread
KM_PER_DEGREE = 111.32

# The smallest stretch of latitude (degrees) each scope shows, so one place
# still gets surroundings a reader can recognise. A city frame is wide
# enough to hold the metro area, its coast and its neighbours: a pin in an
# empty field tells the reader nothing.
MIN_SPAN = {"city": 3.0, "region": 4.0, "country": 14.0, "continent": 50.0}
DEFAULT_SPAN_ONE_PLACE = MIN_SPAN["region"]
DEFAULT_SPAN_MANY = 1.5

Ring = list[tuple[float, float]]


@lru_cache(maxsize=1)
def _world() -> tuple[list[tuple[tuple, Ring]], list[tuple[tuple, Ring]]]:
    data = json.loads((DATA_DIR / "world.json").read_text(encoding="utf-8"))
    scale = data["scale"]

    def decode(encoded: list[int]) -> tuple[tuple, Ring]:
        x, y = encoded[0], encoded[1]
        points = [(x / scale, y / scale)]
        for i in range(2, len(encoded), 2):
            x += encoded[i]
            y += encoded[i + 1]
            points.append((x / scale, y / scale))
        lngs = [p[0] for p in points]
        lats = [p[1] for p in points]
        return (min(lngs), min(lats), max(lngs), max(lats)), points

    return [decode(r) for r in data["land"]], [decode(b) for b in data["borders"]]


def _decoder(scale: int):
    def decode(encoded: list[int]) -> tuple[tuple, Ring]:
        x, y = encoded[0], encoded[1]
        points = [(x / scale, y / scale)]
        for i in range(2, len(encoded), 2):
            x += encoded[i]
            y += encoded[i + 1]
            points.append((x / scale, y / scale))
        lngs = [p[0] for p in points]
        lats = [p[1] for p in points]
        return (min(lngs), min(lats), max(lngs), max(lats)), points
    return decode


@lru_cache(maxsize=1)
def _world_fine() -> dict[str, list[tuple[tuple, Ring]]]:
    """Natural Earth 1:10m land, borders and province lines, for the
    finer layers a map fades to as the reader zooms in."""
    data = json.loads((DATA_DIR / "world-fine.json").read_text(encoding="utf-8"))
    decode = _decoder(data["scale"])
    return {key: [decode(r) for r in data[key]] for key in ("land", "borders", "provinces")}


@lru_cache(maxsize=1)
def _labels() -> list[dict]:
    """Reference names: countries and seas, each with an anchor (lat, lng).

    Anchors sit near the visual centre of the place they name, on land for
    countries and in open water for seas. Big countries and oceans carry
    two anchors so the name still shows on a zoomed-in view.
    """
    data = json.loads((DATA_DIR / "labels.json").read_text(encoding="utf-8"))
    out = []
    for kind, key in (("country", "countries"), ("sea", "seas")):
        for row in data[key]:
            out.append({**row, "kind": kind})
    return out


# Labels are laid out for a phone-width map (~380 CSS px); wider screens
# only gain room, so the same spots stay inside. Pin clearance is in SVG
# units at the 800-wide viewBox: about 26 CSS px on a phone.
_NOMINAL_MAP_PX = 380
_LABEL_FONT_PX = {"country": 12, "sea": 13}
_LABEL_CLEAR_UNITS = 55.0


def _label_spots(view: View, pins: list[dict]) -> list[dict]:
    """Reference names inside the view, clear of the pins and each other.

    A label only shows when its anchor is far enough inside the frame that
    the whole name fits. A label that would sit under a pin is nudged to
    one side instead of dropped, so the country a pin sits in still gets
    named; a label that would collide with one already placed is nudged a
    line up or down first. Where two anchors of one country both show,
    keep the one nearest the middle of the map; sea names repeat across
    an ocean, as on a printed atlas. Labels are placed nearest the middle
    first, so a crowded corner loses its extra names, never the central ones.
    """
    pin_xy = [(p["left"] / 100 * WIDTH, p["top"] / 100 * view.height) for p in pins]
    # Width factors include the CSS letter-spacing: countries are spaced
    # capitals, seas spaced italics, and CJK characters are full-width.
    width_factor = {"country": (0.76, 1.14), "sea": (0.68, 1.06)}

    def est_half_pct(row: dict) -> float:
        font = _LABEL_FONT_PX[row["kind"]]
        en_f, zh_f = width_factor[row["kind"]]
        est_w = max(len(row["name"]) * en_f * font, len(row["zh"]) * zh_f * font)
        return est_w / 2 / _NOMINAL_MAP_PX * 100

    def in_frame(x: float, y: float, half_pct: float) -> bool:
        left = x / WIDTH * 100
        top = y / view.height * 100
        return (max(12.0, half_pct + 2) <= left <= min(88.0, 100 - half_pct - 2)
                and 10.0 <= top <= 90.0)

    def clear_of_pins(x: float, y: float) -> bool:
        return all((x - px) ** 2 + (y - py) ** 2 >= _LABEL_CLEAR_UNITS ** 2
                   for px, py in pin_xy)

    candidates = []
    for row in _labels():
        x, y = view.project(row["lng"], row["lat"])
        half_pct = est_half_pct(row)
        spot = None
        for nx, ny in ((x, y), (x, y - 70), (x, y + 70), (x - 70, y), (x + 70, y)):
            if in_frame(nx, ny, half_pct) and clear_of_pins(nx, ny):
                spot = (nx, ny)
                break
        if spot is None:
            continue
        x, y = spot
        candidates.append({"en": row["name"], "zh": row["zh"], "kind": row["kind"],
                           "left": round(x / WIDTH * 100, 2),
                           "top": round(y / view.height * 100, 2),
                           "half_pct": half_pct,
                           "centre_dist": (x / WIDTH * 100 - 50) ** 2
                           + (y / view.height * 100 - 50) ** 2})
    kept: list[dict] = []
    seen: set[str] = set()
    placed: list[tuple[float, float, float, float]] = []

    def overlaps(box: tuple[float, float, float, float]) -> bool:
        return any(box[0] < p[2] and p[0] < box[2] and box[1] < p[3] and p[1] < box[3]
                   for p in placed)

    for spot in sorted(candidates, key=lambda s: s["centre_dist"]):
        if spot["kind"] == "country" and spot["en"] in seen:
            continue
        if spot["kind"] == "sea" and any(
                p["en"] == spot["en"]
                and ((p["left"] - spot["left"]) / 100 * WIDTH) ** 2
                + ((p["top"] - spot["top"]) / 100 * view.height) ** 2 < 250 ** 2
                for p in kept):
            # Two anchors of one sea close together in a small frame
            # would read as a duplicated label; the nearer one stands.
            continue
        placed_spot = None
        for dy in (0.0, -3.0, 3.0, -6.0, 6.0, -9.0, 9.0):
            top = spot["top"] + dy
            if not (10.0 <= top <= 90.0):
                continue
            x = spot["left"] / 100 * WIDTH
            y = top / 100 * view.height
            if not clear_of_pins(x, y):
                continue
            box = (spot["left"] - spot["half_pct"], top - 2.5,
                   spot["left"] + spot["half_pct"], top + 2.5)
            if not overlaps(box):
                placed_spot = (dict(spot, top=round(top, 2)), box)
                break
        if placed_spot is None:
            continue
        spot, box = placed_spot
        seen.add(spot["en"])
        placed.append(box)
        kept.append(spot)
    kept.sort(key=lambda s: (s["top"], s["left"]))
    for spot in kept:
        del spot["half_pct"], spot["centre_dist"]
    return kept


@lru_cache(maxsize=1)
def _cities() -> list[list]:
    """Towns and cities of 20,000 people or more: name, lat, lng, population
    in thousands, largest first (GeoNames, CC BY 4.0)."""
    return json.loads((DATA_DIR / "cities.json").read_text(encoding="utf-8"))["cities"]


# Zoom tiers for city names. A name of tier t shows once the reader has
# zoomed in CITY_TIER_ZOOM[t] times (tier 0 shows on the whole map), so a
# province view names the main towns and a city-level view names its
# suburbs. The map's script switches tiers at the same zooms. Each tier
# holds at most CITY_TIER_CAPS[t] new names.
CITY_TIER_ZOOM = (1, 1.8, 3.5, 7, 13)
CITY_TIER_CAPS = (5, 10, 20, 40, 60)
_CITY_FONT_PX = 12
_PIN_CLEAR_PX = 18
_SAME_PLACE_KM = 5

# Finer layers, like a web map's zoom levels: (shown from this zoom, drawn
# sharp for that zoom). Each is made once, at render time, from the 1:10m
# data: a closer coastline and the province or state lines. The page fades
# to a layer as the reader zooms past its first number; the base layer
# (1:50m) covers the whole map.
MAP_LAYERS = ((3.0, 6.0), (9.0, 16.0))
_LAYER_TOLERANCE_PX = 0.6
_PROVINCE_TOLERANCE_PX = 2.0


def _city_spots(view: View, pins: list[dict], labels: list[dict]) -> list[dict]:
    """City names inside the view, each with the zoom tier it appears at.

    Bigger places come first. Each is given the lowest tier at which its
    name, drawn at its fixed screen size, clears every pin, every country
    or sea name and every city name already shown at that zoom. A city
    right under a pin never clears it, so a pinned place is not named twice.
    """
    unit = WIDTH / _NOMINAL_MAP_PX            # SVG units per CSS px at 1x
    pin_xy = [(p["left"] / 100 * WIDTH, p["top"] / 100 * view.height) for p in pins]
    fixed = []                                # country and sea names, shown at every zoom
    for row in labels:
        font = _LABEL_FONT_PX[row["kind"]]
        half_w = max(len(row["en"]) * 0.76, len(row["zh"]) * 1.14) * font / 2 * unit
        x, y = row["left"] / 100 * WIDTH, row["top"] / 100 * view.height
        fixed.append((x, y, half_w, half_w, 9 * unit))
    # A town this close to a pin is the pinned place itself, at any zoom.
    same_place = _SAME_PLACE_KM / (2 * view.half_h * KM_PER_DEGREE) * view.height
    west, south, east, north = view.bounds()
    placed: list[tuple[int, float, float, float]] = []   # tier, x, y, width
    counts = [0] * len(CITY_TIER_CAPS)
    out = []
    for name, lat, lng, _pop in _cities():
        if not (west <= lng <= east and south <= lat <= north) or name.startswith("City of "):
            continue
        x, y = view.project(lng, lat)
        if not (0.02 * WIDTH <= x <= 0.98 * WIDTH and 0.04 * view.height <= y <= 0.96 * view.height):
            continue
        width = (8 + len(name) * 0.6 * _CITY_FONT_PX) * unit
        for tier, cap in enumerate(CITY_TIER_CAPS):
            if counts[tier] >= cap:
                continue
            z = CITY_TIER_ZOOM[tier]
            # In map units at this zoom, fixed screen sizes shrink by z.
            w, h = width / z, 9 * unit / z
            box = (x - 5 * unit / z, y - h, x + w, y + h)
            clear = max(_PIN_CLEAR_PX * unit / z, same_place)
            if any((x - px) ** 2 + (y - py) ** 2 < clear ** 2 for px, py in pin_xy):
                continue
            if any(box[0] < fx + fr / z and fx - fl / z < box[2]
                   and box[1] < fy + fh / z and fy - fh / z < box[3]
                   for fx, fy, fl, fr, fh in fixed):
                continue
            if any(t <= tier and box[0] < cx + cw / z and cx - 5 * unit / z < box[2]
                   and abs(cy - y) < 2 * h
                   for t, cx, cy, cw in placed):
                continue
            placed.append((tier, x, y, width))
            counts[tier] += 1
            out.append({"name": name, "tier": tier,
                        "left": round(x / WIDTH * 100, 2),
                        "top": round(y / view.height * 100, 2)})
            break
        if all(c >= cap for c, cap in zip(counts, CITY_TIER_CAPS)):
            break
    return out


@dataclass(frozen=True)
class View:
    lng0: float      # centre
    lat0: float
    k: float         # longitude squeeze, cos(lat0)
    half_w: float    # half the view, in squeezed degrees
    half_h: float    # half the view, in degrees of latitude
    height: int      # SVG height in px (width is WIDTH)

    def project(self, lng: float, lat: float) -> tuple[float, float]:
        x = ((lng - self.lng0) * self.k + self.half_w) / (2 * self.half_w) * WIDTH
        y = (self.half_h - (lat - self.lat0)) / (2 * self.half_h) * self.height
        return x, y

    def bounds(self) -> tuple[float, float, float, float]:
        """The view in lng/lat: west, south, east, north."""
        dlng = self.half_w / self.k
        return (self.lng0 - dlng, self.lat0 - self.half_h,
                self.lng0 + dlng, self.lat0 + self.half_h)


def fit(places: list[tuple[float, float]], scope: str | None = None) -> View:
    """Frame `places` ((lat, lng) pairs) for the given scope."""
    if scope == "world":
        height = round(WIDTH / WORLD_ASPECT)
        return View(lng0=0.0, lat0=10.0, k=1.0, half_w=180.0, half_h=90.0, height=height)

    lats = [p[0] for p in places]
    lngs = [p[1] for p in places]
    lat0 = (min(lats) + max(lats)) / 2
    lng0 = (min(lngs) + max(lngs)) / 2
    k = max(math.cos(math.radians(lat0)), 0.2)

    w = (max(lngs) - min(lngs)) * k * (1 + 2 * PAD)
    h = (max(lats) - min(lats)) * (1 + 2 * PAD)
    if scope in MIN_SPAN:
        min_h = MIN_SPAN[scope]
    else:
        min_h = DEFAULT_SPAN_ONE_PLACE if len(places) == 1 else DEFAULT_SPAN_MANY
    h = max(h, min_h)
    if w / h < ASPECT:
        w = h * ASPECT
    else:
        h = w / ASPECT
    return View(lng0=lng0, lat0=lat0, k=k, half_w=w / 2, half_h=h / 2,
                height=round(WIDTH / ASPECT))


# --- clipping -------------------------------------------------------------

def _clip_polygon(points: Ring, x0: float, y0: float, x1: float, y1: float) -> Ring:
    """Sutherland-Hodgman against an axis-aligned rectangle."""
    edges = (
        (lambda p: p[0] >= x0, lambda a, b: _at_x(a, b, x0)),
        (lambda p: p[0] <= x1, lambda a, b: _at_x(a, b, x1)),
        (lambda p: p[1] >= y0, lambda a, b: _at_y(a, b, y0)),
        (lambda p: p[1] <= y1, lambda a, b: _at_y(a, b, y1)),
    )
    out = points
    for inside, cross in edges:
        if not out:
            break
        src, out = out, []
        prev = src[-1]
        for cur in src:
            if inside(cur):
                if not inside(prev):
                    out.append(cross(prev, cur))
                out.append(cur)
            elif inside(prev):
                out.append(cross(prev, cur))
            prev = cur
    return out


def _at_x(a, b, x):
    t = (x - a[0]) / (b[0] - a[0])
    return (x, a[1] + t * (b[1] - a[1]))


def _at_y(a, b, y):
    t = (y - a[1]) / (b[1] - a[1])
    return (a[0] + t * (b[0] - a[0]), y)


def _clip_line(points: Ring, x0, y0, x1, y1) -> list[Ring]:
    """Split a polyline into the runs that fall inside the rectangle."""
    def inside(p):
        return x0 <= p[0] <= x1 and y0 <= p[1] <= y1

    runs: list[Ring] = []
    run: Ring = []
    for a, b in zip(points, points[1:]):
        seg = _clip_segment(a, b, x0, y0, x1, y1)
        if seg is None:
            if run:
                runs.append(run)
                run = []
            continue
        p, q = seg
        if not run:
            run = [p]
        run.append(q)
        if not inside(b):
            runs.append(run)
            run = []
    if run:
        runs.append(run)
    return [r for r in runs if len(r) >= 2]


def _clip_segment(a, b, x0, y0, x1, y1):
    """Liang-Barsky. Returns the visible part of segment a-b, or None."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    t0, t1 = 0.0, 1.0
    for p, q in ((-dx, a[0] - x0), (dx, x1 - a[0]), (-dy, a[1] - y0), (dy, y1 - a[1])):
        if p == 0:
            if q < 0:
                return None
            continue
        t = q / p
        if p < 0:
            t0 = max(t0, t)
        else:
            t1 = min(t1, t)
        if t0 > t1:
            return None
    return (a[0] + t0 * dx, a[1] + t0 * dy), (a[0] + t1 * dx, a[1] + t1 * dy)


# --- path data --------------------------------------------------------------

def _path(points: Ring, close: bool) -> str:
    """SVG path data at 0.1 px precision, relative moves after the first point."""
    q = []
    for x, y in points:
        p = (round(x * 10), round(y * 10))
        if not q or q[-1] != p:
            q.append(p)
    if len(q) < (3 if close else 2):
        return ""
    parts = [f"M{_n(q[0][0])} {_n(q[0][1])}"]
    parts += [f"l{_n(bx - ax)} {_n(by - ay)}" for (ax, ay), (bx, by) in zip(q, q[1:])]
    return "".join(parts) + ("z" if close else "")


def _n(tenths: int) -> str:
    whole, frac = divmod(abs(tenths), 10)
    sign = "-" if tenths < 0 else ""
    return f"{sign}{whole}.{frac}" if frac else f"{sign}{whole}"


def _simplify(points: Ring, tol: float) -> Ring:
    """Douglas-Peucker on projected points; iterative for long coastlines."""
    if tol <= 0 or len(points) < 3:
        return points
    keep = [False] * len(points)
    keep[0] = keep[-1] = True
    stack = [(0, len(points) - 1)]
    while stack:
        start, end = stack.pop()
        (x1, y1), (x2, y2) = points[start], points[end]
        dx, dy = x2 - x1, y2 - y1
        norm = math.hypot(dx, dy)
        best, best_i = -1.0, -1
        for i in range(start + 1, end):
            px, py = points[i]
            d = (math.hypot(px - x1, py - y1) if norm == 0
                 else abs(dy * px - dx * py + x2 * y1 - y2 * x1) / norm)
            if d > best:
                best, best_i = d, i
        if best > tol:
            keep[best_i] = True
            stack.append((start, best_i))
            stack.append((best_i, end))
    return [p for p, k in zip(points, keep) if k]


def _shapes(view: View, shapes, rect, bounds, close: bool, tol: float = 0.0) -> list[str]:
    """Paths for the shapes inside the view, projected, simplified, clipped."""
    out = []
    for bbox, points in shapes:
        if not _overlaps(bbox, bounds):
            continue
        projected = _simplify([view.project(*p) for p in points], tol)
        if close:
            path = _path(_clip_polygon(projected, *rect), close=True)
            if path:
                out.append(path)
        else:
            out += [_path(run, close=False) for run in _clip_line(projected, *rect)]
    return [p for p in out if p]


def _layers(view: View, rect, bounds) -> list[dict]:
    fine = _world_fine()
    unit = WIDTH / _NOMINAL_MAP_PX
    out = []
    for i, (shown_from, drawn_for) in enumerate(MAP_LAYERS):
        tol = _LAYER_TOLERANCE_PX * unit / drawn_for
        # Province and state lines (large federations only) are a hint,
        # drawn thin and dotted: only on the closest layer.
        closest = i == len(MAP_LAYERS) - 1
        out.append({
            "from": shown_from,
            "land": "".join(_shapes(view, fine["land"], rect, bounds, True, tol)),
            "borders": "".join(_shapes(view, fine["borders"], rect, bounds, False, tol)),
            "provinces": "".join(_shapes(view, fine["provinces"], rect, bounds, False,
                                         _PROVINCE_TOLERANCE_PX * unit / drawn_for))
                         if closest else "",
        })
        # Where the data has no more detail to give, a closer layer would
        # only repeat the one before it: keep one.
        if len(out) > 1 and all(out[-1][key] == out[-2][key] for key in ("land", "borders")):
            out[-2]["provinces"] = out[-1]["provinces"]
            out.pop()
    return out


def _overlaps(bbox, bounds) -> bool:
    w, s, e, n = bounds
    return not (bbox[2] < w or bbox[0] > e or bbox[3] < s or bbox[1] > n)


def _scale_bar(view: View) -> dict:
    """A round-numbered distance about a fifth of the map wide."""
    km_per_px = (2 * view.half_h * KM_PER_DEGREE) / view.height
    target = km_per_px * WIDTH / 5
    magnitude = 10 ** math.floor(math.log10(target))
    km = max(m * magnitude for m in (1, 2, 5, 10) if m * magnitude <= target)
    label = f"{km:,.0f} km" if km >= 1 else f"{km * 1000:,.0f} m"
    return {"pct": round(km / km_per_px / WIDTH * 100, 2), "label": label}


# A blank frame is widened by this factor each step, never past the
# continent span: by then the view holds a coast, a border or a name.
WIDEN_STEP = 2.0
MAX_WIDEN_SPAN = MIN_SPAN["continent"]


def _widen(view: View, factor: float) -> View:
    """The same view, centred on the same point, `factor` times as wide."""
    return View(lng0=view.lng0, lat0=view.lat0, k=view.k,
                half_w=view.half_w * factor, half_h=view.half_h * factor,
                height=view.height)


def draw(places: list[tuple[float, float]], scope: str | None = None) -> dict:
    """Everything the map template needs: size, land, borders, pins, scale.

    Pins and the scale bar are positioned in percent of the map so the page
    can draw them as HTML at a fixed, readable size on any screen; the SVG
    underneath scales freely.

    When the frame shows nothing a reader can place — no coastline inside
    it, no border and no name — it is widened until something shows, so an
    inland story never gets a blank box with pins on it.
    """
    view = fit(places, scope)
    drawn = _draw_view(view, places, scope)
    while (scope != "world" and not _recognisable(drawn)
           and 2 * view.half_h * WIDEN_STEP <= MAX_WIDEN_SPAN):
        view = _widen(view, WIDEN_STEP)
        drawn = _draw_view(view, places, scope)
    del drawn["coast"]
    return drawn


def _recognisable(drawn: dict) -> bool:
    """Whether the map shows a coastline, a border or a name."""
    return bool(drawn["coast"] or drawn["borders"] or drawn["labels"])


def _draw_view(view: View, places: list[tuple[float, float]],
               scope: str | None) -> dict:
    margin = 8
    rect = (-margin, -margin, WIDTH + margin, view.height + margin)
    west, south, east, north = view.bounds()
    # Grow the lng/lat box by the same margin so the coarse test never drops a
    # shape the clip would keep.
    pad_lng = margin / WIDTH * (east - west)
    pad_lat = margin / view.height * (north - south)
    bounds = (west - pad_lng, south - pad_lat, east + pad_lng, north + pad_lat)

    land_rings, border_lines = _world()
    land = []
    coast = False
    for bbox, ring in land_rings:
        if _overlaps(bbox, bounds):
            projected = [view.project(*p) for p in ring]
            # A coastline shows when any point of the ring falls inside the
            # map itself; a ring that only covers the frame is all land.
            coast = coast or any(0 < x < WIDTH and 0 < y < view.height
                                 for x, y in projected)
            clipped = _clip_polygon(projected, *rect)
            land.append(_path(clipped, close=True))
    borders = []
    for bbox, line in border_lines:
        if _overlaps(bbox, bounds):
            for run in _clip_line([view.project(*p) for p in line], *rect):
                borders.append(_path(run, close=False))

    pins = []
    for i, (lat, lng) in enumerate(places):
        x, y = view.project(lng, lat)
        pins.append({
            "n": i + 1,
            "left": round(x / WIDTH * 100, 2),
            "top": round(y / view.height * 100, 2),
            "main": i == 0,
        })

    labels = _label_spots(view, pins)
    return {
        "width": WIDTH,
        "height": view.height,
        "land": "".join(land),
        "coast": coast,
        "borders": "".join(borders),
        "pins": pins,
        "labels": labels,
        "cities": [] if scope == "world" else _city_spots(view, pins, labels),
        "layers": [] if scope == "world" else _layers(view, rect, bounds),
        "scale": None if scope == "world" else _scale_bar(view),
    }
