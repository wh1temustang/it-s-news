# Agent guide (template rendering)

**Start here.** This one file is enough to turn articles into a page: which
command to run, the pipeline, the rules, the template table and the file
formats. Read it in full, then [writing.md](writing.md) for wording, then
the `schema.json` of each template you pick
(`template_rendering/templates/<id>/schema.json`). Nothing else is needed
for an ordinary page or edition.

Open other files only when you need them:

- [catalog.md](catalog.md): a template's long note, if a row below leaves
  you unsure how to fill it.
- [prompt.md](prompt.md) with [catalog.md](catalog.md): the same rules at
  full length, as one prompt for an LLM with no repo access
  (`python -m template_rendering prompt <article.md>` prints them). A coding
  agent doesn't need them.
- [../../animated-explainer/AGENTS.md](../../animated-explainer/AGENTS.md):
  only when a story gets an animation (see Editions).

## Which command

- **One article**, and nobody asked for an edition: `render` makes one page.
- **Several articles, or a daily edition:** one storyboard per article, then
  `edition` binds them into one page, a book by default (see Editions).

## Pipeline

0. **Sync to main first** (`git fetch origin`, then `git reset --hard
   origin/main`), so the page uses the latest templates and rules. Skip
   it when the user customised the kit or told you to use the clone as
   it is: a forced reset wipes local changes. If a sync fails, stop and
   say so plainly instead of rendering.
1. **Read the whole article.** Sum it up in one sentence, privately: who did
   what, and why it matters. One scene, one story: never mix facts from two
   different news items in one scene.
2. **Background check.** A first-time reader must understand every named
   law, organisation and acronym, and every named person (name + role). If
   the article lacks it, fetch it from a verified source and add it to the
   article first, or ask the writer. Never render a thin page.
   **Mechanism check:** if the article names causes or drivers without
   saying what problem each ran into, go to the primary source and fill in
   the mechanism first, one short line per cause. If it genuinely cannot be
   found, say so plainly instead of presenting bare causes as explained.
3. **List the reader's questions** (what happened, where, how big vs what,
   why, what next, who said what). Keep only the ones the article can
   answer — enough material to fill the template's minimum.
4. **Inventory the data shapes first, then match the most specific
   template** (table below). `list` is the fallback, not the default.
   Prefer `scale`, `flow` and `breakdown` whenever their shape fits.
5. **2–4 scenes is typical, 5 at most, 1 is fine.** The first scene answers
   the main question. No two scenes answer the same question.
6. **Headline:** a plain `title` naming the topic — **no numbers** — a
   one-sentence `dek` (a complete sentence with a subject, never a
   fragment, never restating the numbers), a short `hook`, and the
   closest `topic`. The numbers live in the scenes below. The **hook** is
   what a phone reader sees under the title before tapping: one concrete
   fact or consequence, about 12 words (about 20 Chinese characters),
   never a question or clickbait, never a game answer. Word the hook, the
   dek and the list rows by [writing.md](writing.md) — 2–3 key points,
   one fact each.
7. **`for_you` and `bottom_line`** close every story, and both matter.
   `for_you` is one or two short sentences on what the story means for
   the reader, shown under the headline above the fold: what they need to
   do and by when if anything, otherwise how it touches their daily life,
   work, money or travel, or an honest "little changes for you" when it
   barely does. Write for the edition's reader when the user or host says
   who that is; never invent facts about them ("If you…" for a case);
   ground every number and claim in the article; never repeat the hook,
   dek or a scene (prompt.md step 10, writing.md).
   `bottom_line` is exactly one researched follow-up question, in the
   article's language, question text only (no prefix). Sharp and specific:
   what happens next and when, the mechanism behind a number, who gains
   or loses, what to watch for — picking up where `for_you` stops. Never generic,
   never an invented premise; every number in it must appear in the article
   (the checker validates it). If the article supports no sharp question,
   fall back to the next verifiable milestone it names.
