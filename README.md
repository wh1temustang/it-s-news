# it's news

**it's news now turns your AI newsletter into a magic newspaper.**

`it's news` is a set of ready-made prompts and Python scripts that turn
your articles, or the daily brief your AI agent writes for you, into one
self-contained HTML page.

<p align="center">
  <img src="docs/images/hero.png" width="900" alt="A fictional article about a night train, as plain text on the left, and the same story on two phones on the right, bound as an old broadsheet: the front page with a black-and-white reel of a train photo under the headline, and further down a route map and a train-or-plane comparison.">
</p>

## Start in one step: give your agent the link

Today's AI agents can read a GitHub repo themselves, so there's nothing to
install. Paste this link into the chat with what you want:

```text
https://github.com/wh1temustang/it-s-news
Use this to turn today's top stories into a news page.
```

Or just say it: *"Find the it's news repo by wh1temustang on GitHub and
use it to present this article."* The agent reads the repo, follows its
rules and hands back the page. Any agent that can open a link or search
GitHub can do this, Claude and Muse included.

## What makes it different

### 1. Well-tested preferences, built in

The editorial taste is written down for the agent and enforced by code,
so every page gets it, whichever model writes the story:

- **The right picture for each question:** a map for "where", a game for
  "can I guess it first", and so on.
- **Written for a phone:** short hooks, 2–3 key points, what the story
  means for you and a follow-up question, in English or 繁體中文.
- **Facts are checked, not trusted:** every number and quote must match
  the article, or the page doesn't render.

All of it is covered by tests that run on every change.

### 2. Any news text becomes a beautiful page

<p align="center">
  <img src="docs/images/book.webp" width="360" alt="A fictional book edition on a phone, moving: the reel under the headline flickers, the route map and the comparison draw in as the page scrolls, the timeline fills in, the page turns, and the next story's charts appear.">
</p>

<p align="center">
  <img src="docs/images/phones.png" width="900" alt="Three phones showing a fictional book edition: a timeline of how the night train came about, a line chart and a bar chart about bike lanes, and a guess-the-number game with a scale about a snow record.">
</p>

- **More than a dozen templates**, from maps and timelines to games you
  play (table below). Maps zoom in, with more detail and town names as you go.
- **One file, no network.** Send it, host it, or open it offline.
- **Any language.** A Traditional Chinese
  [labels file](template-rendering/labels/zh-Hant.json) is ready.

<p align="center">
  <img src="docs/images/scenes.png" width="900" alt="Eight scenes from the fictional examples as they look in the book: a route map, a guess-the-number game, a river-level scale, a bar chart, a step-by-step flow, a train-or-plane comparison, a budget breakdown and a line chart.">
</p>

#### Or one long page

<p align="center">
  <img src="docs/images/scroll.png" width="900" alt="Three phones showing a fictional edition in the scroll layout: a feed of story cards with a photo, headline, hook and what it means for you; a story opened to its route map and train-or-plane comparison; and charts about bike lanes in dark theme.">
</p>

The book is the default. For a phone feed you scroll instead, add
`"layout": "scroll"` to the edition's manifest, or pass `--layout scroll`
to the `edition` command.

<p align="center"><sub>Every sample on this page is fictional. <a href="template-rendering/examples/book-edition.html">Open the sample book</a>, or <a href="template-rendering/examples/english-edition.html">an edition as one long page</a>.</sub></p>

### 3. Runnable by any agent

Nothing in the kit calls a model or needs an API key. The agent does the
judgement; plain code does everything that should come out the same every
time.

```
 news text ──► any AI agent ──► storyboard.json ──► check ──► render ──► page.html
                     ▲                               │
                     └──── fix what check reports ◄──┘
```

- **Any chat model:** `python -m template_rendering prompt article.md`
  prints the whole prompt. Run `check` on its JSON reply and pass back
  any messages.
- **Coding agents** follow [AGENTS.md](AGENTS.md).
- **As a skill:** see [below](#install-as-an-agent-skill).

The kit doesn't search for news: your agent gathers it, and it's news
renders it.

## Templates

| Template | What it answers | Example |
|---|---|---|
| `game` | Guess the number, or pick the right answer | [Fallowfield snow](template-rendering/examples/fallowfield-snow.html) |
| `scale` | Where does this number stand? | [Fallowfield river](template-rendering/examples/fallowfield-river.html) |
| `flow` | How does it work, step by step? | [Fallowfield warning](template-rendering/examples/fallowfield-warning.html) |
| `breakdown` | What's in it? | [Fallowfield festival](template-rendering/examples/fallowfield-festival.html) |
| `list` | The essentials, in order | [Fallowfield pool](template-rendering/examples/fallowfield-pool.html) |
| `timeline` | How did we get here? | [Night train](template-rendering/examples/night-train.html) |
| `map` | Where does it happen? | [Night train](template-rendering/examples/night-train.html) |
| `bar-chart` | How do values compare? | [Bike lanes](template-rendering/examples/bike-lanes.html) |
| `line-chart` | How has it changed over time? | [Bike lanes](template-rendering/examples/bike-lanes.html) |
| `comparison` | How do two sides differ? | [Night train](template-rendering/examples/night-train.html) |
| `cause-effect` | Why is it happening? | No example yet — see the [kit README](template-rendering/README.md) |
| `quote` | What did someone say? | [Bike lanes](template-rendering/examples/bike-lanes.html) |
| `reactive` | What does it feel like to touch? | [Reactive rain](template-rendering/examples/reactive-rain.html) |

An edition is templates by default. One deep story may also carry an
[animated explainer](animated-explainer/examples/night-train.html), and
[meme rendering](meme-rendering/) tells a story as a post.

## Render it yourself

```bash
git clone https://github.com/wh1temustang/it-s-news.git
cd it-s-news/template-rendering
python3 -m venv .venv && .venv/bin/pip install -e ../common -e .
.venv/bin/python -m template_rendering gallery   # every template on one page
```

See each approach's README for details.

## Install as an agent skill

For an AI agent that renders news with this kit:

```bash
# Claude Code: add the marketplace once, then install by name
/plugin marketplace add wh1temustang/it-s-news
/plugin install it-s-news@wh1temustang

# Any agent via skills.sh
npx skills add wh1temustang/it-s-news

# By hand: copy skills/its-news into your agent's skills folder
```

Everything here is public — never commit credentials or personal data. Got
another way to make news quick to take in? Add an approach, following
[AGENTS.md](AGENTS.md#adding-an-approach).

## License

MIT. See [LICENSE](LICENSE).
