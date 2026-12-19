# it's news

**News that's fun to read.**

The easiest way to try it: paste this link into Muse and ask it for a daily
news brief. Muse gathers today's news, and it's news renders it as a
visual page (it doesn't search for news by itself).

https://github.com/wh1temustang/it-s-news

It turns the day's news into a visual, single-file page. No setup needed —
or clone the repo and open any `.html` file in an `examples/` folder.
Before each edition, the agent may sync its clone to main, so every page
renders with the latest templates and rules — skip the sync if you
customised the kit.

<p align="center">
  <img src="docs/images/edition-top.png" width="280" alt="The top of a fictional morning edition: masthead, sections, and the first story's headline.">
  <img src="docs/images/edition-more.png" width="280" alt="The end of the edition: a quote, the bottom line, and the footer.">
</p>
<p align="center"><sub>A fictional English edition — <a href="template-rendering/examples/english-edition.html">read the whole page</a>.</sub></p>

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

## Playful, never made up

- **Every number and quote** must come from the article. The check rejects
  anything else, and the agent fixes its storyboard until it passes.
- **One file, no network.** Each page is a single self-contained HTML file,
  in light and dark themes.
- **Made for phones.** On a phone, an edition reads like a feed: each
  story is one card with its headline and a **hook**, the one line that
  says why it matters, and the details open with a tap. The
  [writing guide](template-rendering/agent/writing.md) teaches the AI how
  to write hooks, headlines and key points, in English or 繁體中文.
- **Any language.** The words the page adds itself — headings, labels,
  credits — live in a labels file. Swap it for another language's file and
  the same story renders in that language. A ready Traditional Chinese
  file is in [template-rendering/labels/](template-rendering/labels/zh-Hant.json).

## Render it yourself

```bash
git clone https://github.com/wh1temustang/it-s-news.git
cd it-s-news/template-rendering
python3 -m venv .venv && .venv/bin/pip install -e ../common -e .
.venv/bin/python -m template_rendering gallery   # every template on one page
```

See each approach's README for details, or ask a coding agent working in
this repo to "present this article".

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

The skill is the front door: it points at the full prompt and catalog in
`template-rendering/agent/`. See `skills/its-news/SKILL.md`.

Everything here is public — never commit credentials or personal data. Got
another way to make news quick to take in? Add an approach, following
[AGENTS.md](AGENTS.md#adding-an-approach).

## License

MIT. See [LICENSE](LICENSE).
