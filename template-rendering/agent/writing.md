# Writing guide: hooks, headlines and key points

The words on an it's news page are written by an AI agent, so the page can
only be as gripping as the agent's writing. This guide is how to write them.
Read it with the agent guide, [runbook.md](runbook.md) (or
[prompt.md](prompt.md), its long form), before you write a storyboard; the
guide says *what* each field holds, this guide says *how* to word it.

## How people read the page

Most readers open an edition on a phone, between other things, and scroll
the way they scroll a social feed. On a phone each story is a card: the
topic, the **headline**, the **hook**, **what it means for you**, and a
button that opens the rest (the dek, the scenes and the follow-up
question). So:

1. The headline says what the story is about. The eye lands on it.
2. The hook says why it matters. It decides whether the reader taps.
3. What it means for you (`for_you`) turns the story toward the reader:
   what they need to do, or how it touches their day.
4. The scenes give the details, one question each, for readers who tap.
5. The follow-up question closes the story with what to watch next.

If a reader only ever sees headlines, hooks and what it means for them,
they should still come away knowing the day's news and why it matters to
them. Write for that reader first.

## The hook

`headline.hook` is one short line: the single most important fact or
consequence of the story, said the way you'd tell a friend.

- **One idea.** The one thing a reader should remember. If you need "and"
  to join two facts, keep the bigger one.
- **Concrete.** Who or what, and what changed. Name the thing; skip the
  abstraction. "The Vienna–Barcelona sleeper is back" beats "Rail travel is
  changing".
- **Short.** About 12 words in English, about 20 characters in Chinese,
  never more than the schema's 80 characters. It must fit two lines on a
  phone.
- **Different from the headline.** The headline names the topic; the hook
  adds the turn, the stake or the consequence. Never restate the headline.
- **True and grounded.** The checker grounds every number in the hook like
  any other field. Use a number only when it *is* the news ("the loaf weighed 4.6 kg"),
  copied as the article writes it, and never a game's answer: the game is
  where that number is revealed.
- **Active voice, present tense, no hedging stack.** "Council keeps the
  pool open", not "The pool is set to potentially remain open".
- **Attribute claims** the way the article does: "Police say…", "公司稱…".

### Hooky, not clickbait

A hook earns the tap by being specific, never by hiding the point.

- Don't ask a question the card doesn't answer ("你絕對估唔到…？").
- No "shocking", "you won't believe", "震驚", "驚爆", "竟然".
- No exclamation marks, no emoji, no ALL CAPS.
- Don't exaggerate: "record" only when the article says record; "first"
  only when the article says first.
- Grave news (deaths, disasters, war, crime, illness) gets a plain, calm
  hook: the fact and who it affects, nothing playful.

### Good and weak hooks

All from the fictional stories in `examples/`.

| Story | Weak | Better |
|---|---|---|
| Night train | A new rail service has been announced | Board after dinner in Vienna, wake up by the sea in Barcelona |
| Pool vote | A decision was made about the pool | The Riverside Pool stays open this winter after all |
| Bike lanes | Council reaches a decision on bike lanes | Fewer people were hurt on the corridor, so the lanes stay |
| 夜車 | 鐵路服務有新安排 | 維也納食完晚飯上車，第二朝喺巴塞隆拿海邊醒 |
| 大雪 | 天氣情況備受關注 | 守咗 17 年嘅降雪紀錄，一日就破咗 |

## Headline and dek

- `title` names the topic in plain words, with no numbers (see the
  prompt). It's the label; the hook is the punch.
- `dek` is one complete sentence with what happened and the context a
  first-time reader needs. On a phone it sits inside the fold, so it can
  carry what the hook leaves out: who, when, where.
- If you write no hook, the dek takes its place on the card. That's why the
  dek must also make sense on its own.

## Key points (list rows)

Most stories in a daily edition carry a `list` scene: two or three key
points. Each row is what a reader sees after tapping, so:

- **Two or three rows.** One fact per row. Four is a lot on a phone; if
  you have more, the story probably needs a different template.
- **Short.** About 15 words in English, about 25 characters in Chinese.
- **Lead with the new part.** Put the subject and the change first, the
  context after. "Ticket prices start at €49" not "Starting from €49,
  ticket prices…".
- **Numbers inside the sentence**, copied as the article writes them.
  Never split a row into a label and a value.
- **No repeats.** A row never restates the hook, the headline or another
  scene.
- **Rows add up to the story.** Read the hook, then the rows: together they
  should answer what happened, why it matters, and what happens next.

## What it means for you

