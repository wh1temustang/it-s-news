"""The template kit: catalog, schemas, examples and markup must agree.

The checks every kit shares are in itsnews_common.testing; the ones below
are this approach's own.
"""
from __future__ import annotations

import re
import unittest
from pathlib import Path

from itsnews_common import testing
from itsnews_common.article import Article
from itsnews_common.article import load as load_article
from itsnews_common.schema import validate
from itsnews_common.storyboard import load as load_storyboard
from template_rendering import rules
from template_rendering.kit import KIT, PACKAGE_DIR

TEMPLATES = KIT.load_templates()


class KitTests(testing.KitTests, unittest.TestCase):
    kit = KIT

    def test_the_templates_the_user_asked_for_exist(self):
        for name in ("timeline", "list", "map"):
            self.assertIn(name, TEMPLATES)

    def test_map_coordinates_are_general_knowledge_and_quotes_are_verbatim(self):
        place = TEMPLATES["map"].schema["properties"]["places"]["items"]["properties"]
        self.assertTrue(place["lat"].get("x-ungrounded"))
        self.assertTrue(place["lng"].get("x-ungrounded"))
        self.assertTrue(TEMPLATES["quote"].schema["properties"]["text"].get("x-verbatim"))

    def test_every_game_class_the_template_emits_has_a_css_rule(self):
        # The game template emits gm-* classes in its markup and adds
        # a few more from its scripts (gm-right, gm-wrong, gm-good).
        # A class with no CSS rule silently does nothing: the scene
        # template did exactly this once — it emitted sc-fall while the
        # sheet only defined .sc-drop, so the rain never fell.
        game = TEMPLATES["game"]
        template_text = (game.dir / "template.html.j2").read_text(encoding="utf-8")
        css = (game.dir / "style.css").read_text(encoding="utf-8")
        emitted = set(re.findall(r"gm-[a-z-]+", template_text))
        self.assertTrue(emitted)
        for name in sorted(emitted):
            self.assertIn(f".{name}", css, name)


class ScaleAndBreakdownRules(unittest.TestCase):
    """rules.py: explicit scale bounds must bracket, breakdown totals
    must be positive. The shared checker grounds the numbers; these
    rules are the cross-field checks it cannot see."""

    def _storyboard(self, template, data):
        return {"headline": {"title": "T", "dek": "D", "topic": "world"},
                "scenes": [{"template": template, "question": "Q?",
                            "why": "W", "data": data}]}

    def test_scale_min_must_not_exclude_the_value(self):
        article = Article(body="The gauge read 4.2 m, above the 4.0 m "
                               "threshold and below the 4.6 m record.")
        sb = self._storyboard("scale", {
            "value": 4.2,
            "marks": [{"value": 4.0, "label": "Threshold"},
                      {"value": 4.6, "label": "Record"}],
            "min": 4.3, "max": 5.0})
        errors = rules.check(sb, article, TEMPLATES)
        self.assertTrue(any("axis floor" in e for e in errors), errors)

    def test_scale_max_must_be_above_min(self):
        sb = self._storyboard("scale", {
            "value": 4.2,
            "marks": [{"value": 4.0, "label": "Threshold"}],
            "min": 5.0, "max": 4.0})
        errors = rules.check(sb, Article(body=""), TEMPLATES)
        self.assertTrue(any("not above the axis floor" in e
                            for e in errors), errors)

    def test_scale_with_bracketing_bounds_passes(self):
        sb = self._storyboard("scale", {
            "value": 4.2,
            "marks": [{"value": 4.0, "label": "Threshold"},
                      {"value": 4.6, "label": "Record"}],
            "min": 3.5, "max": 5.0})
        self.assertEqual(rules.check(sb, Article(body=""), TEMPLATES), [])

    def test_breakdown_total_must_be_above_zero(self):
        sb = self._storyboard("breakdown", {
            "total": {"value": 0, "label": "Budget"},
            "parts": [{"name": "Grant", "value": 60000}]})
        errors = rules.check(sb, Article(body=""), TEMPLATES)
        self.assertTrue(any("not above 0" in e for e in errors), errors)

    def test_breakdown_part_must_not_be_negative(self):
        sb = self._storyboard("breakdown", {
            "total": {"value": 120000, "label": "Budget"},
            "parts": [{"name": "Grant", "value": -1}]})
        errors = rules.check(sb, Article(body=""), TEMPLATES)
        self.assertTrue(any("below 0" in e for e in errors), errors)

    def test_breakdown_with_positive_total_passes(self):
        sb = self._storyboard("breakdown", {
            "total": {"value": 120000, "label": "Budget"},
            "parts": [{"name": "Grant", "value": 60000}]})
        self.assertEqual(rules.check(sb, Article(body=""), TEMPLATES), [])


