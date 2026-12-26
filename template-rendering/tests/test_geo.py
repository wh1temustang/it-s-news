"""Map geometry: framing, clipping, path data and the scale bar."""
from __future__ import annotations

import re
import unittest

from template_rendering import geo
from template_rendering.article import parse

VIENNA, BARCELONA = (48.21, 16.37), (41.39, 2.17)


class FitTests(unittest.TestCase):
    def test_every_place_is_inside_the_frame(self):
        drawn = geo.draw([VIENNA, BARCELONA, (47.38, 8.54)])
        for pin in drawn["pins"]:
            self.assertTrue(5 < pin["left"] < 95, pin)
            self.assertTrue(5 < pin["top"] < 95, pin)

    def test_one_place_sits_in_the_middle_with_room_around_it(self):
        view = geo.fit([VIENNA])
        self.assertAlmostEqual(view.project(VIENNA[1], VIENNA[0])[0], geo.WIDTH / 2)
        self.assertAlmostEqual(2 * view.half_h, geo.DEFAULT_SPAN_ONE_PLACE)

    def test_scope_sets_the_minimum_zoom(self):
        city = geo.fit([VIENNA], "city")
        country = geo.fit([VIENNA], "country")
        self.assertLess(city.half_h, country.half_h)
        self.assertAlmostEqual(2 * country.half_h, geo.MIN_SPAN["country"])

    def test_city_scope_shows_a_recognisable_region(self):
        city = geo.fit([VIENNA], "city")
        self.assertAlmostEqual(2 * city.half_h, geo.MIN_SPAN["city"])
        self.assertAlmostEqual(2 * city.half_h, 3.0)

    def test_country_scope_span_is_unchanged(self):
        country = geo.fit([VIENNA], "country")
        self.assertAlmostEqual(2 * country.half_h, 14.0)
        west, _, east, _ = geo.fit([VIENNA], "world").bounds()
        self.assertEqual((west, east), (-180.0, 180.0))
        self.assertIsNone(geo.draw([VIENNA], "world")["scale"])

    def test_the_main_place_is_the_first(self):
        pins = geo.draw([VIENNA, BARCELONA])["pins"]
        self.assertEqual([p["main"] for p in pins], [True, False])
        self.assertEqual([p["n"] for p in pins], [1, 2])


class DrawTests(unittest.TestCase):
    def test_coastline_and_borders_are_drawn_as_compact_paths(self):
        drawn = geo.draw([VIENNA, BARCELONA])
        for key in ("land", "borders"):
            self.assertTrue(drawn[key], key)
            self.assertRegex(drawn[key], r"^[Mlz0-9. -]+$")
        # Clipping keeps a regional map small.
        self.assertLess(len(drawn["land"]) + len(drawn["borders"]), 60_000)

    def test_open_ocean_has_no_land(self):
        place = [(-40.0, -130.0)]
        view = geo.fit(place, "city")
        self.assertEqual(geo._draw_view(view, place, "city")["land"], "")

    def test_open_ocean_widens_until_something_shows(self):
        drawn = geo.draw([(-40.0, -130.0)], "city")
        self.assertTrue(drawn["land"] or drawn["borders"] or drawn["labels"])

    def test_scale_bar_is_a_round_distance(self):
        scale = geo.draw([VIENNA, BARCELONA])["scale"]
        self.assertRegex(scale["label"], r"^(1|2|5)0* km$")
        self.assertTrue(5 < scale["pct"] < 25, scale)

    def test_clip_polygon_to_rectangle(self):
        square = [(-5, -5), (5, -5), (5, 5), (-5, 5)]
        clipped = geo._clip_polygon(square, 0, 0, 10, 10)
        self.assertEqual(sorted(set(clipped)), [(0, 0), (0, 5), (5, 0), (5, 5)])

    def test_clip_line_splits_where_it_leaves(self):
        line = [(-5, 5), (5, 5), (15, 5), (15, 8), (5, 8)]
        runs = geo._clip_line(line, 0, 0, 10, 10)
        self.assertEqual(runs, [[(0, 5), (5, 5), (10, 5)], [(10, 8), (5, 8)]])


