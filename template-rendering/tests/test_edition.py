"""Editions, labels in other languages, and multi-outlet credits."""
from __future__ import annotations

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
                                 "data": {"rows": [{"label": "Price", "value": "€49"},
                                                  {"label": "x", "value": "999"}]}}]}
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
                "why": "W", "data": {"rows": [{"label": "Forecast", "value": "1.5%"},
                                              {"label": "September", "value": "-0.3%"}]}}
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


class RewardTests(unittest.TestCase):
    """The reading reward: hidden until the script runs, no network."""

    def test_pages_and_editions_carry_it_hidden(self):
        a, sb = NIGHT_TRAIN
        for html in (render_page(sb, a),
                     edition.render(edition.Edition(
                         "T", [edition.Section("travel", "Travel", [edition.Story(a, sb)])]))):
            self.assertIn('data-finish hidden', html)
            self.assertIn('data-meter hidden', html)
            self.assertIn("itsnews.streak", html)
            self.assertNotIn("fetch(", html)

    def test_an_edition_has_no_up_next_teaser(self):
        a, sb = NIGHT_TRAIN
        html = edition.render(edition.Edition("T", [edition.Section("travel", "Travel", [
            edition.Story(a, sb), edition.Story(a, sb)])]))
        self.assertNotIn("up-next", html)

    def test_its_words_come_from_labels(self):
        a, sb = NIGHT_TRAIN
        html = render_page(sb, a, labels=Labels({"reward.caught_up": "Tout est lu"}))
        self.assertIn("Tout est lu", html)
        self.assertNotIn("all caught up", html)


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
        html = edition.render(one_story_edition(), foot="<script>boot()</script>", document=False)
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


if __name__ == "__main__":
    unittest.main()