class ListRules(unittest.TestCase):
    """The list template: every row is one plain sentence. The schema
    requires `text` and rejects anything else; the shared checker
    grounds the numbers in it."""

    def _storyboard(self, rows):
        return {"headline": {"title": "T", "dek": "D", "topic": "local"},
                "scenes": [{"template": "list", "question": "What else?",
                            "why": "W", "data": {"rows": rows}}]}

    def test_text_row_with_grounded_number_passes(self):
        article = Article(body="The province froze private-college "
                               "student loans on 30 November. The freeze "
                               "has lasted 2 weeks. The audit is still "
                               "under way.")
        sb = self._storyboard([{"text": "Frozen for 2 weeks."},
                               {"text": "The audit is still under way."}])
        self.assertEqual(KIT.check(sb, article, TEMPLATES), [])

    def test_text_row_with_ungrounded_number_fails(self):
        article = Article(body="The province froze private-college "
                               "student loans on 30 November. The freeze "
                               "has lasted 2 weeks.")
        sb = self._storyboard([{"text": "Frozen for 3 weeks."},
                               {"text": "The audit is still under way."}])
        self.assertTrue(KIT.check(sb, article, TEMPLATES))

    def test_label_and_value_row_is_rejected(self):
        sb = self._storyboard([{"label": "Freeze", "value": "Two weeks"},
                               {"text": "The audit is still under way."}])
        errors = KIT.check(sb, Article(body=""), TEMPLATES)
        self.assertTrue(any("unknown field 'label'" in e for e in errors), errors)

    def test_row_without_text_is_rejected(self):
        sb = self._storyboard([{"note": "Still under way"},
                               {"text": "The audit is still under way."}])
        errors = KIT.check(sb, Article(body=""), TEMPLATES)
        self.assertTrue(any("missing required field 'text'" in e
                            for e in errors), errors)

    def test_text_row_renders_as_one_plain_bullet(self):
        sb = self._storyboard([{"text": "Frozen for 2 weeks."},
                               {"text": "The audit is still under way."}])
        env = KIT.environment()
        view = KIT.story_view(env, TEMPLATES, sb, Article(body=""),
                              KIT.labels())
        html = view["scenes"][0]["html"]
        self.assertIn("lst-text", html)
        self.assertEqual(html.count("Frozen for 2 weeks."), 1)
        self.assertNotIn("lst-label", html)
        self.assertNotIn("{{", html)

    def test_key_point_words_fly_in_but_read_once(self):
        # Each word is its own span so it can fly in; the whole sentence is
        # still there once, for screen readers and search.
        sb = self._storyboard([{"text": "Frozen for 2 weeks."},
                               {"text": "雪下咗兩星期"}])
        env = KIT.environment()
        html = KIT.story_view(env, TEMPLATES, sb, Article(body=""),
                              KIT.labels())["scenes"][0]["html"]
        self.assertIn('<span class="lst-w" style="--w: 3">weeks.</span>', html)
        self.assertIn('<span class="lst-w" style="--w: 0">雪</span>', html)
        self.assertIn('<span class="lst-sr">Frozen for 2 weeks.</span>', html)
        self.assertIn('class="lst-words" aria-hidden="true"', html)
        css = (TEMPLATES["list"].dir / "style.css").read_text(encoding="utf-8")
        self.assertIn("@keyframes lst-fly", css)

    def test_every_list_class_the_template_emits_has_a_css_rule(self):
        # A class with no CSS rule silently does nothing: the scene
        # template did exactly this once — it emitted sc-fall while the
        # sheet only defined .sc-drop, so the rain never fell.
        lst = TEMPLATES["list"]
        template_text = (lst.dir / "template.html.j2").read_text(encoding="utf-8")
        css = (lst.dir / "style.css").read_text(encoding="utf-8")
        emitted = set(re.findall(r"lst-[a-z-]+", template_text))
        self.assertTrue(emitted)
        for name in sorted(emitted):
            self.assertIn(f".{name}", css, name)


