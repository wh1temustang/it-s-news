---
name: its-news
description: Turn a news article into a short visual page — a checked, single-file HTML edition with scenes (maps, timelines, games, scales) instead of a wall of text. Use when the user asks to present, storyboard, render or visualise a news article, or to build a daily visual news edition.
---

# it's news

Turn one news article into a short visual page: a headline plus a few
scenes, each answering one question a reader would ask, drawn from
pre-built templates (map, timeline, scale, flow, breakdown, list, game,
quote, voices, reactive and more). Code checks the storyboard against
the article and renders a single self-contained HTML file — no network,
light and dark themes, any language via a labels file.

This skill is the front door. The full rules live in the repo checkout
alongside it; read them, don't work from memory.

## When to use it

- The user asks to present, storyboard, render or visualise a news
  article, or to make a daily news brief visual.
- The user asks for a visual edition of several articles (a manifest of
  one-article stories).
- Do not use it to search for news: the skill renders articles, it does
  not gather them. The user (or another agent) supplies the article.

## Setup

Work from a clone of this repo. From `template-rendering/`:

```bash
python3 -m venv .venv && .venv/bin/pip install -e ../common -e .
```

The checker and renderer live in `common/`; the templates, labels and
drawing code live in `template-rendering/`.

## Workflow

1. Read `template-rendering/agent/runbook.md` (the agent guide:
   pipeline, rules, template table and formats in one file) and
   `template-rendering/agent/writing.md` (how to word hooks, headlines
   and key points) in full. Do not work from memory. Then read the
   schema of each template you pick
   (`template_rendering/templates/<id>/schema.json`).
   `agent/prompt.md` and `agent/catalog.md` are the long form of the
   same rules; you don't need them.
2. Read the whole article. Sum it up in one sentence for yourself:
   who did what, and why it matters. Every scene serves it.
3. Write the storyboard as `<article>.storyboard.json` next to the
   article, following the guide.
4. Run `python -m template_rendering check <article.md>
   <storyboard.json>` and fix every problem it reports. Repeat until
   it passes. Never change the article to make the check pass.
5. Run `python -m template_rendering render <article.md>
   <storyboard.json>`. The page goes to `output/<article>.html`.
6. Report which templates you chose and why, plus anything the
   article couldn't support.

For an edition of several articles: write one storyboard per article,
list them in a manifest (see `template_rendering/edition.py` and
`template-rendering/examples/book-edition.json`), then run
`python -m template_rendering edition <manifest.json>`.

Try it first on a committed example:
`template-rendering/examples/fallowfield-snow.md` with its
`fallowfield-snow.storyboard.json` — both fictional. Render and open
`output/fallowfield-snow.html`.

## Non-negotiable rules

- **Every number and quote comes from the article, written the way the
  article writes it.** No computing, rounding, converting units or
  deriving figures the article does not state. Geography (map
  coordinates) is the one exception. The checker rejects anything
  ungrounded.
- **One article is one news event.** Never merge distinct news items
  into one article, and never let one scene render facts from two
  different items.
- **A headline names the topic in plain words — no numbers.** The
  numbers live in the scenes below; the dek doesn't restate them.
- **No key figure appears in more than one scene.** Once a number has
  been shown, no other scene shows it again.
- **A big number never stands alone.** Past what intuition can hold,
  give it as a multiple of a reference the article states, or as a
  comparison to something the reader already knows.
- **Never a game or a reactive scene on grave news** — deaths,
  disasters, war, suffering. At most one game and at most one reactive
  scene per page; a dull scene is worse than none.
- **Say what every story means for the reader** in `for_you`: one or two
  concrete sentences, under the headline — what to do and by when, or how
  it touches their day, or an honest "little changes for you". Write for
  the edition's reader when you know who that is; never invent facts
  about them; grounded in the article.
- **End every story with one researched follow-up question** in
  `bottom_line`, in the article's language, grounded in the article.
- **The checker verifies mechanical things only** (grounding, schema,
  structure). Writing quality is your job, verified by the prompt's
  self-check, not by code.

## References

- Agent guide (start here): `template-rendering/agent/runbook.md`
- Long form of the same rules, as one prompt for an LLM with no repo
  access: `template-rendering/agent/prompt.md` and
  `template-rendering/agent/catalog.md`
- How to work in this folder: `template-rendering/AGENTS.md`
- Fictional examples with storyboards and rendered pages:
  `template-rendering/examples/`
- Other approaches in this repo (not covered by this skill):
  `animated-explainer/` (click-through vector animation) and
  `meme-rendering/` (Reddit-style meme posts).