`for_you` answers the question every reader brings to every story: *what
does this have to do with me?* It sits under the headline, above the
fold, so it is often the last thing a phone reader sees before scrolling
on. A reader who reads only the hook and this line should know whether
to act, to care, or to move on.

- **One or two short sentences.** About 30 words in English, about 50
  characters in Chinese, never more than the schema's 200 characters.
- **Action first.** If the reader has something to do — file, pay,
  update, book, avoid a road — say what and by when, as the article
  dates it: "Owners must file the declaration by March 31."
- **Otherwise, concrete impact.** Name the thing that changes for them:
  the bill, the commute, the app, the flight. "The 25 bus will stop at
  the new hospital from Monday" beats "Transit is changing".
- **Write for the edition's reader.** When the user or host says who
  reads the edition (a city, a job, a hobby, where they travel), use it:
  a Vancouver reader gets the Vancouver angle, a streaming engineer the
  angle on their industry. Without that, write for an ordinary reader
  where the story happens.
- **Honest when it barely matters.** "Little changes for you day to day,
  but it is part of a wider shift to…" is a good line when the article
  supports the shift. Don't stretch a far-off story into a personal one.
- **No invented facts about the reader.** You don't know if they drive,
  rent or own; write "If you…" for a case.
- **No repeats, no advice, few numbers.** It adds the reader's angle,
  never restates the hook, the dek or a scene; it says what changes, not
  what to think or buy; at most one number, as the article writes it.
- **Grave news:** calm and practical — who is affected and where the
  article says to get help or information.

| Story | Weak | Better |
|---|---|---|
| Pool vote | This decision affects residents | If you swim at Riverside, your winter swims go ahead: the pool opens for the winter season on November 1. |
| Night train | Travel options are expanding | If you travel between Vienna and Barcelona, you can sleep the trip instead of flying. Tickets go on sale on March 20. |
| River gauge | The flood may affect people | If you use the riverside path, it stays closed until the gauge falls back below 4.0 m. |
| 大雪 | 對市民有影響 | 如果你行 Willow Brook 小路，預咗雪好深；大路已經剷好，學校冇停課。 |

## The follow-up question

`bottom_line` closes the story with one sharp question (see the prompt).
On a phone it's the last thing in the fold, so make it the one a reader
would actually ask next: when, how much, who decides. It picks up where
`for_you` stops — what to watch once the reader knows how the story
touches them — and never restates it.

## Writing in Traditional Chinese (繁體中文)

The same rules apply, with these on top.

- **Traditional characters only.** Never mix in Simplified (视频, 网络,
  软件). Check names and quotes you translated too.
- **Pick one register per edition and keep it.** Written Chinese (書面語:
  的、是、在、沒有) or Cantonese (口語: 嘅、係、喺、冇). Never switch
  mid-story. Follow the edition's labels file or the reader's request.
- **Vocabulary for the reader's region.** Hong Kong readers say 網絡、軟件、
  質素、短片; Taiwan readers say 網路、軟體、品質、影片. Pick the set that
  matches the edition and stay with it.
- **Full-width punctuation:** ，。：；！？、「」『』（）. Use 「」 for
  quotes, not "" — except inside a verbatim quote field, which copies the
  article exactly. Half-width digits and Latin letters: 3.2 億、Netflix.
- **Units after the number**, as Chinese writes them: 1,087 億美元、42 厘米,
  and set `unit_after: true` on games (see the prompt). Copy the article's
  units; never convert 億 to "hundred million" or back.
- **Brand and product names** stay as the source writes them (Netflix,
  YouTube TV, VMware) unless there's a well-known Chinese name (蘋果、微軟).
- **Lengths:** a hook of about 12–20 characters, a key point of about
  15–25. Chinese packs more meaning per character; count characters, not
  words.
- **No padding words.** Drop 進行、有關、方面、一個、目前 when the
  sentence works without them. 「公司對系統進行了升級」→「公司升級了系統」.
- **Spaces:** none between Chinese characters; one space around a Latin
  word or number is optional, but be consistent within the edition.

## Self-check

Before you run the checker, read only the headlines and hooks of the whole
edition, top to bottom, as a phone reader would:

- Does each hook say one concrete thing, different from its headline?
- Would you know the day's news from these lines alone?
- Does every story have a `for_you` that says, concretely and honestly,
  what it means for the reader — and a `bottom_line` question that
  doesn't repeat it?
- Is any hook clickbait, a question, exaggerated, or playful on grave news?
- Is every hook within about two phone lines?
- In Chinese: one register, Traditional characters only, full-width
  punctuation?
