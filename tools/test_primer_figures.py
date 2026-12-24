#!/usr/bin/env python3
"""Tests for primer_figures: the facts a learner will rely on are right, and nonsense is refused in words."""
import json
import unittest

import primer_figures as pf
import primer_solids as solids

BOXES = {"kind": "boxes", "rows": [[{"id": "a", "label": "Browser"}], [{"id": "b", "label": "Server"}], [{"id": "c", "label": "Store"}]],
         "arrows": [{"from": "a", "to": "b", "label": "asks"}, {"from": "b", "to": "c"}]}
MAP = {"kind": "map", "grid": ["#######",
                               "#..#..#",
                               "#..#c.#",
                               "#.....#",
                               "#######"],
       "people": [{"name": "Al", "side": 0, "at": [1, 3]}, {"name": "Bo", "side": 1, "at": [5, 1]},
                  {"name": "Cy", "side": 1, "at": [5, 3]}], "sight": "Al"}
LINE = {"kind": "notation", "bars": [[[1, 0, 1], [1, 3, 1], [2, 2, 1.5], ["rest", 0.5]]]}


class Case(unittest.TestCase):
    def assertRefused(self, words, draw):
        self.assertIn(words, "; ".join(pf.problems(draw)))


class TestLibrary(Case):
    def test_every_kind_is_documented_and_saves_plain_json(self):
        for kind in pf.KINDS:
            self.assertIn(f"\n    {kind} ", pf.__doc__)
        for draw in (BOXES, MAP, LINE, {"kind": "fretboard", "notes": [{"string": 1, "fret": 3}]}):
            self.assertEqual(pf.problems(draw), [])
            json.dumps(pf.facts(draw))
            self.assertTrue(pf.said(draw))


class TestBoxes(Case):
    def test_an_arrow_that_would_run_behind_a_box_is_refused(self):
        self.assertRefused("behind 'b'", {**BOXES, "arrows": [{"from": "a", "to": "c"}]})

    def test_boxes_stay_inside_and_apart(self):
        row = [{"id": f"n{i}", "label": "x"} for i in range(5)]
        spots = sorted(pf.boxes_place({"rows": [row]}).values())
        self.assertTrue(spots[0][0] >= 0 and spots[-1][0] + spots[-1][2] <= pf.WIDE)
        self.assertTrue(all(b[0] - (a[0] + a[2]) >= 30 for a, b in zip(spots, spots[1:])))

    def test_names_have_to_match(self):
        self.assertRefused("'z' is not in", {**BOXES, "trace": ["a", "z"]})


class TestMap(Case):
    def test_walls_block_low_cover_shelters_only_someone_beside_it(self):
        grid = ["......", "..#...", "......", "....c.", "......"]
        self.assertEqual(pf.sight(grid, (0, 1), (5, 1)), pf.BLOCKED)
        self.assertEqual(pf.sight(grid, (0, 0), (5, 0)), pf.CLEAR)
        self.assertEqual(pf.sight(grid, (0, 3), (5, 3)), pf.COVER)      # crouched right behind it
        self.assertEqual(pf.sight(grid, (5, 3), (0, 3)), pf.CLEAR)      # the same crate, far from the target

    def test_seeing_past_a_wall_works_the_same_both_ways(self):
        grid = [".....", ".#.#.", "..#..", ".#...", "....."]
        floor = [(x, y) for y in range(5) for x in range(5) if grid[y][x] == "."]
        for a in floor:
            for b in floor:
                if a != b:
                    self.assertEqual(pf.sight(grid, a, b), pf.sight(grid, b, a), (a, b))

    def test_a_corner_only_touched_does_not_block(self):
        self.assertEqual(pf.sight(["...", ".#.", "..."], (0, 1), (1, 0)), pf.CLEAR)
        self.assertEqual(pf.sight(["..", "#."], (0, 0), (1, 1)), pf.CLEAR)

    def test_the_words_and_the_moving_picture_agree(self):
        self.assertEqual(pf.said(MAP), "Al sees: Bo blocked, Cy clear")
        self.assertEqual(pf.map_sight(MAP)["1,3"], "-xo")
        self.assertNotIn("4,2", pf.map_sight(MAP))                       # nobody stands in cover

    def test_people_stand_on_floor_inside_the_map(self):
        for at, why in (([3, 1], "a wall"), ([4, 2], "cover"), ([9, 9], "off the map"), ([5, 1], "share a cell")):
            self.assertRefused(why, {**MAP, "people": [{**MAP["people"][0], "at": at}, *MAP["people"][1:]]})
        self.assertRefused("same length", {**MAP, "grid": ["###", "#.", "###"]})


