# it's news

**it's news now turns your AI newsletter into a magic newspaper.**

Give it an article, a press release, a pasted bulletin or the daily brief
your agent writes for you. An AI agent picks how to tell each story, code
checks every number against the text, and you get one self-contained HTML
page: a feed of hooks on a phone, or an old broadsheet you turn page by
page, where the pictures move and the headlines print themselves in.

<p align="center">
  <img src="docs/images/hero.png" width="900" alt="A fictional article about a snow record, as plain text on the left, and the same story rendered as a card in a phone-sized news feed on the right, with its headline and a bold hook line.">
</p>

## A newspaper that moves

<p align="center">
  <img src="docs/images/book.jpg" width="900" alt="A fictional edition bound as an old broadsheet: the contents on the left-hand page, and on the right a story page with its headline, a flickering black-and-white reel of the route map, the hook and the first scenes.">
</p>

Every edition is bound as a newspaper out of the box, with nothing to
switch on:

- **Turned, not scrolled.** It opens straight on the lead story, under
  the nameplate, with no index page first; then one story a page on aged
  newsprint, set in columns under a running head; a back page. Pages turn
  with a swipe, a folded corner, the buttons under the paper or the arrow
  keys.
- **A reel under every headline.** A few seconds of flickering
  black-and-white film made from the story's own news photo: a wide shot,
  then two cuts to closer shots, with the photo's credit underneath. With
  no photo it closes in on the story's own map. It never invents a
  picture.
- **Pictures that move.** Maps open close in on the main place and pull
  back, timelines draw their rail moment by moment, lists and headlines
  float in line by line, and figures carry a fine grain and a shifting
  light. Everything holds still for readers who ask for reduced motion.
- **Still one file.** The book is built in the browser from the usual
  page, so without JavaScript, in a search engine or on paper every story
  is still there.

For one long page instead (the phone feed), add `"layout": "scroll"` to
the edition's manifest, or pass `--layout scroll` to the `edition` command:

```json
{
  "title": "Today",
  "layout": "scroll",
  "sections": [ ... ]
}
```

Try the
[sample book](template-rendering/examples/book-edition.html) (fictional
stories); [the kit's AGENTS.md](template-rendering/AGENTS.md#the-book-layout)
has the details, including the reel photo's `"photo"` and `"photo_credit"`.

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
GitHub can do this, Claude and Muse included. For today's news, the
agent finds the stories; it's news turns them into the page.

## What makes it different

### 1. Well-tested preferences, built in

Most "make it pretty" prompts start from zero every time. it's news ships
the editorial taste that made its pages work, written down where an agent
reads it and enforced by code, so every page gets it, whichever model
writes the story:

- **Which picture answers which question.** The
  [catalog](template-rendering/agent/catalog.md) maps reader questions to
  templates ("Where does it run?" → map, "Can I guess it first?" → game),
  with when to skip each one.
- **How to write for a phone.** The
  [writing guide](template-rendering/agent/writing.md) covers hooks (one
  concrete idea, about 12 words or 20 Chinese characters, never
  clickbait), headlines, 2–3 key points, what each story means for you
  and the follow-up question it leaves you with, in English or 繁體中文.
- **Taste rules, enforced.** Character limits are the word budget, so a
  long storyboard fails the check. At most one game or reactive scene per
  page, and never on grave news. Only one showpiece story opens with a big
  number.
- **Facts are checked, not trusted.** Every figure must appear in the
  article and every quote must match it word for word, or the page doesn't
  render.

All of it is covered by 314 tests that run on every change.

### 2. Any news text becomes a beautiful page

<p align="center">
  <img src="docs/images/phones.png" width="900" alt="Three phones showing a fictional edition: a feed of story cards with hook lines, one story opened to show a guessing game and a scale, and the same feed in dark theme.">
</p>

- **Made for phones.** An edition reads like a feed: each story is one card
  with its headline, a **hook**, the one line that says why it matters,
  and **what it means for you**. The details open with a tap, and every
  story ends on a follow-up question. Wide screens open everything.
- **More than a dozen templates**, from maps and timelines to games you play and
  numbers you scratch to reveal (table below).
- **Maps you can zoom.** Pinch, or Ctrl or Cmd and scroll, and the map
  fades to closer layers made for that zoom: a finer coastline, then
  province and state lines in large countries. Town names fill in as you
  go, so a map of the province names its main towns and a close look at
  one city names its suburbs.
- **One file, no network.** Each page is a single HTML file with light and
  dark themes. Send it, host it, or open it offline.
- **Any language.** The page's own words (headings, buttons, credits) live
  in a labels file. A complete Traditional Chinese file is ready in
  [template-rendering/labels/](template-rendering/labels/zh-Hant.json).

<p align="center">
  <img src="docs/images/scenes.png" width="900" alt="Eight scenes from the fictional examples: a route map, a guess-the-number game, a river-level scale, a bar chart, a step-by-step flow, a train-or-plane comparison, a budget breakdown and a line chart.">
</p>
<p align="center"><sub>Every sample on this page is fictional. <a href="template-rendering/examples/english-edition.html">Open a whole edition</a>, or <a href="template-rendering/examples/book-edition.html">the same kind of edition as a book</a>.</sub></p>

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
  prints everything the model needs in one block of text. Save its JSON
  reply, run `check`, and hand back any messages: each one names the
  field, what's wrong and how to fix it.
- **Coding agents** follow [AGENTS.md](AGENTS.md): ask one working in this
  repo to "present this article".
- **As a skill:** install it once and the agent knows the whole workflow
  (see [below](#install-as-an-agent-skill)).
- **No setup at all:** give an agent the repo's link, or ask it to find
  the repo on GitHub ([above](#start-in-one-step-give-your-agent-the-link)).
  For a daily brief, the agent gathers the news and it's news renders it;
  the kit itself doesn't search for news.

Before each edition, an agent may sync its clone to main, so every page
renders with the latest templates and rules. Skip the sync if you
customised the kit.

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
