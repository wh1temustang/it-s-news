"""Turn a scene's validated data into what its template draws.

Most templates take their data as is. The ones that draw (charts, maps) need
geometry first; that maths lives here, in plain Python, so the same data
always produces the same picture.
"""
from __future__ import annotations

import math
import unicodedata
from typing import Callable

from . import geo


def format_number(value: float) -> str:
    if float(value).is_integer():
        return f"{int(value):,}"
    return f"{value:,}"


def bar_chart(data: dict) -> dict:
    values = [bar["value"] for bar in data["bars"]]
    top = max(abs(v) for v in values) or 1
    rows = [
        {
            "label": bar["label"],
            "display": bar.get("display") or format_number(bar["value"]),
            "pct": round(abs(bar["value"]) / top * 100, 2),
            "negative": bar["value"] < 0,
        }
        for bar in data["bars"]
    ]
    return {**data, "rows": rows, "diverging": any(v < 0 for v in values)}


# Line chart canvas, in SVG units. The SVG scales to the page width.
LC_W, LC_H = 600, 280
LC_PAD = {"left": 24, "right": 24, "top": 34, "bottom": 36}


# Font size of the x labels, in SVG units, on wide screens and on phones
# (keep in step with .lc-tick in line-chart/style.css).
LC_TICK_WIDE, LC_TICK_PHONE = 13, 21
LC_TICK_GAP = 0.8  # the least room between two labels, in ems


def _text_ems(text: str) -> float:
    """Rough width of a label, in ems: wide (CJK) characters count as one,
    others as 0.6, a little wider than Inter's average so labels err apart."""
    return sum(1.0 if unicodedata.east_asian_width(ch) in "WF" else 0.6 for ch in text)


def _fitting_ticks(ticks: list[dict], size: float) -> list[dict]:
    """The labels that fit side by side at this font size.

    The first and last labels always stay, since they frame the chart;
    a label in between is dropped when it would touch the one kept
    before it or the last one.
    """
    def span(t: dict) -> tuple[float, float]:
        w = _text_ems(t["text"]) * size
        x0 = t["x"] if t["anchor"] == "start" else t["x"] - w if t["anchor"] == "end" else t["x"] - w / 2
        return x0, x0 + w

    if len(ticks) <= 2:
        return list(ticks)
    gap = LC_TICK_GAP * size
    kept, last = [ticks[0]], span(ticks[-1])
    for t in ticks[1:-1]:
        x0, x1 = span(t)
        if x0 >= span(kept[-1])[1] + gap and x1 + gap <= last[0]:
            kept.append(t)
    kept.append(ticks[-1])
    return kept