class TestMusic(Case):
    def test_notes_on_a_bass_are_named_right(self):
        rows = pf.table({"kind": "fretboard", "notes": [{"string": s, "fret": f} for s, f in ((1, 0), (1, 3), (2, 3), (3, 5), (4, 4))]})
        self.assertEqual([r[2] for r in rows[1:]], ["E", "G", "C", "G", "B"])
        self.assertEqual(pf.fretboard_names({"flats": True, "frets": [0, 3]})[1], ["A", "B♭", "B", "C"])

    def test_notes_sit_where_a_bass_player_reads_them(self):
        # Steps up from the bottom line of the bass staff (G). Open E is a ledger line below, open G the top space.
        steps = {(1, 0): -2, (1, 3): 0, (2, 0): 1, (3, 0): 4, (4, 0): 7}
        for (string, fret), step in steps.items():
            note = pf.notation_notes({"bars": [[[string, fret, 4]]]})[0]
            self.assertEqual(note["step"], step, (string, fret))

    def test_a_bar_has_to_add_up(self):
        self.assertRefused("bar 1 holds 3 beats and needs 4", {**LINE, "bars": [[[1, 0, 2], [1, 0, 1]]]})
        self.assertEqual([n["beat"] for n in pf.notation_notes(LINE)], [1, 2, 3, 4.5])


def model(*parts, **more):
    return {"kind": "model", "parts": [{"name": f"p{n}", "shape": s, "size": z, **k} for n, (s, z, k) in enumerate(parts)], **more}


ONE_OF_EACH = [("box", [4, 3, 2], {}), ("ramp", [4, 3, 2], {}), ("cylinder", [4, 5], {}), ("cone", [4, 0, 5], {}), ("cone", [0, 4, 5], {}),
               ("sphere", [6], {}), ("tube", [6, 3, 2], {}), ("cylinder", [2, 8], {"lying": "x"}), ("box", [1, 2, 3], {"lying": "y"})]


class TestModel(Case):
    def test_every_solid_is_closed_and_faces_outward(self):
        for shape in ONE_OF_EACH:
            with self.subTest(shape):
                self.assertEqual(pf.problems(model(shape)), [])
                pieces = {}
                for f in solids.build(model(shape))["faces"]:
                    pieces.setdefault(f["piece"], []).append([tuple(p) for p in f["at"]])
                for faces in pieces.values():
                    edges = [(a, b) for f in faces for a, b in zip(f, [*f[1:], f[0]])]
                    self.assertEqual(sorted(edges), sorted((b, a) for a, b in edges))      # each edge met once from each side
                    middle = [sum(p[k] for f in faces for p in f) / sum(map(len, faces)) for k in range(3)]
                    for f in faces:
                        out = sum(n * (a - m) for n, a, m in zip(solids.normal(f), f[0], middle))
                        self.assertGreater(out, 0)

    def test_sizes_and_places_are_what_was_asked_for(self):
        rows = pf.table(model(("box", [4, 3, 2], {"at": [10, 0, 5]}), ("cylinder", [2, 8], {"lying": "x"}), ("sphere", [6], {})))
        self.assertEqual(rows[1][2:], [4, 3, 2, 5])
        self.assertEqual([round(v) for v in rows[2][2:]], [8, 2, 2, 0])
        self.assertEqual(rows[3][4], 6)

    def test_overhangs_are_judged_from_upright(self):
        def hangs(*parts, limit=45):
            return solids.build(model(*parts, overhang=limit))["hanging"]
        self.assertEqual(hangs(("box", [4, 4, 4], {})), {})                                    # flat on the bed
        self.assertEqual(hangs(("box", [4, 4, 1], {"at": [0, 0, 5]})), {"p0": 90})             # floating
        self.assertEqual(hangs(("box", [4, 4, 5], {}), ("box", [2, 2, 1], {"at": [0, 0, 5]})), {})      # wholly on another
        self.assertEqual(hangs(("cone", [2, 6, 4], {})), {})                                   # 26° out from upright prints
        self.assertEqual(list(hangs(("cone", [2, 10, 2], {}))), ["p0"])                        # 63° doesn't
        self.assertEqual(hangs(("cone", [2, 10, 2], {}), limit=70), {})

    def test_the_tutor_hears_layers_and_supports(self):
        tee = model(("box", [4, 4, 10], {}), ("box", [20, 4, 2], {"at": [0, 0, 10]}), layers=0.2, overhang=45)
        self.assertEqual(pf.said(tee), "20 x 4 x 12 mm; 60 layers of 0.2 mm; needs support under: p1 (90° from upright)")

    def test_only_the_part_of_an_underside_in_the_air_hangs(self):
        tee = model(("box", [4, 4, 10], {}), ("box", [20, 4, 2], {"at": [0, 0, 10]}), overhang=45)
        under = [f for f in solids.build(tee)["faces"] if solids.normal(f["at"])[2] < -0.9 and f["part"] == 1]
        area = lambda which: sum(solids._area(f["at"]) for f in under if bool(f.get("hangs")) == which)
        self.assertAlmostEqual(area(True), 64)          # two arms, 8 by 4
        self.assertAlmostEqual(area(False), 16)         # the 4 by 4 on the post
        ring = model(("tube", [10, 6, 4], {}), ("cylinder", [10, 1], {"at": [0, 0, 4]}), overhang=45)
        self.assertEqual(list(solids.build(ring)["hanging"]), ["p1"])       # a lid spans the hole

    def test_nonsense_is_refused(self):
        self.assertRefused("a cone takes [across the bottom", model(("cone", [4, 5], {})))
        self.assertRefused("more than zero", model(("box", [4, 0, 5], {})))
        self.assertRefused("as wide as the tube", model(("tube", [4, 4, 5], {})))
        self.assertRefused("from 2 to 1000", model(("box", [4, 4, 5], {}), layers=0.001))


if __name__ == "__main__":
    unittest.main()
