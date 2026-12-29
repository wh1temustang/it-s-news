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

## The book

An edition is a book unless its manifest says `"layout": "scroll"` (one
long page); `--layout scroll` or `--layout book` on the edition command
overrides the manifest. The book binds the edition as an old broadsheet
the reader turns page by page. It opens straight on the
lead: the front page is the nameplate over the first story, with no
index page in front of it. Then comes one story a page under a running
head, its scenes set two to a row, and a back page with the colophon.
Maps, charts and timelines sit under a still film of grain: nothing
behind them flashes. A scene further down a page holds its motion until
the reader scrolls to it. Pages turn by swipe (touch or pen), by
a page's folded corner, by the buttons under the book or by the arrow
keys; a link to a story, section or scene opens its page. Its words
arrive at a calm pace, slower and softer than on the long page and with
no bounce (`--book-calm` and the timings in `book.css`); a quote's
words float up out of water one by one, over spreading rings. With reduced
motion the page changes at once, without the turn.

Nothing about the stories changes. The page renders as the usual
edition, then `templates/book.js` rebinds it in the browser (styles in
`templates/book.css`, words through the `book.*` labels), so a reader
without JavaScript, a search engine and a printer all get every story.
A book shows each story's folded scenes open — a page already holds one
story, which is what the fold was for. `examples/book-edition.json` is
a sample; its page is committed beside it, like the other examples.

Under each headline a book shows a reel: a few seconds of flickering
black-and-white film. It films the story's own photo — the manifest's
`"photo"`, about 720 pixels wide, credited with `"photo_credit"` (shown
as "Photo: …") — as a wide shot and two cuts to closer shots; with no
photo it uses the thumbnail, and with no picture at all it closes in on
the land from the story's own map. A story with neither gets no reel:
never a stock or drawn stand-in, which would say nothing about the news.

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
