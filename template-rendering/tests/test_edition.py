"""Editions, labels in other languages, and multi-outlet credits."""
from __future__ import annotations

import dataclasses
import io
import json
import re
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from itsnews_common.article import Article
from itsnews_common.testing import external_loads
from template_rendering import article, cli, edition, storyboard
from template_rendering.kit import KIT, PACKAGE_DIR
from template_rendering.labels import Labels, LabelsError
from template_rendering.render import render_page

EXAMPLES = PACKAGE_DIR.parent / "examples"
MANIFEST = EXAMPLES / "edition.json"
NIGHT_TRAIN = (article.load(EXAMPLES / "night-train.md"),
               storyboard.load(EXAMPLES / "night-train.storyboard.json"))


def one_story_edition(**story) -> edition.Edition:
    a, sb = NIGHT_TRAIN
    return edition.Edition("Today", [edition.Section("travel", "Travel",
                                                    [edition.Story(a, sb, **story)])])


class ExampleEditionTests(unittest.TestCase):
    def setUp(self):
        self.edition = edition.load(MANIFEST)

    def test_it_loads_and_passes_the_check(self):
        self.assertEqual([s.id for s in self.edition.sections], ["travel", "cities"])
        self.assertEqual(edition.check(self.edition), [])

    def test_ids_are_unique_and_every_section_is_linked(self):
        html = edition.render(self.edition)
        ids = re.findall(r'\bid="([^"]+)"', html)
        self.assertEqual(len(ids), len(set(ids)), ids)
        for section in self.edition.sections:
            self.assertIn(f'href="#{section.id}"', html)
            self.assertIn(f'id="{section.id}"', html)
        self.assertIn('id="story-2-q1"', html)
        # The line chart's gradient is referenced by id, so it must be unique too.
        self.assertEqual(len(re.findall(r'id="lc-fill-', html)), 1)

    def test_each_story_keeps_its_own_topic_and_template_css_appears_once(self):
        html = edition.render(self.edition)
        self.assertIn('class="story-card" id="story-1" data-topic="world"', html)
        self.assertIn('class="story-card" id="story-2" data-topic="local"', html)
        self.assertEqual(html.count(KIT.load_templates()["list"].css), 1)


class MixedEditionTests(unittest.TestCase):
    def test_the_example_edition_mixes_templates_and_animation(self):
        ed = edition.load(MANIFEST)
        self.assertNotEqual(ed.stories[0].animated, "")
        self.assertEqual(ed.stories[1].animated, "")
        self.assertEqual(edition.check(ed), [])

    def test_the_animation_is_embedded_after_the_scenes(self):
        html = edition.render(edition.load(MANIFEST))
        self.assertEqual(html.count('<figure class="animated-embed">'), 1)
        self.assertEqual(html.count("<iframe srcdoc="), 1)
        self.assertIn('title="Night train to link Vienna and Barcelona"', html)
        self.assertLess(html.index('id="story-1-q1"'), html.index('<figure class="animated-embed">'))
        # The embedded page is data, not markup of this page: its ids stay
        # inside the srcdoc attribute and can't collide with the edition's.
        ids = re.findall(r'\bid="([^"]+)"', html)
        self.assertEqual(len(ids), len(set(ids)), ids)

    def test_an_animated_script_that_invents_a_number_fails_the_check(self):
        a, sb = NIGHT_TRAIN
        page = ('<script type="application/json" id="explainer">'
                '{"scenes": [{"kind": "title", "rank": 1, "beats": '
                '[{"do": "show", "title": "999 passengers"}]}]}</script>')
        ed = edition.Edition("T", [edition.Section("travel", "Travel",
                                                   [edition.Story(a, sb, animated=page)])])
        errors = edition.check(ed)
        self.assertTrue(any("animated script" in e and "999" in e for e in errors), errors)