class VoicesRules(unittest.TestCase):
    """rules.py: each voice says exactly one thing — a verbatim quote or
    one grounded line. The shared checker grounds both; these rules are
    the either/or the generic walk cannot see."""

    BUS = (Path(__file__).resolve().parent.parent
           / "examples" / "fallowfield-bus")

    def _storyboard(self, voices):
        return {"headline": {"title": "T", "dek": "D", "topic": "local"},
                "scenes": [{"template": "voices",
                            "question": "Who is saying what?",
                            "why": "W", "data": {"voices": voices}}]}

    def _bus(self):
        return (load_article(self.BUS.with_suffix(".md")),
                load_storyboard(self.BUS.with_suffix(".storyboard.json")))

    def test_voices_needs_exactly_one_of_quote_and_stance(self):
        both = self._storyboard([
            {"name": "A", "character": "worker",
             "quote": "Q.", "stance": "S."},
            {"name": "B", "character": "official", "quote": "R."}])
        errors = rules.check(both, Article(body=""), TEMPLATES)
        self.assertTrue(any("both a quote and a stance" in e
                            for e in errors), errors)
        neither = self._storyboard([
            {"name": "A", "character": "worker"},
            {"name": "B", "character": "official", "quote": "R."}])
        errors = rules.check(neither, Article(body=""), TEMPLATES)
        self.assertTrue(any("neither a quote nor a stance" in e
                            for e in errors), errors)

    def test_voices_quote_must_be_verbatim(self):
        article, _ = self._bus()
        sb = self._storyboard([
            {"name": "Councillor Priya Nair", "character": "official",
             "quote": "We have heard the night shift for years, and "
                      "this trial is our reply."},
            {"name": "Tom Okafor", "character": "worker",
             "quote": "The last run ends at 3 am, and I am the one "
                      "driving it home."}])
        errors = KIT.check(sb, article, TEMPLATES)
        self.assertTrue(errors, errors)
        self.assertTrue(any("quote" in e for e in errors), errors)

    def test_voices_stance_numbers_must_be_grounded(self):
        article, _ = self._bus()
        sb = self._storyboard([
            {"name": "June Park", "character": "resident",
             "stance": "Would take the bus 12 nights a week."},
            {"name": "Tom Okafor", "character": "worker",
             "quote": "The last run ends at 3 am, and I am the one "
                      "driving it home."}])
        errors = KIT.check(sb, article, TEMPLATES)
        self.assertTrue(errors, errors)

    def test_voices_with_quote_and_stance_passes(self):
        article, sb = self._bus()
        self.assertEqual(KIT.check(sb, article, TEMPLATES), [])

    def test_voices_schema_rejects_unknown_character(self):
        data = {"voices": [
            {"name": "A", "character": "wizard", "quote": "Q."},
            {"name": "B", "character": "worker", "quote": "R."}]}
        self.assertTrue(validate(data, TEMPLATES["voices"].schema))

    def test_voices_schema_requires_two_to_four(self):
        one = {"voices": [{"name": "A", "character": "worker",
                           "quote": "Q."}]}
        self.assertTrue(validate(one, TEMPLATES["voices"].schema))
        five = {"voices": [{"name": f"V{i}", "character": "worker",
                            "quote": "Q."} for i in range(5)]}
        self.assertTrue(validate(five, TEMPLATES["voices"].schema))

    def test_every_voices_character_renders(self):
        characters = ["worker", "executive", "official", "judge",
                      "scientist", "resident", "activist", "farmer"]
        scenes = []
        for i in range(0, len(characters), 4):
            voices = [{"name": f"Voice {c}", "character": c,
                       "stance": "Standing by."}
                      for c in characters[i:i + 4]]
            scenes.append({"template": "voices",
                           "question": "Who is saying what?",
                           "why": "W", "data": {"voices": voices}})
        sb = {"headline": {"title": "T", "dek": "D", "topic": "local"},
              "scenes": scenes}
        env = KIT.environment()
        view = KIT.story_view(env, TEMPLATES, sb, Article(body=""),
                              KIT.labels())
        html = "".join(scene["html"] for scene in view["scenes"])
        for character in characters:
            self.assertIn(f"vc-{character}", html, character)
        self.assertNotIn("{{", html)

    def test_every_voices_class_the_template_emits_has_a_css_rule(self):
        # A class with no CSS rule silently does nothing: the scene
        # template did exactly this once — it emitted sc-fall while the
        # sheet only defined .sc-drop, so the rain never fell.
        voices = TEMPLATES["voices"]
        template_text = (voices.dir / "template.html.j2").read_text(encoding="utf-8")
        css = (voices.dir / "style.css").read_text(encoding="utf-8")
        emitted = set(re.findall(r"vc-[a-z-]+", template_text))
        self.assertTrue(emitted)
        for name in sorted(emitted):
            self.assertIn(f".{name}", css, name)

    # A stethoscope for the night-shift nurse in the bus example: the
    # tube hangs down the chest, the round chest piece sits at its foot.
    NURSE_DRAWING = ('<path class="vc-tube" d="M41 57 Q37 75 46 80 '
                     'Q50 83 54 80 Q63 75 59 57" />'
                     '<circle class="vc-prop" cx="50" cy="82" r="4.5" />')

    def _custom_voice(self, **overrides):
        voice = {"name": "Mara Chen", "character": "custom",
                 "role": "Night-shift nurse",
                 "drawing": self.NURSE_DRAWING,
                 "quote": "The taxi home after a night shift costs $18, "
                          "and the bus costs $2."}
        voice.update(overrides)
        return voice

    def test_custom_voice_renders(self):
        sb = self._storyboard([
            self._custom_voice(),
            {"name": "Tom Okafor", "character": "worker",
             "stance": "Worried about the 3 am finish."}])
        env = KIT.environment()
        view = KIT.story_view(env, TEMPLATES, sb, Article(body=""),
                              KIT.labels())
        html = "".join(scene["html"] for scene in view["scenes"])
        self.assertIn("vc-custom", html)
        self.assertIn("vc-tube", html)
        self.assertIn("M41 57", html)
        self.assertNotIn("{{", html)

    def test_custom_without_drawing_is_rejected(self):
        voice = self._custom_voice()
        del voice["drawing"]
        errors = rules.check(self._storyboard([voice]), Article(body=""),
                             TEMPLATES)
        self.assertTrue(any("needs a drawing" in e for e in errors), errors)

    def test_drawing_on_a_fixed_archetype_is_rejected(self):
        voice = {"name": "A", "character": "worker",
                 "quote": "Q.", "drawing": self.NURSE_DRAWING}
        errors = rules.check(self._storyboard([voice]), Article(body=""),
                             TEMPLATES)
        self.assertTrue(any("Only a custom figure" in e for e in errors),
                        errors)

    def test_drawing_with_text_is_rejected(self):
        voice = self._custom_voice(
            drawing='<text x="10" y="10">Nurse</text>')
        errors = rules.check(self._storyboard([voice]), Article(body=""),
                             TEMPLATES)
        self.assertTrue(any("<text> is not allowed" in e for e in errors),
                        errors)

    def test_drawing_with_script_or_event_is_rejected(self):
        script = self._custom_voice(drawing="<script>alert(1)</script>")
        errors = rules.check(self._storyboard([script]), Article(body=""),
                             TEMPLATES)
        self.assertTrue(any("<script> is not allowed" in e for e in errors),
                        errors)
        handler = self._custom_voice(
            drawing='<circle class="vc-prop" cx="50" cy="50" r="5" '
                    'onclick="steal()" />')
        errors = rules.check(self._storyboard([handler]), Article(body=""),
                             TEMPLATES)
        self.assertTrue(any("attribute onclick is not allowed" in e
                            for e in errors), errors)

    def test_drawing_with_external_ref_is_rejected(self):
        image = self._custom_voice(
            drawing='<image href="https://example.com/x.png" x="0" y="0" '
                    'width="10" height="10" />')
        errors = rules.check(self._storyboard([image]), Article(body=""),
                             TEMPLATES)
        self.assertTrue(any("<image> is not allowed" in e for e in errors),
                        errors)
        link = self._custom_voice(
            drawing='<circle class="vc-prop" cx="50" cy="50" r="5" '
                    'fill="url(#g)" />')
        errors = rules.check(self._storyboard([link]), Article(body=""),
                             TEMPLATES)
        self.assertTrue(any("attribute fill is not allowed" in e
                            for e in errors), errors)

    def test_drawing_coordinates_are_not_grounded(self):
        # The drawing's coordinates (41, 57, 82, ...) are not in the
        # article — they are geometry, not facts. The schema marks the
        # field x-ungrounded, so the shared walker skips it; a stance
        # with an ungrounded number still fails (see
        # test_voices_stance_numbers_must_be_grounded), so the
        # exemption is exactly for the drawing field.
        article, _ = self._bus()
        sb = self._storyboard([
            self._custom_voice(),
            {"name": "Tom Okafor", "character": "worker",
             "quote": "The last run ends at 3 am, and I am the one "
                      "driving it home."}])
        self.assertEqual(KIT.check(sb, article, TEMPLATES), [])

    def test_custom_classes_have_css_rules(self):
        css = (TEMPLATES["voices"].dir / "style.css").read_text(
            encoding="utf-8")
        self.assertIn(".vc-custom", css)
        self.assertIn(".vc-tube", css)


