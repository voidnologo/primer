#!/usr/bin/env python3
"""Tests for primer_article: what a reader would trip over is caught, and what is only unusual is let through."""
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

import primer_article as pa

GOOD = """# How a pool of dice behaves

Four dice sounds like plenty. **Overwatch** means holding your shot.

![Chance by number of dice](figures/odds.svg)

```python
# not a title
[not a link](nowhere.md)
```

## Sources

- [The rules](https://example.com/rules)
"""
FIGURE = {"type": "figure", "id": "odds"}


class Case(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        (self.folder / "figures").mkdir()
        (self.folder / "figures" / "odds.svg").write_text("<svg/>")

    def check(self, text, *events):
        (self.folder / "README.md").write_text(text)
        return pa.check(self.folder, list(events))

    def assertProblem(self, words, text, *events):
        problems, _ = self.check(text, *events)
        self.assertEqual(len(problems), 1, problems)
        self.assertIn(words, problems[0])

    def test_a_good_article_passes_with_nothing_to_say(self):
        self.assertEqual(self.check(GOOD, FIGURE, {"type": "term", "term": "overwatch"}), ([], []))

    def test_what_would_break_on_github_is_a_problem(self):
        for words, bad in (("points at nothing", "[a](notes/gone.md)"), ("points at nothing", "![a](/home/me/x.svg)"),
                           ("only works on this computer", "[a](http://127.0.0.1:4000/x)"),
                           ("could vanish", "![a](https://example.com/x.png)"),
                           ("works only during a lesson", "[a](#odds)"), ("needs words", "![](figures/odds.svg)")):
            with self.subTest(bad):
                self.assertProblem(words, GOOD.replace("Four dice", f"{bad} Four dice"), FIGURE)

    def test_a_figure_the_page_never_drew_says_what_to_do(self):
        (self.folder / "figures" / "odds.svg").unlink()
        self.assertProblem("reload the page", GOOD, FIGURE)

    def test_a_word_they_asked_about_has_to_be_explained(self):
        self.assertProblem("'Initiative'", GOOD, FIGURE, {"type": "term", "term": "Initiative"})

    def test_shape(self):
        self.assertProblem("one title", GOOD.removeprefix("# "), FIGURE)
        self.assertProblem("'## Sources'", GOOD.split("## Sources")[0], FIGURE)
        self.assertProblem("Sources comes last", GOOD + "\n## Coda\n\nMore.\n", FIGURE)
        self.assertProblem("own files", GOOD.replace("## Sources", "## Open threads\n\n- x\n\n## Sources"), FIGURE)
        self.assertProblem("write the article first", "  \n")

    def test_a_retelling_and_an_unused_figure_are_only_pointed_out(self):
        problems, doubts = self.check(GOOD.replace("Four dice", "You guessed that four dice"), FIGURE, {**FIGURE, "id": "spare"})
        self.assertEqual(problems, [])
        self.assertIn("spare", doubts[0])
        self.assertIn("you guessed", doubts[1])

    def test_length_is_judged_against_time_learning_not_time_away(self):
        start = datetime(2027, 1, 5, tzinfo=timezone.utc)
        steps = [*range(0, 25), 25 + 60 * 24 * 3, *range(26 + 60 * 24 * 3, 41 + 60 * 24 * 3)]   # three days off in the middle
        events = [{**FIGURE, "at": (start + timedelta(minutes=m)).isoformat()} for m in steps]
        self.assertEqual(pa.taught(events), 44)
        self.assertIn("Aim for 10 to 15", self.check(GOOD, *events)[1][-1])
        long = GOOD.replace("Four dice", "word " * 2700 + "Four dice")
        self.assertEqual(pa.minutes(long), 12)
        self.assertEqual(self.check(long, *events), ([], []))


if __name__ == "__main__":
    unittest.main()