class BlankFrameTests(unittest.TestCase):
    # Two places in the BC Rockies, 40 km apart: at a regional zoom the
    # frame is all land, with no coast, border or name to place it.
    QUARTZ_CREEK, GOLDEN = (51.35, -117.53), (51.30, -116.97)

    def test_an_inland_frame_widens_until_something_shows(self):
        tight = geo.fit([self.QUARTZ_CREEK, self.GOLDEN], "region")
        drawn = geo.draw([self.QUARTZ_CREEK, self.GOLDEN], "region")
        self.assertTrue(drawn["borders"] or drawn["labels"])
        self.assertNotIn("coast", drawn)
        # The scale bar reflects the wider frame.
        self.assertNotEqual(drawn["scale"], geo._scale_bar(tight))
        for pin in drawn["pins"]:
            self.assertTrue(5 < pin["left"] < 95, pin)
            self.assertTrue(5 < pin["top"] < 95, pin)

    def test_a_frame_with_a_coast_is_left_as_it_is(self):
        tight = geo.fit([VIENNA, BARCELONA])
        self.assertEqual(geo.draw([VIENNA, BARCELONA])["scale"], geo._scale_bar(tight))

    def test_widening_stops_at_the_continent_span(self):
        view = geo.fit([self.QUARTZ_CREEK], "city")
        while 2 * view.half_h * geo.WIDEN_STEP <= geo.MAX_WIDEN_SPAN:
            view = geo._widen(view, geo.WIDEN_STEP)
        self.assertLessEqual(2 * view.half_h, geo.MAX_WIDEN_SPAN)


class LabelTests(unittest.TestCase):
    DORAL = (25.81, -80.36)   # Miami Doral, G20 venue
    BARIC = (44.65, 20.26)    # Baric, Serbia
    MIAMI = (25.77, -80.19)   # downtown Miami

    def test_doral_city_map_shows_the_bahamas_and_the_atlantic(self):
        labels = [l["en"] for l in geo.draw([self.DORAL], "city")["labels"]]
        self.assertIn("Bahamas", labels)
        self.assertIn("Atlantic Ocean", labels)

    def test_doral_frame_contains_miami_with_a_100_km_scale_bar(self):
        view = geo.fit([self.DORAL], "city")
        west, south, east, north = view.bounds()
        self.assertLess(west, self.MIAMI[1])
        self.assertLess(self.MIAMI[1], east)
        self.assertLess(south, self.MIAMI[0])
        self.assertLess(self.MIAMI[0], north)
        self.assertEqual(geo.draw([self.DORAL], "city")["scale"]["label"], "100 km")

    def test_baric_country_map_names_serbia_and_its_neighbours(self):
        labels = [l["en"] for l in geo.draw([self.BARIC], "country")["labels"]]
        self.assertIn("Serbia", labels)
        self.assertTrue({"Italy", "Hungary", "Romania", "Croatia",
                         "Bosnia and Herzegovina"} <= set(labels))
        self.assertIn("Black Sea", labels)
        self.assertGreaterEqual(len(labels), 10)

    def test_labels_stay_clear_of_pins_and_inside_the_map(self):
        for place, scope in ((self.DORAL, "city"), (self.BARIC, "country"),
                             (VIENNA, "city")):
            drawn = geo.draw([place], scope)
            height = geo.fit([place], scope).height
            for label in drawn["labels"]:
                self.assertTrue(0 < label["left"] < 100, label)
                self.assertTrue(0 < label["top"] < 100, label)
                lx = label["left"] / 100 * geo.WIDTH
                ly = label["top"] / 100 * height
                for pin in drawn["pins"]:
                    px = pin["left"] / 100 * geo.WIDTH
                    py = pin["top"] / 100 * height
                    dist = ((lx - px) ** 2 + (ly - py) ** 2) ** 0.5
                    self.assertGreaterEqual(dist, geo._LABEL_CLEAR_UNITS, label)

    def test_label_anchors_sit_on_land_or_water(self):
        # Every country anchor must be on land and every sea anchor in
        # water, against the same land data the map draws. The Caspian
        # Sea is the one exception: the land data fills lakes as land.
        for row in geo._labels():
            if row["name"] == "Caspian Sea":
                continue
            on_land = _on_land(row["lng"], row["lat"])
            if row["kind"] == "country":
                self.assertTrue(on_land, row)
            else:
                self.assertFalse(on_land, row)