class HeroRules(unittest.TestCase):
    """rules.py: the cover number opens the page — one hero, first, and
    never the game's answer."""

    def _storyboard(self, scenes):
        return {"headline": {"title": "T", "dek": "D", "topic": "world"},
                "scenes": scenes}

    def _hero(self, value=2.2):
        return {"template": "hero", "question": "How big was it?",
                "why": "W", "data": {"value": value, "unit": "%",
                                     "label": "Growth, annualised"}}

    def _list(self):
        return {"template": "list", "question": "What else?",
                "why": "W", "data": {"rows": [{"text": "The market expected 1.5% growth."},
                                              {"text": "September fell 0.3%."}]}}

    def test_hero_must_be_the_first_scene(self):
        sb = self._storyboard([self._list(), self._hero()])
        errors = rules.check(sb, Article(body=""), TEMPLATES)
        self.assertTrue(any("not the first scene" in e for e in errors), errors)

    def test_a_second_hero_is_rejected(self):
        sb = self._storyboard([self._hero(), self._hero()])
        errors = rules.check(sb, Article(body=""), TEMPLATES)
        self.assertTrue(any("second hero" in e for e in errors), errors)

    def test_hero_value_must_not_be_a_game_answer(self):
        game = {"template": "game", "question": "Guess the price?",
                "why": "W", "data": {"kind": "guess-number", "label": "Price",
                                     "answer": 2.2, "min": 0, "max": 30,
                                     "unit": "%", "unit_after": True}}
        sb = self._storyboard([self._hero(), game])
        errors = rules.check(sb, Article(body=""), TEMPLATES)
        self.assertTrue(any("states the game's answer" in e for e in errors), errors)

    def test_hero_with_a_different_game_answer_passes(self):
        game = {"template": "game", "question": "Guess the price?",
                "why": "W", "data": {"kind": "guess-number", "label": "Price",
                                     "answer": 20, "min": 0, "max": 30,
                                     "unit": "%", "unit_after": True}}
        sb = self._storyboard([self._hero(), game])
        self.assertEqual(rules.check(sb, Article(body=""), TEMPLATES), [])

    def test_hero_renders_the_final_value_and_counts_up(self):
        sb = self._storyboard([self._hero()])
        env = KIT.environment()
        view = KIT.story_view(env, TEMPLATES, sb, Article(body=""), KIT.labels())
        html = view["scenes"][0]["html"]
        self.assertIn('data-hero', html)
        self.assertIn('id="heroCount"', html)
        self.assertIn("2.2", html)
        self.assertIn("requestAnimationFrame", html)
        self.assertNotIn("{{", html)

    def test_every_hero_class_the_template_emits_has_a_css_rule(self):
        hero = TEMPLATES["hero"]
        template_text = (hero.dir / "template.html.j2").read_text(encoding="utf-8")
        css = (hero.dir / "style.css").read_text(encoding="utf-8")
        emitted = set(re.findall(r"hero-[a-z-]+", template_text))
        self.assertTrue(emitted)
        for name in sorted(emitted):
            self.assertIn(f".{name}", css, name)