class ThumbnailTests(unittest.TestCase):
    """A story's thumbnail: the source picture, square, beside the headline."""

    THUMB = "data:image/jpeg;base64,/9j/AAAA"

    def test_a_story_with_a_thumbnail_renders_it_beside_the_headline(self):
        html = edition.render(one_story_edition(image=self.THUMB))
        self.assertIn('<img class="story-thumb" src="data:image/jpeg;base64,/9j/AAAA" alt="">', html)
        self.assertIn('class="hero hero--with-thumb"', html)
        self.assertLess(html.index('class="story-thumb"'), html.index("<h3>Night train"))

    def test_a_story_without_a_thumbnail_renders_no_image(self):
        html = edition.render(one_story_edition())
        # The inlined stylesheet names the thumbnail classes, so assert on
        # the element, not the class name.
        self.assertNotIn('<img class="story-thumb"', html)
        self.assertNotIn('class="hero hero--with-thumb"', html)
        self.assertIn('<header class="hero">', html)

    def test_a_thumbnail_loads_nothing_from_the_network(self):
        html = edition.render(one_story_edition(image=self.THUMB))
        self.assertEqual(external_loads(html), [])


class CheckTests(unittest.TestCase):
    def test_story_problems_name_the_section_story_and_file(self):
        a, sb = NIGHT_TRAIN
        bad = {**sb, "scenes": [{"template": "list", "question": "Q",
                                 "data": {"rows": [{"text": "Fares start at €49."},
                                                  {"text": "The train costs 999 euros."}]}}]}
        ed = edition.Edition("T", [edition.Section("travel", "Travel", [edition.Story(a, bad)])])
        errors = edition.check(ed)
        self.assertEqual(len(errors), 1, errors)
        self.assertTrue(errors[0].startswith("travel, story 1 (night-train.md): $.scenes[0]"))

    def test_section_ids_must_be_usable_and_unique(self):
        a, sb = NIGHT_TRAIN
        story = edition.Story(a, sb)
        ed = edition.Edition("T", [edition.Section("World News", "W", [story]),
                                   edition.Section("x", "X", [story]),
                                   edition.Section("x", "X again", [story]),
                                   edition.Section("empty", "E")])
        errors = " | ".join(edition.check(ed))
        self.assertIn("'World News': use lowercase letters", errors)
        self.assertIn("'x': another section has the same id", errors)
        self.assertIn("'empty' has no stories", errors)

    def test_manifest_problems_are_reported_together(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "e.json"
            path.write_text(json.dumps({"title": "T", "sections": [{"id": "a", "title": "A",
                "stories": [{"article": "missing.md", "storyboard": "missing.json"}]}]}))
            with self.assertRaises(edition.EditionError) as caught:
                edition.load(path)
            self.assertIn("a, story 1 (missing.md): can't read", caught.exception.errors[0])

            path.write_text(json.dumps({"title": "T", "sections": [], "colour": "red"}))
            with self.assertRaises(edition.EditionError) as caught:
                edition.load(path)
            errors = " | ".join(caught.exception.errors)
            self.assertIn("needs at least 1", errors)
            self.assertIn("unknown field 'colour'", errors)


class ShowpieceTests(unittest.TestCase):
    """The showpiece: one story per edition opens with a hero, and only it."""

    ARTICLE = Article(
        body="The economy grew 2.2 percent in the third quarter, above the "
             "1.5 percent forecast. September fell 0.3 percent. "
             "The bank decides on December 9.")

    def _storyboard(self, first="hero"):
        hero = {"template": "hero", "question": "How big was the growth?",
                "why": "W", "data": {"value": 2.2, "unit": "%",
                                     "label": "Third-quarter GDP, annualised",
                                     "note": "Market expected 1.5%"}}
        rest = {"template": "list", "question": "What else?",
                "why": "W", "data": {"rows": [{"text": "The market expected 1.5% growth."},
                                              {"text": "September fell 0.3%."}]}}
        scenes = [hero, rest] if first == "hero" else [rest, hero]
        return {"headline": {"title": "Growth beats forecasts",
                             "dek": "The economy grew faster than expected.",
                             "topic": "business"},
                "scenes": scenes,
                "bottom_line": "Will the bank raise rates on December 9?"}

    def _edition(self, **story):
        return edition.Edition(
            "T", [edition.Section("business", "Business",
                                  [edition.Story(self.ARTICLE, self._storyboard(), **story)])])

    def test_a_showpiece_that_opens_with_a_hero_passes(self):
        self.assertEqual(edition.check(self._edition(showpiece=True)), [])

    def test_a_showpiece_without_a_hero_fails(self):
        ed = edition.Edition(
            "T", [edition.Section("business", "Business",
                                  [edition.Story(self.ARTICLE,
                                                 self._storyboard(first="list"),
                                                 showpiece=True)])])
        errors = edition.check(ed)
        self.assertTrue(any("must open with a hero" in e for e in errors), errors)

    def test_a_hero_on_a_plain_story_fails(self):
        errors = edition.check(self._edition())
        self.assertTrue(any("not the showpiece" in e for e in errors), errors)

    def test_a_showpiece_renders_the_cover_treatment(self):
        html = edition.render(self._edition(showpiece=True))
        self.assertIn('class="story-card story-card--showpiece"', html)
        self.assertIn("classList.add('showpiece-js')", html)
        self.assertIn('data-hero', html)
        self.assertIn("requestAnimationFrame", html)

    def test_a_plain_story_renders_without_it(self):
        a, sb = NIGHT_TRAIN
        html = edition.render(edition.Edition(
            "T", [edition.Section("travel", "Travel", [edition.Story(a, sb)])]))
        self.assertNotIn('class="story-card story-card--showpiece"', html)
        self.assertNotIn("classList.add('showpiece-js')", html)


class HostMarkupTests(unittest.TestCase):
    def test_host_markup_goes_in_as_is_and_story_text_is_still_escaped(self):
        a, sb = NIGHT_TRAIN
        sb = {**sb, "headline": {**sb["headline"], "title": "<b>Night</b> train"}}
        ed = edition.Edition("T", [edition.Section("travel", "Travel",
                                                   [edition.Story(a, sb, extra='<form id="fb-1"></form>')])])
        html = edition.render(ed, head="<style>.fb{}</style>", foot="<script>boot()</script>")
        self.assertIn('<form id="fb-1"></form>\n</article>', html)
        self.assertIn("<style>.fb{}</style>\n</head>", html)
        self.assertIn("<script>boot()</script>\n</body>", html)
        self.assertIn("&lt;b&gt;Night&lt;/b&gt; train", html)

    def test_a_fragment_leaves_the_document_to_the_host(self):
        ed = dataclasses.replace(one_story_edition(), layout="scroll")
        html = edition.render(ed, foot="<script>boot()</script>", document=False)
        self.assertIsNone(re.search(r"</?(!doctype|html|head|body)\b", html, re.I))
        self.assertTrue(html.startswith('<meta name="generator" content="it\'s news">\n<title>Today</title>'))
        self.assertIn('<div class="edition-page" lang="en">', html)
        self.assertTrue(html.endswith("</div>\n<script>boot()</script>\n"))


class LabelTests(unittest.TestCase):
    T = Labels({"lang": "fr", "bottom_line": "L'essentiel", "topic.world": "Monde",
                "template.timeline": "Chronologie", "timeline.now": "Aujourd'hui",
                "sources": "Sources", "label_sep": " : "})

    def test_labels_replace_the_page_words(self):
        a, sb = NIGHT_TRAIN
        html = render_page({**sb, "bottom_line": "Will the night train run in winter?"}, a, labels=self.T)
        self.assertIn('<html lang="fr">', html)
        self.assertIn('<p class="kicker">Monde</p>', html)
        self.assertIn("</span> Chronologie</p>", html)
        self.assertIn('<span class="tl-tag">Aujourd&#39;hui</span>', html)
        self.assertIn("<h2>L&#39;essentiel</h2>", html)
        # Keys left out stay English.
        self.assertIn("Map data: Natural Earth", html)

    def test_labels_reach_editions(self):
        html = edition.render(one_story_edition(), labels=self.T)
        self.assertIn('<html lang="fr">', html)
        self.assertIn("<h3>Night train", html)
        self.assertIn('<h4 id="story-1-q1">', html)

    def test_unknown_or_non_text_labels_are_rejected(self):
        with self.assertRaisesRegex(LabelsError, "unknown label 'bottomline'"):
            Labels({"bottomline": "x"})
        with self.assertRaisesRegex(LabelsError, "must be a string"):
            Labels({"lang": 3})

    def test_label_placeholders_escape_their_values(self):
        self.assertEqual(Labels()("read_more_at", source="<A&B>"),
                         "Read the full article at &lt;A&amp;B&gt;")


class SourcesTests(unittest.TestCase):
    def test_sources_credit_every_outlet(self):
        a = article.parse(
            "---\nsources: [Daily Example / Ana Ruiz](https://example.com/a)、"
            "[Wire](javascript:alert(1)), [Radio](https://example.com/b)\n"
            "published: 2026-03-14\n---\nBody\n")
        self.assertEqual(a.sources, [("Daily Example / Ana Ruiz", "https://example.com/a"),
                                     ("Wire", None), ("Radio", "https://example.com/b")])
        _, sb = NIGHT_TRAIN
        html = render_page(sb, a)
        self.assertIn('<p class="byline">Sources: <a href="https://example.com/a" '
                      'rel="noopener noreferrer">Daily Example / Ana Ruiz</a>, Wire, '
                      '<a href="https://example.com/b" rel="noopener noreferrer">Radio</a>'
                      ' · <span>2026-03-14</span></p>', html)
        self.assertNotIn("javascript:", html)


class CliTests(unittest.TestCase):
    def run_cli(self, *args: str) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = cli.main(list(args))
        return code, out.getvalue(), err.getvalue()

    def test_edition_command_writes_the_page(self):
        with tempfile.TemporaryDirectory() as tmp:
            labels = Path(tmp) / "labels.json"
            labels.write_text('{"lang": "fr"}')
            target = Path(tmp) / "edition.html"
            code, out, _ = self.run_cli("edition", str(MANIFEST), "-o", str(target),
                                        "--labels", str(labels))
            self.assertEqual(code, 0, out)
            self.assertIn('<html lang="fr">', target.read_text(encoding="utf-8"))

    def test_a_bad_labels_file_is_a_clear_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            labels = Path(tmp) / "labels.json"
            labels.write_text('{"lang": "fr", "colour": "red"}')
            code, _, err = self.run_cli("edition", str(MANIFEST), "-o", str(Path(tmp) / "e.html"),
                                        "--labels", str(labels))
            self.assertEqual(code, 1)
            self.assertIn("unknown label 'colour'", err)


class HookAndFoldTests(unittest.TestCase):
    """The feed card: a hook under the title, the rest folded behind a button."""

    HOOK = "Board after dinner in Vienna, wake up by the sea in Barcelona."

    def _edition(self, hook=True, fold="phone", **story):
        a, sb = NIGHT_TRAIN
        headline = dict(sb["headline"])
        if hook:
            headline["hook"] = self.HOOK
        else:
            headline.pop("hook", None)
        return edition.Edition("T", [edition.Section(
            "travel", "Travel", [edition.Story(a, {**sb, "headline": headline}, **story)])],
            # The fold belongs to the long page; a book shows every scene open.
            fold=fold, layout="scroll")

    def test_the_hook_sits_under_the_title_and_the_dek_moves_into_the_fold(self):
        html = edition.render(self._edition())
        hook = html.index('<p class="hook">Board after dinner')
        self.assertLess(html.index("<h3>Night train"), hook)
        fold = html.index('<details class="story-fold" data-fold>')
        self.assertLess(hook, fold)
        self.assertLess(fold, html.index('<p class="dek fold-dek">'))
        self.assertLess(fold, html.index('id="story-1-q1"'))
        self.assertEqual(html.count('<p class="dek'), 1)  # the dek shows once, in the fold
        self.assertIn(">Show details<", html)
        self.assertIn(">Hide details<", html)

    def test_without_a_hook_the_dek_leads_and_the_scenes_still_fold(self):
        html = edition.render(self._edition(hook=False))
        self.assertNotIn('<p class="hook">', html)
        self.assertIn('<p class="dek dek--lead">From April 9', html)
        self.assertLess(html.index('dek--lead'), html.index('<details class="story-fold"'))
        self.assertNotIn("fold-dek\">", html)

    def test_fold_phone_opens_on_wide_screens_only(self):
        html = edition.render(self._edition())
        self.assertIn("matchMedia('(min-width: 761px)')", html)
        self.assertEqual(external_loads(html), [])
        ids = re.findall(r'\bid="([^"]+)"', html)
        self.assertEqual(len(ids), len(set(ids)), ids)

    def test_fold_always_folds_everywhere(self):
        html = edition.render(self._edition(fold="always"))
        self.assertIn('<details class="story-fold" data-fold>', html)
        self.assertNotIn("min-width: 761px", html)

    def test_fold_never_shows_every_scene(self):
        html = edition.render(self._edition(fold="never"))
        self.assertNotIn("<details", html)
        self.assertNotIn("data-fold", html.split("</style>", 1)[1])
        self.assertIn('<p class="hook">', html)
        self.assertIn('<p class="dek">From April 9', html)

    def test_the_manifest_sets_the_fold_and_rejects_unknown_values(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name in ("night-train.md", "night-train.storyboard.json"):
                (Path(tmp) / name).write_text((EXAMPLES / name).read_text(encoding="utf-8"),
                                              encoding="utf-8")
            manifest = {"title": "T", "sections": [{"id": "travel", "title": "Travel",
                        "stories": [{"article": "night-train.md",
                                     "storyboard": "night-train.storyboard.json"}]}]}
            path = Path(tmp) / "e.json"
            path.write_text(json.dumps(manifest), encoding="utf-8")
            self.assertEqual(edition.load(path).fold, "phone")
            path.write_text(json.dumps({**manifest, "fold": "never"}), encoding="utf-8")
            self.assertEqual(edition.load(path).fold, "never")
            path.write_text(json.dumps({**manifest, "fold": "sometimes"}), encoding="utf-8")
            with self.assertRaises(edition.EditionError):
                edition.load(path)

    def test_the_showpiece_keeps_its_cover_number_above_the_fold(self):
        sp = ShowpieceTests()
        html = edition.render(sp._edition(showpiece=True))
        fold = html.index('<details class="story-fold" data-fold>')
        self.assertLess(html.index('id="story-1-q1"'), fold)
        self.assertLess(fold, html.index('id="story-1-q2"'))
        self.assertLess(fold, html.index('class="bottom-line"'))
        self.assertEqual(html.count('class="bottom-line"'), 1)

    def test_a_single_story_page_shows_the_hook_and_folds_nothing(self):
        a, sb = NIGHT_TRAIN
        html = render_page(sb, a)
        self.assertIn('<p class="hook">Board after dinner', html)
        self.assertIn('<p class="dek">From April 9', html)
        self.assertNotIn("<details", html)

    def test_the_hook_is_grounded_like_the_dek(self):
        a, sb = NIGHT_TRAIN
        bad = {**sb, "headline": {**sb["headline"], "hook": "Tickets from 39 euros."}}
        errors = KIT.check(bad, a)
        self.assertTrue(any("$.headline.hook" in e and "39" in e for e in errors), errors)

    def test_a_hook_that_states_a_game_answer_fails(self):
        a = article.load(EXAMPLES / "fallowfield-snow.md")
        sb = storyboard.load(EXAMPLES / "fallowfield-snow.storyboard.json")
        bad = {**sb, "headline": {**sb["headline"], "hook": "42 cm of snow in one day."}}
        errors = KIT.check(bad, a)
        self.assertTrue(any("$.headline.hook" in e and "game's answer" in e for e in errors),
                        errors)

    def test_a_hook_over_the_limit_fails_the_schema(self):
        a, sb = NIGHT_TRAIN
        bad = {**sb, "headline": {**sb["headline"], "hook": "x" * 81}}
        errors = KIT.check(bad, a)
        self.assertTrue(any("hook" in e for e in errors), errors)


class ForYouTests(unittest.TestCase):
    """What it means for you: its own section under the headline, kept in view."""

    FOR_YOU = ("If you travel between Vienna and Barcelona, you can sleep the trip "
               "instead of flying. Tickets go on sale on March 20.")

    def test_the_examples_say_what_each_story_means_for_you(self):
        # Every story should carry both closing parts; the examples set the pattern.
        for path in sorted(EXAMPLES.glob("*.storyboard.json")):
            sb = storyboard.load(path)
            self.assertTrue(sb.get("for_you"), f"{path.name} has no for_you")
            self.assertTrue(sb.get("bottom_line"), f"{path.name} has no bottom_line")

    def test_a_single_story_page_shows_it_between_the_headline_and_the_scenes(self):
        a, sb = NIGHT_TRAIN
        html = render_page(sb, a)
        section = html.index('<section class="for-you">')
        self.assertLess(html.index('<p class="dek">From April 9'), section)
        self.assertLess(section, html.index('id="q1"'))
        self.assertIn("<h2>What it means for you</h2>", html)
        self.assertIn(f"<p>{self.FOR_YOU}</p>", html)

    def test_an_edition_keeps_it_above_the_fold(self):
        html = edition.render(one_story_edition())
        section = html.index('<section class="for-you">')
        self.assertLess(html.index('<p class="hook">'), section)
        self.assertLess(section, html.index('<details class="story-fold" data-fold>'))
        self.assertIn("<h4>What it means for you</h4>", html)

    def test_the_showpiece_shows_it_after_its_cover_number(self):
        sp = ShowpieceTests()
        a = Article(body=sp.ARTICLE.body + " Mortgage rates follow the bank's decision.")
        sb = {**sp._storyboard(), "for_you": "If you have a mortgage, watch the bank's decision on December 9."}
        html = edition.render(edition.Edition("T", [edition.Section(
            "business", "Business", [edition.Story(a, sb, showpiece=True)])]))
        section = html.index('<section class="for-you">')
        self.assertLess(html.index('id="story-1-q1"'), section)
        self.assertLess(section, html.index('<details class="story-fold" data-fold>'))

    def test_a_story_without_it_has_no_empty_section(self):
        a, sb = NIGHT_TRAIN
        sb = {k: v for k, v in sb.items() if k != "for_you"}
        self.assertNotIn('class="for-you"', render_page(sb, a))
        self.assertNotIn('class="for-you"', edition.render(edition.Edition(
            "T", [edition.Section("travel", "Travel", [edition.Story(a, sb)])])))

    def test_the_book_sets_it_in_the_columns_after_the_dek(self):
        js = (PACKAGE_DIR / "templates" / "book.js").read_text(encoding="utf-8")
        self.assertIn(":scope > .for-you", js)
        self.assertIn("cols.insertBefore(forYou, dek.nextSibling)", js)

    def test_labels_rename_it(self):
        html = render_page(NIGHT_TRAIN[1], NIGHT_TRAIN[0],
                           labels=Labels({"for_you": "Ce que ça change pour vous"}))
        self.assertIn("<h2>Ce que ça change pour vous</h2>", html)

    def test_it_is_grounded_like_the_rest(self):
        a, sb = NIGHT_TRAIN
        bad = {**sb, "for_you": "If you go, tickets cost 39 euros."}
        errors = KIT.check(bad, a)
        self.assertTrue(any(e.startswith("$.for_you") and "39" in e for e in errors), errors)

    def test_it_must_not_state_a_game_answer(self):
        a = article.load(EXAMPLES / "fallowfield-snow.md")
        sb = storyboard.load(EXAMPLES / "fallowfield-snow.storyboard.json")
        bad = {**sb, "for_you": "If you walk the path, expect 42 cm of snow."}
        errors = KIT.check(bad, a)
        self.assertTrue(any(e.startswith("$.for_you") and "game's answer" in e for e in errors),
                        errors)

    def test_it_has_a_limit_and_cannot_be_empty(self):
        a, sb = NIGHT_TRAIN
        for value in ("x" * 201, ""):
            errors = KIT.check({**sb, "for_you": value}, a)
            self.assertTrue(any("for_you" in e for e in errors), (value[:5], errors))


class TraditionalChineseLabelsTests(unittest.TestCase):
    PATH = PACKAGE_DIR.parent / "labels" / "zh-Hant.json"

    def test_it_loads_and_covers_every_label_and_template(self):
        from template_rendering.labels import DEFAULTS, load_labels
        load_labels(self.PATH)
        data = json.loads(self.PATH.read_text(encoding="utf-8"))
        self.assertEqual(set(DEFAULTS) - set(data), set())
        for template_id in KIT.load_templates():
            self.assertIn(f"template.{template_id}", data)

    def test_an_edition_renders_with_it(self):
        from template_rendering.labels import load_labels
        a, sb = NIGHT_TRAIN
        ed = edition.Edition("T", [edition.Section("travel", "Travel", [edition.Story(a, sb)])])
        html = edition.render(ed, labels=load_labels(self.PATH))
        self.assertIn('lang="zh-Hant"', html)
        self.assertIn(">看詳情<", html)


class BookLayoutTests(unittest.TestCase):
    """"layout": "book": the same edition, bound as a book to flip through."""

    BOOK = EXAMPLES / "book-edition.json"
    TEMPLATES = PACKAGE_DIR / "templates"

    def _edition(self, layout="book"):
        a, sb = NIGHT_TRAIN
        return edition.Edition("T", [edition.Section("travel", "Travel", [edition.Story(a, sb)])],
                               layout=layout)

    def test_a_book_carries_its_script_style_and_words(self):
        html = edition.render(self._edition())
        self.assertIn('<div class="edition-page edition-page--book" lang="en" data-book', html)
        self.assertIn('data-label-page="Page {n} of {total}"', html)
        self.assertIn(".book-js .leaf", html)
        self.assertIn("page.classList.add('book-js')", html)

    def test_a_scrolling_edition_carries_none_of_it(self):
        html = edition.render(self._edition("scroll"))
        self.assertIn('<div class="edition-page" lang="en">', html)
        self.assertNotIn("data-book", html)
        self.assertNotIn("book-js", html)

    def test_without_javascript_the_book_still_holds_every_story(self):
        # The book is built in the browser from the usual edition markup,
        # so a reader without JavaScript gets the long page.
        ed = edition.load(self.BOOK)
        html = edition.render(ed)
        for n in range(1, len(ed.stories) + 1):
            self.assertIn(f'id="story-{n}"', html)
        for section in ed.sections:
            self.assertIn(f'<a href="#{section.id}">', html)

    def test_the_book_loads_nothing_from_elsewhere(self):
        self.assertEqual(external_loads(edition.render(edition.load(self.BOOK))), [])

    def test_the_book_files_hold_no_template_syntax(self):
        # They are inlined with {% include %}; Jinja syntax in them would be run.
        for name in ("book.css", "book.js"):
            text = (self.TEMPLATES / name).read_text(encoding="utf-8")
            for mark in ("{{", "{%", "{#"):
                self.assertNotIn(mark, text, name)

    def test_book_colours_are_tokens(self):
        # The book has a palette of its own, set as custom properties for
        # light and dark mode; rules use the tokens, never raw colours.
        css = (self.TEMPLATES / "book.css").read_text(encoding="utf-8")
        for line in css.splitlines():
            if re.search(r"#[0-9a-fA-F]{3,8}\b", line):
                self.assertRegex(line.strip(), r"^--[\w-]+:", line)

    def test_the_book_script_turns_no_page_into_a_network_call(self):
        js = (self.TEMPLATES / "book.js").read_text(encoding="utf-8")
        for call in ("fetch(", "XMLHttpRequest", "WebSocket", "sendBeacon", "Math.random"):
            self.assertNotIn(call, js)

    def test_the_manifest_sets_the_layout_and_rejects_unknown_values(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name in ("night-train.md", "night-train.storyboard.json"):
                (Path(tmp) / name).write_text((EXAMPLES / name).read_text(encoding="utf-8"),
                                              encoding="utf-8")
            manifest = {"title": "T", "sections": [{"id": "travel", "title": "Travel",
                        "stories": [{"article": "night-train.md",
                                     "storyboard": "night-train.storyboard.json"}]}]}
            path = Path(tmp) / "e.json"
            path.write_text(json.dumps(manifest), encoding="utf-8")
            # A manifest that says nothing gets the book.
            self.assertEqual(edition.load(path).layout, "book")
            path.write_text(json.dumps({**manifest, "layout": "scroll"}), encoding="utf-8")
            self.assertEqual(edition.load(path).layout, "scroll")
            path.write_text(json.dumps({**manifest, "layout": "book"}), encoding="utf-8")
            self.assertEqual(edition.load(path).layout, "book")
            path.write_text(json.dumps({**manifest, "layout": "scroll-book"}), encoding="utf-8")
            with self.assertRaises(edition.EditionError):
                edition.load(path)

    def test_the_command_line_can_bind_any_edition_as_a_book(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "book.html"
            out, err = io.StringIO(), io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                code = cli.main(["edition", str(MANIFEST), "-o", str(target), "--layout", "book"])
            self.assertEqual(code, 0, err.getvalue())
            self.assertIn("data-book", target.read_text(encoding="utf-8"))

    def test_an_edition_is_a_book_unless_it_asks_to_scroll(self):
        a, sb = NIGHT_TRAIN
        ed = edition.Edition("T", [edition.Section("travel", "Travel", [edition.Story(a, sb)])])
        self.assertEqual(ed.layout, "book")
        self.assertIn("data-book", edition.render(ed))

    def test_the_command_line_can_write_any_edition_as_one_long_page(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "scroll.html"
            out, err = io.StringIO(), io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                code = cli.main(["edition", str(self.BOOK), "-o", str(target),
                                 "--layout", "scroll"])
            self.assertEqual(code, 0, err.getvalue())
            self.assertNotIn("data-book", target.read_text(encoding="utf-8"))

    def test_the_committed_example_book_matches_a_fresh_render(self):
        committed = (EXAMPLES / "book-edition.html").read_text(encoding="utf-8")
        self.assertEqual(committed, edition.render(edition.load(self.BOOK)),
                         "examples/book-edition.html is stale: render it again with "
                         "python -m template_rendering edition examples/book-edition.json "
                         "-o examples/book-edition.html")

    def test_a_reel_photo_rides_along_unseen_with_its_credit(self):
        # A <template> holds it: the long page never shows it; book.js
        # films it under the headline and prints the credit.
        a, sb = NIGHT_TRAIN
        story = edition.Story(a, sb, photo="data:image/jpeg;base64,/9j/AAAA",
                              photo_credit="AP Photo/Jane Doe")
        html = edition.render(edition.Edition("T", [edition.Section("travel", "Travel", [story])],
                                              layout="book"))
        self.assertIn('<template class="story-reel" data-credit="Photo: AP Photo/Jane Doe">'
                      '<img src="data:image/jpeg;base64,/9j/AAAA" alt=""></template>', html)
        self.assertEqual(external_loads(html), [])
        self.assertNotIn('<template class="story-reel"', edition.render(self._edition()))

    def test_the_reel_never_draws_a_stand_in_picture(self):
        # With no photo, thumbnail or map, a story gets no reel at all.
        js = (self.TEMPLATES / "book.js").read_text(encoding="utf-8")
        self.assertIn("if (!src && !land) return;", js)
        self.assertNotIn("SCENES", js)

    def test_the_book_opens_on_the_lead_story(self):
        # No index page: the front page is the nameplate over the first story.
        js = (self.TEMPLATES / "book.js").read_text(encoding="utf-8")
        self.assertIn("addLeaf(n === 0 ? 'front' : 'story')", js)
        self.assertNotIn("addLeaf('cover')", js)
        self.assertNotIn("book-contents", js)
        self.assertNotIn("book-verso", js)

    def test_the_book_words_settle_without_bouncing(self):
        # The book reads at a calm pace: its own word animations ease to
        # rest, with no easing curve that overshoots (a y value above 1).
        css = (self.TEMPLATES / "book.css").read_text(encoding="utf-8")
        self.assertIn("--book-calm:", css)
        for sel in (".lst-w", ".lst-row", ".qt-text .book-char", ".qt-by", ".tl-dot",
                    ".hook .book-char"):
            self.assertIn(f".book-js .leaf {sel}", css, sel)
        # Once a word has landed nothing stays applied to it, or Safari can
        # keep it softly blurred: the words' animations fill backwards.
        for name in ("book-ink", "book-char", "book-drift", "book-float", "book-surface",
                     "book-rise"):
            self.assertRegex(css, rf"animation: {name} [^;]*backwards;", name)
        # A quote's words float up one by one, so book.js sets them apart.
        js = (self.TEMPLATES / "book.js").read_text(encoding="utf-8")
        self.assertIn("querySelectorAll('.qt-text'), writeOut", js)
        for curve in re.findall(r"cubic-bezier\(([^)]*)\)", css):
            y1, y2 = (float(v) for v in curve.split(",")[1::2])
            self.assertLessEqual(max(y1, y2), 1, curve)

    def test_the_film_over_figures_holds_still(self):
        # A moving film over timelines and charts flashed; it must not move.
        css = (self.TEMPLATES / "book.css").read_text(encoding="utf-8")
        self.assertNotIn("book-grain", css)
        self.assertNotIn("book-verso", css)

    def test_traditional_chinese_words_reach_the_book(self):
        from template_rendering.labels import load_labels
        html = edition.render(self._edition(),
                              labels=load_labels(PACKAGE_DIR.parent / "labels" / "zh-Hant.json"))
        self.assertIn('data-label-name=', html)
        self.assertNotIn('data-label-contents', html)
        self.assertIn('data-label-page="第 {n} 頁，共 {total} 頁"', html)


if __name__ == "__main__":
    unittest.main()