def _on_land(lng: float, lat: float) -> bool:
    """Even-odd point-in-polygon over the map's land rings."""
    land, _ = geo._world()
    inside = False
    for (min_lng, min_lat, max_lng, max_lat), ring in land:
        if not (min_lng <= lng <= max_lng and min_lat <= lat <= max_lat):
            continue
        j = len(ring) - 1
        for i, (xi, yi) in enumerate(ring):
            xj, yj = ring[j]
            if (yi > lat) != (yj > lat):
                if lng < xi + (lat - yi) / (yj - yi) * (xj - xi):
                    inside = not inside
            j = i
    return inside


class MapLayerTests(unittest.TestCase):
    """Ready-made layers per zoom level: a closer coastline as the reader zooms."""

    def test_a_region_map_carries_finer_layers_in_zoom_order(self):
        drawn = geo.draw([(49.28, -123.12), (55.94, -129.99)], "region")
        layers = drawn["layers"]
        self.assertGreaterEqual(len(layers), 1)
        self.assertEqual([l["from"] for l in layers], sorted(l["from"] for l in layers))
        self.assertGreater(layers[0]["from"], 1)
        # The closer coastline has more to it than the whole-map one.
        self.assertGreater(len(layers[-1]["land"]), len(drawn["land"]))

    def test_province_lines_show_only_on_the_closest_layer(self):
        layers = geo.draw([(49.28, -123.12), (50.67, -120.33)], "region")["layers"]
        self.assertTrue(all(l["provinces"] == "" for l in layers[:-1]))

    def test_a_world_map_has_no_layers(self):
        self.assertEqual(geo.draw([(49.28, -123.12)], "world")["layers"], [])


class CityTierTests(unittest.TestCase):
    """Town names by zoom tier: main towns on the whole map, suburbs closer in."""

    def setUp(self):
        # A pin on Kamloops, framed to take in southern BC.
        self.drawn = geo.draw([(50.67, -120.33), (49.28, -123.12)], "region")
        self.tiers = {c["name"]: c["tier"] for c in self.drawn["cities"]}

    def test_the_whole_map_names_main_towns_and_zooming_names_suburbs(self):
        self.assertEqual(self.tiers.get("Victoria"), 0)
        self.assertGreater(self.tiers.get("Burnaby", 0), 0)
        self.assertGreater(self.tiers.get("Surrey", 0), 0)

    def test_every_tier_stays_within_its_cap(self):
        for tier, cap in enumerate(geo.CITY_TIER_CAPS):
            self.assertLessEqual(sum(1 for t in self.tiers.values() if t == tier), cap)

    def test_a_pinned_place_is_not_named_again(self):
        self.assertNotIn("Vancouver", self.tiers)
        self.assertNotIn("Kamloops", self.tiers)

    def test_names_sit_inside_the_frame(self):
        for city in self.drawn["cities"]:
            self.assertTrue(0 <= city["left"] <= 100 and 0 <= city["top"] <= 100, city)

    def test_a_world_map_names_no_towns(self):
        self.assertEqual(geo.draw([(49.28, -123.12)], "world")["cities"], [])


class ArticleTests(unittest.TestCase):
    def test_front_matter_and_title(self):
        a = parse("---\ntitle: \"Quoted\"\nfictional: yes\n---\n# Heading\nBody\n")
        self.assertEqual(a.title, "Quoted")
        self.assertTrue(a.fictional)
        self.assertEqual(a.body, "# Heading\nBody\n")

    def test_title_falls_back_to_first_heading(self):
        self.assertEqual(parse("Intro\n\n# The heading\n").title, "The heading")

    def test_only_http_urls_are_kept(self):
        self.assertIsNone(parse("---\nurl: javascript:x\n---\n").url)
        self.assertEqual(parse("---\nurl: https://a.example\n---\n").url, "https://a.example")

    def test_no_front_matter(self):
        a = parse("Just text\n")
        self.assertEqual((a.meta, a.fictional, a.url), ({}, False, None))
        self.assertTrue(re.match("Just text", a.body))


if __name__ == "__main__":
    unittest.main()