class MapRouteTests(unittest.TestCase):
    """The map's route and pulsing pins: geography, not facts."""

    def _storyboard(self, data):
        return {"headline": {"title": "T", "dek": "D", "topic": "world"},
                "scenes": [{"template": "map", "question": "Where?",
                            "why": "W", "data": data}]}

    def _data(self):
        return {"places": [
                    {"name": "Strait of Hormuz", "lat": 26.57, "lng": 56.25,
                     "note": "Tankers pass here", "pulse": True},
                    {"name": "Muscat", "lat": 23.59, "lng": 58.41}],
                "route": [{"lat": 25.2, "lng": 57.8},
                          {"lat": 26.6, "lng": 56.3},
                          {"lat": 26.8, "lng": 54.8}]}

    def test_route_and_pulse_render(self):
        env = KIT.environment()
        view = KIT.story_view(env, TEMPLATES, self._storyboard(self._data()),
                              Article(body=""), KIT.labels())
        html = view["scenes"][0]["html"]
        self.assertIn("map-route", html)
        self.assertIn("animateMotion", html)
        self.assertIn("map-pin--pulse", html)
        self.assertNotIn("{{", html)

    def test_route_waypoints_are_not_grounded(self):
        # The waypoints (25.2, 57.8, ...) are not in the article — they
        # are geography, not facts. The schema marks them x-ungrounded,
        # so the shared walker skips them.
        article = Article(body="Tankers pass through the strait.")
        self.assertEqual(KIT.check(self._storyboard(self._data()), article,
                                   TEMPLATES), [])

    def test_route_schema_rejects_one_waypoint(self):
        data = self._data()
        data["route"] = [{"lat": 25.2, "lng": 57.8}]
        self.assertTrue(validate(data, TEMPLATES["map"].schema))



