#!/usr/bin/env python3
"""Tests for primer_figures: the facts a learner will rely on are right, and nonsense is refused in words."""
import json
import unittest

import primer_figures as pf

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


if __name__ == "__main__":
    unittest.main()