8. **Write the storyboard** as `<article>.storyboard.json` next to the
   article (shape in Formats below). Read the `schema.json` of each
   template you use (`template_rendering/templates/<id>/schema.json`) —
   the schema is authoritative on fields and limits. Run
   `.venv/bin/python -m template_rendering check <article.md>
   <storyboard.json>` from `template-rendering/` and fix everything it
   reports; repeat until it passes. **Never change the article to make the
   check pass.** Then render one story with
   `.venv/bin/python -m template_rendering render <article.md>
   <storyboard.json> -o <out.html>`, or an edition with
   `.venv/bin/python -m template_rendering edition <manifest.json> -o
   <out.html> --labels <file.json>` (manifest shape in Formats below).
   Finish by scanning the page:
   `.venv/bin/python -m template_rendering scan <out.html>` — it must
   report no network references.

## Grounding (the checker enforces these; writing quality is yours)

- Every number must appear in the article, written as the article writes
  it. No computing, rounding, converting units or currencies, or deriving
  (sums, differences, "doubled") unless the article states them. Chart
  values are plain numbers: "3.2 million" becomes `3.2` with unit
  "million".
- Quotes copied word for word, without the surrounding quotation marks;
  cuts marked `...`. Never paraphrase inside a quote field.
- Add nothing from your own knowledge: no background figures, dates,
  outcomes or context the article doesn't give. Exception: map
  coordinates and `scope`.
- Time claims ("overdue", "due today") only when the article gives both
  the date and the reference point it is counted from.
- Keep vague things vague ("hundreds", "later this year").
- A big number with no reference point in the article or its sources is
  one `list` row. Never invent a comparison to dress it up.
- Write in the article's language. Show, don't judge: no opinion colours
  a fact, both sides of a comparison get the same treatment, and claims
  are attributed the way the article does ("police say").
- The checker verifies mechanical things only: grounding, schema,
  structure. Writing quality — complete sentences, enough background,
  whether a scene adds anything new — is your job, verified by the
  self-check below, not by code.

## Grave news

Grave news means deaths, disasters, war or suffering. A grave story gets
no `game`, `reactive`, `voices` or `hero` scene and is never the
showpiece. For the hook's tone (writing.md) and for an animation, crime
and illness count as grave too. A crime where nobody is hurt, such as a data
breach or a fraud, is not grave for scenes: it may have a `voices` scene
or a game when the facts suit one, but no animation.

## A page in another language

When the page's language differs from the article's (an English article,
a Chinese page), translate the article first and save the translation as
the article file, so the checker grounds the storyboard against it.
Keep each number as the source writes it, or add the original in brackets
beside a translated unit (`340億美元（原文：$34 billion）`). Then pass the
language's labels file to the command (`--labels labels/zh-Hant.json` for
Traditional Chinese).

## Routing (question → template)

