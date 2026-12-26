"""The words a page adds around the storyboard: labels, credits, the colophon.

English by default. A host that publishes in another language passes its own
labels, as a dict or (from the command line) a JSON file with --labels. Any
key it leaves out falls back to English. `lang` sets the page's language.

    {"lang": "fr", "bottom_line": "Question à suivre", "topic.world": "Monde",
     "template.timeline": "Chronologie"}

Keys named `topic.<id>` label the topics; keys named `template.<id>` rename a
template's scenes, which otherwise show the title in its schema.json.

The page shell's words are shared by every approach (itsnews_common.labels);
the ones below are this approach's templates' own.
"""
from __future__ import annotations

from pathlib import Path

from itsnews_common import labels as common
from itsnews_common.labels import BRAND, LabelsError

__all__ = ["BRAND", "DEFAULTS", "Labels", "LabelsError", "load_labels"]

DEFAULTS: dict[str, str] = {
    **common.DEFAULTS,
    # In this approach bottom_line is the story's follow-up question,
    # not a takeaway (meme-rendering keeps its own "TL;DR").
    "bottom_line": "Follow-up question",
    # An edition story's fold: the button that shows or hides its scenes.
    "details.open": "Show details",
    "details.close": "Hide details",
    # An edition with "layout": "book": the paper's name for screen readers,
    # its index, its buttons, its page count ({n} and {total} are filled in
    # as the reader turns), the page number in a page's running head, the
    # story count on the front page, the pointer from the front-page lead
    # to its page, the hint on the front page and the last page's word.
    "book.name": "newspaper",
    "book.contents": "Contents",
    "book.prev": "Previous page",
    "book.next": "Next page",
    "book.page": "Page {n} of {total}",
    "book.folio": "Page {n}",
    "book.stories": "{n} stories",
    "book.see": "See page {n}",
    # Under a book's reel, when the manifest credits the photo.
    "photo_credit": "Photo: {source}",
    "book.hint": "Swipe, tap a page corner or use the arrow keys to turn the page.",
    "book.end": "The end",
    "timeline.now": "Now",
    "timeline.next": "Ahead",
    "comparison.vs": "vs",
    "map.credit": "Map data: Natural Earth, GeoNames",
    "map.zoom_in": "Zoom in",
    "map.zoom_out": "Zoom out",
    "map.zoom_reset": "Reset",
    "map.zoom_hint": "Pinch, or hold Ctrl or Cmd and scroll, to zoom the map. Zoomed in, drag to move around.",
    "reactive.reveal": "Reveal",
    "reactive.wipe_button": "Wipe",
    "reactive.fill": "Fill",
    "game.exact": "Exact! The answer is {answer}.",
    "game.far_over": "The answer is {answer} — {diff} over.",
    "game.far_under": "The answer is {answer} — {diff} under.",
    "game.guess": "Your guess?",
    "game.near_over": "Close! The answer is {answer} — {diff} over.",
    "game.near_under": "Close! The answer is {answer} — {diff} under.",
    "game.quiz_right": "Correct!",
    "game.quiz_wrong": "Not {pick}.",
    "game.reveal": "Reveal",
    "game.retry": "Try again",
}


class Labels(common.Labels):
    """Look up a label, escaped for HTML: labels("bottom_line")."""

    DEFAULTS = DEFAULTS


def load_labels(path: str | Path) -> Labels:
    return common.load_labels(path, Labels)
