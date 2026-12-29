# Template rendering: notes for AI agents

The repo-wide rules in [../AGENTS.md](../AGENTS.md) apply here too. Run the
commands below from this folder.

## Presenting an article

When asked to present, storyboard or render a news article (`.md`):

1. Read [agent/runbook.md](agent/runbook.md), the agent guide, and
   [agent/writing.md](agent/writing.md) in full, then the schema of each
   template you pick (`template_rendering/templates/<id>/schema.json`).
   Don't work from memory. [agent/prompt.md](agent/prompt.md) and
   [agent/catalog.md](agent/catalog.md) hold the same rules at full length,
   as a prompt for an LLM with no repo access; you don't need them.
2. Read the whole article.
3. Write the storyboard as `<article>.storyboard.json` next to the article,
   following the guide.
4. Run `python -m template_rendering check <article.md> <storyboard.json>` and
   fix every problem it reports. Repeat until it passes. Never change the
   article to make the check pass.
5. Run `python -m template_rendering render <article.md> <storyboard.json>`.
   The page goes to `output/<article>.html`.
6. Report which templates you chose and why, plus anything the article
   couldn't support.

## Presenting several articles as one edition

Write a storyboard for each article as above, then list them in a manifest
(see `template_rendering/edition.py` and `examples/book-edition.json`) and run
`python -m template_rendering edition <manifest.json>`. One article is one
news event. Never merge distinct news items into a single article to hit a
story count, and never let one visual element render facts from two
different items: a timeline, chart, list or game draws on its own
article only. Group items only when they are facets of the same event —
one story developing, not several stories sharing a section. It checks every
storyboard again and writes `output/<manifest>.html`. For a page in another
language, pass `--labels <file.json>` (see `template_rendering/labels.py`);
`labels/zh-Hant.json` is a ready Traditional Chinese file.

On a phone, an edition is a feed of story cards: each shows its topic,
title, hook and what it means for you, and folds the dek and scenes
behind a button. The manifest's
`fold` sets this: `"phone"` (the default) folds on narrow screens only,
`"always"` everywhere, `"never"` not at all. The showpiece keeps its
cover number (its hero scene) above the fold.
Give every story a `hook` (see [agent/writing.md](agent/writing.md));
without one, the dek takes its place. Give every story a `for_you` too,
what the story means for the reader, and a `bottom_line`, its follow-up
question (see [agent/runbook.md](agent/runbook.md), step 7).

An edition is a book unless its manifest says `"layout": "scroll"`.
Thumbnails, reel photos, the showpiece and which story gets an animation
are in the guide's Editions section ([agent/runbook.md](agent/runbook.md)).
How the book looks and behaves is in [README.md](README.md#the-book).

## Working on the code

Only when you change the kit itself; skip this part to present articles.


- Setup: `python3 -m venv .venv && .venv/bin/pip install -e ../common -e .`.
  For story pictures, also
  `.venv/bin/pip install --require-hashes -r tools/requirements.txt`
  (Pillow, pinned with hashes): the picture
  tool (`tools/fetch_thumbnail.py`) crops and shrinks with it; rendering
  never needs it.
  The checker, the renderer and the command line are shared with the other
  approaches and live in [../common/](../common/AGENTS.md); this package holds
  the templates, their words (`labels.py`) and their drawing code
  (`visuals.py`, `geo.py`).
- Tests: `.venv/bin/python -m unittest discover -s tests -v`
- Gallery of every template: `.venv/bin/python -m template_rendering gallery`,
  written to `output/gallery.html`
- Layout: `template_rendering/` is the package (templates, the kit in
  `kit.py`, drawing code), `agent/` holds the prompt and the catalog,
  `examples/` holds fictional sample articles with their storyboards and
  rendered pages, and `tools/` holds one-off data builders.
- The example pages (`examples/<name>.html`) are committed, an exception to
  the repo's "no generated output" rule. After changing a template, the
  renderer or an example, render them again with
  `.venv/bin/python -m template_rendering render examples/<name>.md examples/<name>.storyboard.json -o examples/<name>.html`,
  and the example edition with
  `.venv/bin/python -m template_rendering edition examples/edition.json -o examples/edition.html`
  (and the same for `english-edition.json` and `book-edition.json`).
  A test fails while they're stale.
- Rendering must stay deterministic: no timestamps, randomness or network
  access in `template_rendering/` or `../common/`.
- Pages must stay self-contained: inline CSS, no external fonts, scripts or
  images. The only markup it's news doesn't write itself is what a host
  passes to an edition (`Story.extra`, `head`, `foot`).
- Page text that isn't from the storyboard goes through `labels.py`, so
  other languages can replace it. Don't hard-code words in templates.
- To add a template, follow "Adding a template" in [agent/README.md](agent/README.md).