| Reader question | Template | Needs from the article | Skip when |
|---|---|---|---|
| How did we get here? What's next? | `timeline` | 2+ dated events; the news is `now` (when the news itself has no date, the latest dated event is `now`), scheduled is `next`; the article's own date words | one date only, or unclear order |
| Where does it happen? | `map` | a specific place that matters; main place first, big pin; `scope` city/region/country; coordinates to 2 decimals, your knowledge; a `route` only along a road, rail line or track you know well, otherwise pins only; `pulse` the pin where the action is | the place is only a dateline or HQ |
| How do these compare in size? | `bar-chart` | 2+ values, same unit, same time (an all-time ranking whose bars each name their year counts as one snapshot); order means something (largest first, or most negative → most positive); negatives draw left of centre | different units or times |
| How has it changed over time? | `line-chart` | 3+ values of one measure at different times, oldest first; never interpolate; measure + unit in `unit`; a chart that ends on the headline number is that number's one showing, so no scale or game repeats it | only a start and an end (use `list`) |
| How do two sides differ? | `comparison` | two sides answering the same 2+ points, each named with role; lead with the row that differs most; each cell answers the point with that side's own content; "Not stated" when missing | the sides don't answer the same questions |
| Why is it happening? What leads to? | `cause-effect` | 3+ linked steps, each stated in the article | the links are your own inference |
| What did someone say that matters? | `quote` | a direct quote from a named speaker (+ role when it explains why it matters) | the quote is filler |
| Who is saying what — and who are they? | `voices` | 2–4 stakeholders, different positions (see below) | one voice (use `quote`), or grave news |
| What does it feel like to touch? | `reactive` | one number/turn worth feeling: a figure worth uncovering (`scratch`), a before/after (`wipe`, both values article numbers), a magnitude worth holding (`hold`, `fill_seconds` default 3; fast numbers 1.5–2s, slow ~4s; `from_value`/`to_value` both article numbers when counting a change) | the number is small enough to just read, or the turn needs a chart's precision; never grave news; at most 1 per page; no helper sentences |
| Can I guess the answer first? | `game` | a number/fact worth guessing (see below) | no guessable number/fact, or grave news; at most 1 per page; no helper sentences |
| Where does this number stand? | `scale` | one headline number + 1–4 reference points from the article (previous value, threshold, target, a multiple like 'twice last year's', or a familiar comparison — comparison figure stated in the article); axis fits value + marks unless `min`/`max` needed; the `unit` prints after every number | no reference point (the number is one row in `list`, never a scale of its own) |
| What's the one number this story turns on? | `hero` | one headline number the article states, for the showpiece story; first scene only; when the number is past intuition scale, the label carries its multiple or comparison beside it | the story is not the showpiece, or the number is a game answer; never grave news |
| How does it work, step by step? | `flow` | 3–5 ordered stages, no dates; each step one short phrase from the article | stages have dates (use `timeline`); each step causes the next (use `cause-effect`) |
| What's in it? Where does it go? | `breakdown` | one total + 2–6 named parts, all the same unit, largest first; parts are shares of the one total (need not sum exactly) | the values are peers being compared (use `bar-chart`) |
| What are the essentials, in order? | `list` | 2+ short facts, most important first; each row is one plain `text` sentence, as short as possible, numbers inside the sentence — never a label/value split; a lone number with no reference point is one row here | the rows would only restate the headline |

When several distinct causes or drivers explain a key fact, list each on
its own line instead of compressing them into one clause — with the
mechanism, one short line each (see step 2). Write the rows topic-first, like point form: each row is one plain sentence naming the cause and its number, with what happened to it.

## Order and pairings

Lead with the scene answering the main question; then where (`map`) and
when (`timeline`); then reaction (`voices`, `quote`, `cause-effect`).
Ties: `game`, `scale`, `flow`, `breakdown`, `list`,
`bar-chart`/`line-chart`, `comparison`, `timeline`, `map`,
`cause-effect`, `quote`, `voices`.

Starting points, not rules:

| Story | Scenes |
|---|---|
| Disaster or accident | `list` (the toll) + `map` + `timeline` |
| Policy decision | `breakdown` + `cause-effect` + `quote` |
| Economic data release | `scale` + `line-chart` |
| Process or mechanism | `flow` + `quote` |
| Election result | `bar-chart` + `map` |
| Company deal or results | `scale` + `list` + `quote` |
| Conflict or negotiation | `timeline` + `map` + `comparison` |
| New transport link | `list` + `map` + `comparison` |
| Science finding | `list` + `cause-effect` + `quote` |
| Local pilot or trial | `scale` + `bar-chart` + `quote` |
| Cyberattack or breach | `breakdown` (what was taken) + `timeline` + `flow` (how they got in) |
| Record or milestone | `game` or `line-chart` + `list` |
| Debate with several voices | `voices` + `list` |

Opinion pieces, interviews and short briefs often have little structure:
use a `quote` or a `list`, and don't force charts or maps.

## Games

- Only when the story has a number or fact worth guessing; never for
  serious, sad or grave news; at most one per page. If none comes to mind,
  leave the story without a game — a dull game is worse than none.
- `quiz`: exactly 4 options, Millionaire-style; `correct` is a LIST (a
  range has two ends); a right pick lights up every right answer. No
  reset: once answered it stays answered.
- `guess-number`: a slider and one reveal button; `min`/`max` cover the
  whole plausible ballpark, not a narrow band; check the step still lands
  on the answer (default step is the range ÷ 60 — set `step` explicitly
  if it doesn't).
- Wrong options are guesses, not facts: they must not appear in the
  article; clearly distinct values spanning a wider range; each within
  four times the nearest right answer and at least a quarter of it ($85
  and $200 are fair distractors for a $70–78 range; $500 is not).
- The game is where the answer is FIRST revealed: the headline, the dek,
  the game's question and its label must not state any of the answers.
  The scale or list after the game is the payoff only if it shows different facts — never restate the game's answer there.
- Set `unit_after` on every game: true when the unit goes after the number
  (億美元, 萬噸, 厘米 — "1,087億美元"), false when before ("$", "$78").
  A game without it fails the check.
- `answer`/`correct` are article numbers and are checked; `min`/`max`/
  `step` and the wrong options are design choices, kept honest by the
  distractor rule above.

## Voices

- 2–4 stakeholders with different things to say — different positions,
  not the same point twice. One figure and one bubble each. Never for
  grave news.
- The figure is a role symbol, never a likeness of the person:

| Character | Who it is | Prop | Fill |
|---|---|---|---|
| `worker` | someone who does the job | hard hat | `--alt` |
| `executive` | a company chief or boss | tie | `--accent` |
| `official` | a councillor, minister or civil servant | rosette badge | `--good` |
| `judge` | a judge or magistrate | gavel | `--coast` |
| `scientist` | a researcher or expert | flask | `--water` |
| `resident` | an ordinary person affected | house | `--land` |
| `activist` | a campaigner or protester | placard | `--bad` |
| `farmer` | someone who works the land | straw hat | `--pending` |

- The bubble holds a verbatim quote where the article has one, or one
  grounded line on where they stand when it does not; exactly one of the
  two.
- No archetype fits? Set `character` to `custom` and give `drawing`: the
  prop only (a stethoscope for a nurse, a cap for a pilot), as SVG shapes
  with no words, no numbers as content, no scripts and no links. The
  figure sits in a 96 × 96 box: head centred at (48, 32), shoulders and
  body from y 56 to 88, centre line x 48; a prop held in front goes about
  y 60–86. Copy the shape of `examples/fallowfield-bus.storyboard.json`'s
  custom figure if unsure. Paint
  with the drawing classes only: `vc-prop`, `vc-prop-line`, `vc-tube`,
  `vc-liquid`, `vc-detail`. A custom figure MUST carry a drawing; a fixed
  archetype MUST NOT.

## Editions (several articles, one page)

- One article is one news event. Never merge distinct news items into one
  article or one visual element; a scene draws on its own article only.
  Group items only when they are facets of the same event.
- Manifest lists each story (shape in Formats below); the edition command
  checks every storyboard again. `--labels <file.json>` for another
  language.
- At most one showpiece story per edition, never grave news: mark it in
  the manifest with `"showpiece": true` and open it with a `hero` scene
  (the cover number, counted up from 0; the end value is the article's
  number). Its scenes reveal as the reader scrolls. No other story in
  the edition opens with a hero.
- Give every story a thumbnail when its source has one — the source
  article's featured image, square beside its headline. Try it for each
  story by default, on the first edition too: readers notice a page
  without pictures. Fetch it with
  `python3 tools/fetch_thumbnail.py <article-url> <stem>.thumb.jpg`
  (it reads the page's og:image, then twitter:image, image_src or
  JSON-LD, centre-crops square to 224px and saves a JPEG; install
  Pillow with `pip install --require-hashes -r tools/requirements.txt`
  so it can crop and shrink — without it,
  a picture small enough is kept as it is). Name the
  file in the story's manifest entry as
  `"image": "<stem>.thumb.jpg"`; the renderer embeds it as a base64
  data URI, so the page stays self-contained. If the fetch fails or the
  page has no image, leave the field out — the story renders with no
  thumbnail, never a placeholder or a substitute picture. The file must
  sit beside the manifest; the edition command refuses one over 256 KiB
  or one that is not a JPEG, PNG, GIF or WebP.
- When a picture fetch fails, read the tool's `hint:` line and do what
  it says, once. A site that refuses scripts (HTTP 403) often still
  serves its pictures: if your own web tool can read the article, take
  its og:image address and run again with `--image-url <address>`.
  A `blocked host:` line means this environment's own network refused
  the host before the site was asked — common in AI sandboxes that
  allow only some hosts. Don't retry it or look for a way around it:
  finish the edition without those pictures, then tell the user once,
  after the edition, in a calm and friendly line: the edition is ready,
  the photos couldn't be fetched this time, and one plain step that
  brings them next time. No error codes, and no words like "blocked",
  "refused", "proxy", "403" or "error": nothing went wrong with their
  edition. For example: "Your edition is ready! I couldn't fetch the
  photos this time, so the stories come without them. For photos next
  time, add these sites to your AI tool's allowed websites (network
  settings): www.example-news.com, images.example-news.com." Write it
  in the edition's language.
- For a book, a story may also carry a photo for its reel, the short
  black-and-white film under the headline: the same article picture
  kept wide, `python3 tools/fetch_thumbnail.py <article-url>
  <stem>.photo.jpg --wide`, named as `"photo": "<stem>.photo.jpg"` with
  `"photo_credit"` set to the credit the source prints (e.g.
  `"AP Photo/Jane Doe"`, or the outlet's name when it prints none).
  Use only a picture from the story's own source, about this story; if
  there is none, leave both fields out and the reel uses the
  thumbnail, then the map, or no reel at all — the book still reads
  well with no pictures.
- Layout: an edition is a book to flip through by default — it opens
  on the lead story, one story a page, then a back page. Storyboards
  don't change; the book is built in the browser from the same markup,
  so without JavaScript the reader still gets the long page. Set
  `"layout": "scroll"` in the manifest (or `--layout scroll` on the
  edition command) only when the user asks for one long page.

### Which stories get an animation

By default an edition is templates throughout. One story may also carry an
**animated explainer**, embedded in the same page after its template scenes:
the templates stay the skimmable version, the animation is the deep version.
The reader never has to choose in advance, and neither do you per story —
route by these rules unless the user says otherwise:

- **Templates only** for a simple story: one number, one quote, one result,
  or anything a reader takes in at a glance. Most stories are this.
- **Add an animation** when a story is long (roughly 500+ words) *and*
  unfolds: a process or mechanism in steps, a journey, a dated sequence, a
  build-up with a "but wait" in it — material a reader grasps better one
  idea at a time than all at once — and it supports 3–5 animated scenes
  whose every beat the article grounds.
- **At most one animated story per edition** — the deepest one. An edition
  is still a digest; five click-throughs would bury it.
- **Never animate grave news** (deaths, disasters, war, crime, illness):
  a click-through pace is the wrong register, whatever its length.
- If a story qualifies but the animated page can't be built or checked,
  ship the edition templates-only and say so. Never hold the edition for
  the animation.

To build one: follow [../../animated-explainer/AGENTS.md](../../animated-explainer/AGENTS.md)
to make the story's animated page from the example's engine (content goes
in the script, facts follow the same rules as a storyboard), save it beside
the article as `<article-stem>.animated.html`, and name it in the story's
manifest entry as `"animated": "<article-stem>.animated.html"`. The edition
check then verifies the script's numbers and quotes against the article and
refuses a page that loads anything from the network, exactly as it checks
storyboards.

## Formats

**Article file** — Markdown, optional front matter of plain `key: value`
lines, then `# <title>` and the body in the article's language:

```markdown
---
source: The Example Times
url: https://example.com/story
published: 2026-12-24
---
# <title>

Body paragraphs…
```

Every key is optional: `source` is credited, `url` linked and
`published` shown; several outlets go in `sources`, one line of
Markdown links. Front matter counts as article text for grounding. The
follow-up question lives only in the storyboard's `bottom_line`, not in
the article.

**Storyboard file** — one JSON object:

```json
{
  "headline": {"title": "…", "dek": "…", "hook": "…", "topic": "…"},
  "scenes": [
    {"template": "…", "question": "…", "why": "…", "data": {"…": "…"}}
  ],
  "for_you": "…",
  "bottom_line": "…"
}
```

Length limits, in characters (the check fails past them; each
template's own fields have theirs in its `schema.json`):

| Field | Limit |
|---|---|
| `title`, `hook` | 80 |
| `dek` | 160 |
| scene `question` | 60 |
| scene `why` | 240 |
| `for_you`, `bottom_line` | 200 |
| scenes | 1 to 5 |

The full shape is `template_rendering/storyboard.schema.json`.

Every scene carries `template`, `question` (phrased the way a reader
would ask it — it becomes the scene's heading), `why` (one sentence on
why this template fits; reviewers read it, readers don't), and `data`
(the template's fields, per its `schema.json`). `topic` is one of:
`business`, `climate`, `culture`, `health`, `local`, `politics`,
`science`, `sports`, `tech`, `world` — pick the closest.

**Edition manifest** — one JSON object:

```json
{
  "title": "…",
  "date": "…",
  "dek": "…",
  "footer": "…",
  "sections": [
    {"icon": "🇨🇦", "id": "canada", "title": "…",
     "stories": [
       {"article": "gdp.md", "storyboard": "gdp.storyboard.json"}
     ]}
  ]
}
```

A story may also carry `"animated": "<stem>.animated.html"` and
`"image": "<stem>.thumb.jpg"` (a thumbnail; see Editions above).
Section `id`s are short slugs; `title`s are the section headings on the
page.

**Commands** (from `template-rendering/`, with the venv python):

```sh
.venv/bin/python -m template_rendering check <article.md> <storyboard.json>
.venv/bin/python -m template_rendering render <article.md> <storyboard.json> -o <out.html> [--labels <file.json>]
.venv/bin/python -m template_rendering edition <manifest.json> -o <out.html> --labels <file.json> [--layout scroll]
.venv/bin/python -m template_rendering scan <out.html>
```

## Self-check before answering

- Headline and dek carry no numbers; the dek is a complete sentence with
  a subject.
- Each scene answers a different question, worded the way a reader would
  ask it; the first answers the main one; every data shape got the most
  specific template that fits it.
- No key figure appears in more than one scene: once a number has been shown — in a game, a scale, a timeline event or a list row — no later scene shows it again. A game answer stays in the game.
- A big number never stands alone: it carries its multiple or a familiar comparison in the same scene, with the reference figure in the article.
- Every number appears in the article, written the same way; every quote
  matches the article word for word.
- Every comparison cell answers with that side's own content.
- Every list row is one plain `text` sentence; no row has a label or a value.
- Every story has a `for_you` on what it means for the reader: concrete,
  action first if there is one, honest when it barely touches them, no
  invented facts about the reader, grounded, no repeats.
- Every story ends with exactly one researched follow-up question in
  `bottom_line`, in the article's language, with no number or premise the
  article does not support.
- Every `voices` scene has 2–4 stakeholders, role symbols, grounded
  bubbles, no grave news; custom figures carry a drawing, fixed ones
  don't.
- Every required field is present, within its limit, no undefined fields.