class MapZoomTests(unittest.TestCase):
    """Zoom and pan: wired by the map's own script, words from the labels."""

    def _html(self, labels=None):
        env = KIT.environment()
        storyboard = {"headline": {"title": "T", "dek": "D", "topic": "world"},
                      "scenes": [{"template": "map", "question": "Where?",
                                  "data": TEMPLATES["map"].example["data"]}]}
        view = KIT.story_view(env, TEMPLATES, storyboard, Article(body=""),
                              labels or KIT.labels())
        return view["scenes"][0]["html"]

    def test_the_controls_start_hidden_and_the_script_wires_them(self):
        html = self._html()
        self.assertIn('<div class="map-tools" hidden>', html)
        self.assertIn('<p class="note map-hint" hidden>', html)
        self.assertIn('aria-label="Zoom in"', html)
        self.assertIn("document.currentScript.closest('.map')", html)

    def test_zooming_moves_a_window_onto_vector_layers_never_stretches_them(self):
        # A CSS scale on the map turns it into a blurry bitmap; the script
        # narrows each layer's viewBox instead and fades finer layers in.
        html = self._html()
        self.assertIn("setAttribute('viewBox'", html)
        self.assertIn("data-zoom-level", html)
        self.assertNotIn("scale(' + k", html)

    def test_a_plain_wheel_still_scrolls_the_page(self):
        # Only a pinch (which a trackpad sends as Ctrl + wheel) or Ctrl/Cmd
        # with the wheel zooms; anything else is left to the page.
        html = self._html()
        self.assertIn("if (!e.ctrlKey && !e.metaKey) return;", html)

    def test_the_zoom_script_makes_no_network_calls(self):
        html = self._html()
        for call in ("fetch(", "XMLHttpRequest", "WebSocket", "sendBeacon", "Math.random"):
            self.assertNotIn(call, html)

    def test_traditional_chinese_words_reach_the_controls(self):
        from template_rendering.labels import load_labels
        html = self._html(load_labels(PACKAGE_DIR.parent / "labels" / "zh-Hant.json"))
        self.assertIn('aria-label="放大"', html)


if __name__ == "__main__":
    unittest.main()


class MotionRules(unittest.TestCase):
    """The motion Marco asked for: timeline moments arrive slowly, one at a
    time, and a quote floats up to the surface."""

    def test_timeline_moments_arrive_slowly_one_by_one(self):
        css = (TEMPLATES["timeline"].dir / "style.css").read_text(encoding="utf-8")
        self.assertIn("var(--j, 0) * 1100ms", css)

    def test_the_quote_floats_up_to_the_surface(self):
        css = (TEMPLATES["quote"].dir / "style.css").read_text(encoding="utf-8")
        self.assertIn("@keyframes qt-surface", css)
        self.assertIn("animation: qt-surface", css)