def line_chart(data: dict) -> dict:
    points = data["points"]
    ys = [p["y"] for p in points]
    lo, hi = min(ys), max(ys)
    if lo == hi:
        lo, hi = lo - 1, hi + 1
    # Extra room below so the low point's label clears the x-axis labels.
    span = hi - lo
    lo, hi = lo - span * 0.45, hi + span * 0.2

    left, right = LC_PAD["left"], LC_W - LC_PAD["right"]
    top, bottom = LC_PAD["top"], LC_H - LC_PAD["bottom"]
    step = (right - left) / (len(points) - 1)

    def xy(i: int, y: float) -> tuple[float, float]:
        return round(left + i * step, 1), round(top + (hi - y) / (hi - lo) * (bottom - top), 1)

    coords = [xy(i, p["y"]) for i, p in enumerate(points)]
    line = "M" + " L".join(f"{x} {y}" for x, y in coords)
    area = f"{line} L{coords[-1][0]} {bottom} L{coords[0][0]} {bottom} Z"

    # Label the ends and the extremes; labelling every point turns to noise.
    i_max, i_min = ys.index(max(ys)), ys.index(min(ys))
    labelled = sorted({0, len(points) - 1, i_max, i_min})
    dots = []
    for i, (x, y) in enumerate(coords):
        dot = {"x": x, "y": y, "label": None, "below": False, "anchor": "middle"}
        if i in labelled:
            dot["label"] = points[i].get("display") or format_number(points[i]["y"])
            dot["below"] = i == i_min and i != i_max and len(set(ys)) > 1
            dot["anchor"] = "start" if i == 0 else "end" if i == len(points) - 1 else "middle"
        dots.append(dot)

    # Show every x label when they fit, otherwise every nth plus the last.
    every = 1 if len(points) <= 7 else -(-len(points) // 6)
    ticks = [
        {"x": coords[i][0], "text": p["x"],
         "anchor": "start" if i == 0 else "end" if i == len(points) - 1 else "middle"}
        for i, p in enumerate(points)
        if i % every == 0 or i == len(points) - 1
    ]
    # Drop labels that would touch. The SVG scales with the page, so its
    # text is bigger on phones (style.css), and a label that fits on a wide
    # screen may be hidden there: "phone" marks the ones that stay.
    phone = _fitting_ticks(ticks, LC_TICK_PHONE)
    ticks = _fitting_ticks(ticks, LC_TICK_WIDE)
    for tick in ticks:
        tick["phone"] = tick in phone
    return {**data, "w": LC_W, "h": LC_H, "line": line, "area": area,
            "dots": dots, "ticks": ticks, "baseline": bottom,
            "left": left, "right": right}


def _floor_tenth(value: float) -> float:
    """Round down to one decimal place; _ceil_tenth rounds up.

    The round(..., 9) first clears binary float dust, so a computed end
    of 42.4 stays 42.4 instead of slipping to 42.3.
    """
    return math.floor(round(value, 9) * 10) / 10


def _ceil_tenth(value: float) -> float:
    return math.ceil(round(value, 9) * 10) / 10


def scale(data: dict) -> dict:
    """Place one number on an axis with its reference marks.

    The axis ends are display choices: use min/max when given, otherwise
    fit the value and the marks with room at both ends. Mark labels are
    centred on their ticks, clamped so a label near either end stays on
    the page — the tick keeps the exact position, only the label shifts.

    A computed end is rounded to one decimal place — floored on the
    left, ceiled on the right — so the axis never shows an artefact
    like 107.854, and still brackets the value and every mark. An
    explicit min/max is the author's own display choice and is kept
    exact.
    """
    value = data["value"]
    marks = data.get("marks") or []
    points = [value, *[m["value"] for m in marks]]
    lo = data.get("min")
    hi = data.get("max")
    if lo is None or hi is None:
        span = max(points) - min(points)
        pad = span * 0.15 if span > 0 else max(abs(value), 1) * 0.15
        if lo is None:
            lo = _floor_tenth(min(points) - pad)
        if hi is None:
            hi = _ceil_tenth(max(points) + pad)
    if hi <= lo:
        hi = lo + 1

    def pct(v: float) -> float:
        return round((v - lo) / (hi - lo) * 100, 2)

    return {**data,
            "lo_display": format_number(lo),
            "hi_display": format_number(hi),
            "value_pct": pct(value),
            "value_display": format_number(value),
            "marks": [{**m,
                       "pct": pct(m["value"]),
                       "label_pct": min(max(pct(m["value"]), 18), 82),
                       "display": format_number(m["value"])}
                      for m in marks]}


def breakdown(data: dict) -> dict:
    """Size each part against the stated total.

    The parts are shares of the total, so a part's bar is its fraction
    of it — never of the largest part. Articles round figures, so no
    check here that the parts sum exactly to the total.
    """
    total = data["total"]["value"]
    rows = [
        {
            "name": part["name"],
            "display": format_number(part["value"]),
            "pct": round(part["value"] / total * 100, 2) if total else 0,
        }
        for part in data["parts"]
    ]
    return {**data,
            "total_display": format_number(total),
            "rows": rows}


def map_view(data: dict) -> dict:
    places = [(p["lat"], p["lng"]) for p in data["places"]]
    # The frame holds the route too, so a path that runs past the places
    # stays on the map instead of being clipped at the edge.
    frame = places + [(w["lat"], w["lng"]) for w in data.get("route") or []]
    drawn = geo.draw(frame, data.get("scope"))
    pins = drawn["pins"][:len(places)]
    for pin, place in zip(pins, data["places"]):
        pin["pulse"] = bool(place.get("pulse"))
    out = {**data, **drawn, "pins": pins}
    if data.get("route"):
        waypoints = drawn["pins"][len(places):]
        xs = [round(p["left"] / 100 * drawn["width"], 1) for p in waypoints]
        ys = [round(p["top"] / 100 * drawn["height"], 1) for p in waypoints]
        out["route"] = {
            "d": "M" + " L".join(f"{x} {y}" for x, y in zip(xs, ys)),
            "dur": 6 + len(waypoints),
        }
    return out


def hero(data: dict) -> dict:
    """The cover number, with its display form and decimal places.

    The count-up animates from 0 to the value, so the script needs the
    decimals the article's number carries (2.2 counts to one place,
    1,200 to none) — taken from the value itself, never recomputed.
    """
    value = data["value"]
    decimals = 0 if float(value).is_integer() else len(str(value).split(".")[1])
    return {**data, "value_display": format_number(value), "decimals": decimals}


def quote(data: dict) -> dict:
    # The template adds its own quotation mark; drop any the agent copied.
    return {**data, "text": data["text"].strip().strip("\"'“”‘’").strip()}


PREPARE: dict[str, Callable[[dict], dict]] = {
    "bar-chart": bar_chart,
    "line-chart": line_chart,
    "map": map_view,
    "quote": quote,
    "scale": scale,
    "breakdown": breakdown,
    "hero": hero,
}


def prepare(template_id: str, data: dict) -> dict:
    return PREPARE.get(template_id, dict)(data)
