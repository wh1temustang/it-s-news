# Template rendering

One of the [it's news](../README.md) approaches: render an article with
**pre-built templates**, vivid but deterministic. An AI agent reads the
article (`.md`) and the template catalog, then decides which templates tell
this story. Code checks the agent's choices against the article and renders
the page.

```
 article.md ──► AI agent ──► storyboard.json ──► check ──► render ──► page.html
```

- **Templates:** game first — a mini-game the reader plays: guess the
  article's number on a slider, or pick the right answer from a few
  options — then timeline, info board, map, big number, bar chart,
  line chart, comparison, cause and effect, and quote.
  Plus reactive scenes — scratch, wipe and hold — for a number the reader
  should feel rather than read.
- **The agent** answers one question per scene ("Where does it run?", "What
  happens next?") and picks the template that answers it fastest. It follows
  [agent/prompt.md](agent/prompt.md) and [agent/catalog.md](agent/catalog.md).
- **The check** rejects any figure or quote that isn't in the article, and
  any text over its template's word budget.
- **The page** is one self-contained HTML file, with light and dark themes,
  that loads nothing from the network.

- **An edition** puts several checked stories on one page, grouped into
  sections, for a daily digest or a newsletter. One deep story in an
  edition may also carry its [animated explainer](../animated-explainer/),
  embedded in the same page after its template scenes — simple stories
  stay templates, the long one unfolds. A story may also use a reactive
  scene (scratch, wipe or hold) where a number is worth feeling, or a
  game (guess the number, or pick the right answer) where a number or
  fact is worth guessing; at most one of either per page, and never for
  grave news. The example edition does this:
  the night train story is told both ways.
- **A book, by default:** an edition is bound as an old
  broadsheet to turn page by page — a front page with the nameplate, the
  lead and the index, one story a page set in columns, turned by swipe,
  page corner, button or arrow key — on aged newsprint, with film grain
  over the figures and every scene still drawn by its template. See
  [examples/book-edition.html](examples/book-edition.html). Set
  `"layout": "scroll"` for one long page instead.
- **Any language:** the page's own words (labels, credits, the footer) come
  in English and can be replaced with a labels file.

More detail in [agent/README.md](agent/README.md). The checking and rendering
code is shared with the other approaches, in [../common/](../common/).

## Quick start

Requires Python 3.10 or newer. Run these from this folder.

```bash
python3 -m venv .venv && .venv/bin/pip install -e ../common -e .
source .venv/bin/activate

# Render a sample article from its storyboard
python -m template_rendering render examples/night-train.md examples/night-train.storyboard.json
open output/night-train.html

# See every template
python -m template_rendering gallery && open output/gallery.html

# Present your own article: print the prompt for your AI agent...
python -m template_rendering prompt my-article.md > prompt.txt
# ...save its reply as my-article.storyboard.json, then:
python -m template_rendering check  my-article.md my-article.storyboard.json
python -m template_rendering render my-article.md my-article.storyboard.json

# Put several checked stories in one edition (a book unless the manifest
# says "layout": "scroll", as this sample does)
python -m template_rendering edition examples/edition.json
open output/edition.html

# ...or bind the same stories as a book to flip through
python -m template_rendering edition examples/edition.json --layout book

# Run the tests
python -m unittest discover -s tests -v
```

The sample articles in [examples/](examples/) are fictional. Each comes with
its storyboard and the page rendered from it, for example
[examples/night-train.html](examples/night-train.html).
[examples/edition.html](examples/edition.html) shows both as one edition.

Map data comes from [Natural Earth](https://www.naturalearthdata.com/) and is
in the public domain.
