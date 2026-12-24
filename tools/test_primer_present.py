#!/usr/bin/env python3
"""Tests for primer_present.

Written from the two promises the page makes (D-0029): a lesson that is walked away from can
always be picked back up, and a finished one reads back with no session and no network. Plus the
older one it inherits: nobody is handed the answer before the reveal.
"""
import http.client
import json
import os
import re
import signal
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

import primer_present as pp

TOOL = Path(pp.__file__)
NECK = {"type": "fretboard", "id": "neck", "title": "Bass", "strings": ["G", "D", "A", "E"],
        "tuning": [43, 38, 33, 28], "frets": 7, "marks": [{"string": 3, "fret": 3, "label": "Root"}]}
OCTAVE = {"answer": [{"string": 1, "fret": 5, "label": "Octave"}]}
NOTE = "The octave is two strings over and two frets up."
SHOW = {"type": "show_figure", "blank": True, "spec": NECK, "held": OCTAVE, "note": NOTE}
PICTURE = '<svg xmlns="http://www.w3.org/2000/svg" data-state="%s"><text>Bass</text></svg>'
ASK = {"type": "ask", "id": "a1", "kind": "predict", "figure": "neck", "prompt": "Where?"}
SAY = {"type": "say", "text": "Hello."}


class Case(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.path = self.dir / "lessons" / "bass" / "2026-01-02-octaves.lesson.jsonl"

    def lesson(self, *events, write=True, path=None):
        lesson = pp.Lesson(path or self.path, "Octaves", write=write)
        self.addCleanup(lesson.close)
        for e in events:
            lesson.add(e)
        return lesson


class TestJournal(Case):
    def test_every_beat_is_on_disk_before_add_returns(self):
        lesson = self.lesson()
        for n, event in enumerate((SAY, SHOW, ASK), 2):
            lesson.add(event)
            self.assertEqual(len(self.path.read_text().splitlines()), n)

    def test_reopening_restores_the_whole_lesson(self):
        first = self.lesson(SAY, SHOW, ASK)
        first.answer("a1", "D string", {"string": 1, "fret": 4})
        first.close()
        again = self.lesson()
        self.assertEqual(again.events, first.events)
        self.assertEqual(again.title, "Octaves")

    def test_a_write_cut_off_by_a_crash_is_dropped_and_the_rest_kept(self):
        self.lesson(SAY, SHOW).close()
        with open(self.path, "ab") as f:
            f.write(b'{"type":"say","text":"half a sen')
        again = self.lesson()
        self.assertEqual([e["type"] for e in again.events], ["lesson", "say", "show_figure"])
        again.add(ASK)
        self.assertEqual(json.loads(self.path.read_text().splitlines()[-1])["id"], "a1")

    def test_damage_in_the_middle_is_reported_and_nothing_is_rewritten(self):
        self.lesson(SAY).close()
        damaged = self.path.read_bytes() + b"<<<<<<< HEAD\n" + b'{"type":"say","text":"x"}\n'
        self.path.write_bytes(damaged)
        with self.assertRaisesRegex(pp.LessonError, "line 3"):
            pp.Lesson(self.path)
        self.assertEqual(self.path.read_bytes(), damaged)

    def test_two_sessions_cannot_write_one_lesson(self):
        self.lesson(SAY)
        with self.assertRaisesRegex(pp.LessonError, "already open"):
            pp.Lesson(self.path)

    def test_a_newer_lesson_format_is_refused_not_misread(self):
        self.path.parent.mkdir(parents=True)
        self.path.write_text('{"type":"lesson","v":99,"title":"x"}\n')
        with self.assertRaisesRegex(pp.LessonError, "newer primer"):
            pp.Lesson(self.path)

    def test_reading_status_never_changes_the_file(self):
        self.lesson(SAY).close()
        with open(self.path, "ab") as f:
            f.write(b'{"torn')
        before = self.path.read_bytes()
        self.lesson(write=False).summary()
        self.assertEqual(self.path.read_bytes(), before)


class TestResume(Case):
    """A new session knows only what `status` prints, so that has to be enough to go on."""

    def test_walked_away_from_an_open_question(self):
        text = self.lesson(SAY, SHOW, ASK).summary()
        self.assertIn("NEXT: question 'a1' is open", text)
        self.assertIn('"Octave"', text, "a new session needs the answer to teach the reveal")

    def test_answered_but_the_session_died_before_responding(self):
        lesson = self.lesson(SAY, SHOW, ASK)
        lesson.answer("a1", "D string, fret 4")
        self.assertIn("LEARNER: D string, fret 4", lesson.summary())
        self.assertIn("NEXT: the learner's last answer has had no response", lesson.summary())

    def test_between_beats_and_after_the_recap(self):
        lesson = self.lesson(SAY)
        self.assertIn("NEXT: carry on", lesson.summary())
        lesson.add({"type": "recap", "items": ["One thing."]})
        self.assertIn("NEXT: the recap is done", lesson.summary())


class TestAnswerIsHeldBack(Case):
    def test_the_page_never_receives_it_before_the_reveal(self):
        lesson = self.lesson(SAY, SHOW, ASK)
        self.assertNotIn("Octave\"", json.dumps(lesson.page_events()[1:]))
        lesson.answer("a1", "somewhere")
        self.assertNotIn("Octave\"", json.dumps(lesson.page_events()[1:]))
        lesson.add({"type": "reveal", "figure": "neck"})
        self.assertIn("Octave\"", json.dumps(lesson.page_events()[1:]))

    def test_exporting_an_unfinished_lesson_does_not_spoil_it(self):
        html = pp.export(self.lesson(SAY, SHOW, ASK)).read_text()
        self.assertNotIn('"label":"Octave"', html)

    def test_an_answer_left_in_the_spec_is_refused(self):
        bad = {**SHOW, "spec": {**NECK, **OCTAVE}}
        with self.assertRaisesRegex(pp.LessonError, "gives the answer away"):
            self.lesson(bad)

    def test_a_blank_figure_must_carry_its_answer(self):
        with self.assertRaisesRegex(pp.LessonError, "must carry the answer"):
            self.lesson({"type": "show_figure", "blank": True, "spec": NECK, "note": NOTE})

    def test_no_reveal_while_the_question_is_open(self):
        with self.assertRaisesRegex(pp.LessonError, "still open"):
            self.lesson(SHOW, ASK, {"type": "reveal", "figure": "neck"})


class TestRules(Case):
    def test_refused_events_name_the_problem_and_record_nothing(self):
        lesson = self.lesson(SHOW)
        size = self.path.stat().st_size
        for event, problem in (
            ({"type": "html", "text": "x"}, "one of"),
            ({"type": "say", "text": ""}, "'text'"),
            ({"type": "say", "text": "x", "style": "red"}, "not a field"),
            ({"type": "show_figure", "note": NOTE, "spec": {**NECK, "type": "nope"}}, "unknown figure type"),
            ({"type": "show_figure", "note": NOTE, "spec": {**NECK, "id": 'a"><script>'}}, "'id'"),
            ({"type": "show_figure", "note": NOTE, "spec": {**NECK, "id": "b", "frets": "7"}}, "'frets'"),
            ({"type": "show_figure", "note": NOTE, "spec": {**NECK, "id": "b", "frets": True}}, "'frets'"),
            ({"type": "show_figure", "note": NOTE, "spec": {**NECK, "id": "b", "marks": [{"string": 0, "fret": 9, "label": "x"}]}}, "off the neck"),
            ({"type": "show_figure", "note": NOTE, "spec": NECK}, "already used"),
            ({"type": "reveal", "figure": "zzz"}, "not a blank figure"),
            ({"type": "ask", "id": "q", "kind": "predict", "prompt": "?"}, "needs a 'figure'"),
            ({"type": "answer", "id": "a1", "text": "x"}, "one of"),
        ):
            with self.subTest(event=event), self.assertRaisesRegex(pp.LessonError, problem):
                lesson.add(event)
        self.assertEqual(self.path.stat().st_size, size)

    def test_an_answer_is_taken_once(self):
        lesson = self.lesson(SHOW, ASK)
        lesson.answer("a1", "first")
        with self.assertRaises(pp.LessonError):
            lesson.answer("a1", "second")


class TestExport(Case):
    def test_hostile_text_stays_text(self):
        nasty = "</script><script>alert(1)</script><!-- & \u2028 ]]>"
        html = pp.export(self.lesson({"type": "say", "text": nasty})).read_text()
        self.assertNotIn("alert(1)</script>", html)
        data = re.search(r'id="lesson">(.*?)</script>', html, re.S).group(1)
        self.assertEqual(json.loads(data)[1]["text"], nasty)

    def test_the_saved_page_cannot_reach_the_network(self):
        html = pp.export(self.lesson(SAY)).read_text()
        self.assertIn("default-src 'none'", html)
        self.assertNotIn("connect-src", html)
        code = re.sub(r'<script type="application/json".*?</script>', "", html, flags=re.S)
        for script in re.findall(r"<script[^>]*>(.*?)</script>", code, re.S):
            # `.fetch(` is a method in the bundled formula library; a bare fetch( is the network.
            self.assertIsNone(re.search(r"(?<![.\w])fetch\s*\(|\bnew\s+(?:EventSource|WebSocket|XMLHttpRequest)|sendBeacon", script))
        tags = re.sub(r"(<script[^>]*>).*?</script>", r"\1", code, flags=re.S)
        self.assertIsNone(re.search(r'<[^>]+(?:src|href)="(?!data:)', tags))

    def test_lessons_from_earlier_versions_still_open(self):
        fixtures = sorted((TOOL.parent.parent / "frontend" / "fixtures").glob("*" + pp.SUFFIX))
        self.assertTrue(fixtures)
        for fixture in fixtures:
            with self.subTest(fixture=fixture.name):
                copy = self.dir / fixture.name
                copy.write_bytes(fixture.read_bytes())
                old = pp.Lesson(copy, write=False)
                self.assertIn("NEXT: the recap is done", old.summary())
                pp.export(old)
                replay = self.lesson(path=self.dir / ("replay-" + fixture.name))
                for e in old.events[1:]:      # today's rules still accept every beat it holds
                    e = {k: v for k, v in e.items() if k != "at"}
                    replay.answer(e["id"], e["text"], e.get("guess")) if e["type"] == "answer" else replay.add(e)

    def test_it_can_be_rebuilt_from_the_journal_alone(self):
        lesson = self.lesson(SAY, SHOW, ASK)
        out = pp.export(lesson)
        first = out.read_bytes()
        out.unlink()
        self.assertEqual(pp.export(pp.Lesson(self.path, write=False)).read_bytes(), first)


class TestWrittenLesson(Case):
    """What is left if primer is gone: Markdown, SVG and CSV that stand on their own."""

    def finished(self):
        lesson = self.lesson({"type": "say", "text": "Here is the [root G](root), a **root**."}, SHOW, ASK)
        lesson.answer("a1", "D string <b>\nor so")
        lesson.add({"type": "reveal", "figure": "neck"})
        pp.save_picture(lesson, "neck", PICTURE % "shown", [["Mark", "Note"], ["Root", "G"], ["a|b", "G"]])
        lesson.add({"type": "working", "title": "Sum", "lines": [["+10", "two strings"]], "result": ["12", "an [octave](other)"]})
        lesson.add({"type": "recap", "items": ["One shape."]})
        return lesson

    def test_it_holds_the_teaching_the_pictures_the_numbers_and_the_answers(self):
        text = pp.transcript(self.finished())
        for part in ("Here is the root G, a **root**.", "](<2026-01-02-octaves.figures/neck.svg>)", NOTE, "| Root | G |",
                     "a\\|b", "**Question:** Where?", "> D string &lt;b>\n> or so", "| **12** | an octave |", "- One shape."):
            self.assertIn(part, text)
        self.assertNotIn("Not finished", text)

    def test_every_link_in_it_is_a_file_beside_it(self):
        lesson = self.finished()
        for link in re.findall(r"\]\(<?(.*?)>?\)", pp.transcript(lesson)):
            self.assertTrue((self.path.parent / link).is_file(), link)

    def test_an_unfinished_one_does_not_spoil_the_open_question(self):
        text = pp.transcript(self.lesson(SAY, SHOW, ASK))
        self.assertNotIn(NOTE, text)
        self.assertIn("Not finished yet", text)

    def test_a_figure_must_say_what_it_shows(self):
        with self.assertRaisesRegex(pp.LessonError, "'note' is missing"):
            self.lesson({k: v for k, v in SHOW.items() if k != "note"})

    def test_a_picture_from_before_the_reveal_never_replaces_the_finished_one(self):
        lesson = self.finished()
        pp.save_picture(lesson, "neck", PICTURE % "blank", None)
        self.assertEqual(pp.missing_pictures(lesson), [])

    def test_pictures_carry_shapes_and_text_only(self):
        lesson = self.lesson(SHOW)
        head = '<svg xmlns="http://www.w3.org/2000/svg" data-state="blank"'
        for svg in (f"{head}><script>1</script></svg>", f'{head} onload="x()"/>', f"{head}><foreignObject/></svg>",
                    f'{head}><path fill="url(http://evil.test)"/></svg>', f'{head}><image href="http://e.test"/></svg>',
                    '<!DOCTYPE svg [<!ENTITY a "b">]>' + PICTURE % "blank", "<html/>", "not xml"):
            with self.subTest(svg=svg), self.assertRaises(pp.LessonError):
                pp.save_picture(lesson, "neck", svg, None)
        with self.assertRaises(pp.LessonError):
            pp.save_picture(lesson, "../../escape", PICTURE % "blank", None)
        self.assertFalse(pp.figures_dir(self.path).exists())


class TestBridge(Case):
    """The real process, over real HTTP, killed the way a closed laptop kills it."""

    def setUp(self):
        super().setUp()
        self.env = {**os.environ, "XDG_CACHE_HOME": str(self.dir / "cache")}

    def serve(self):
        proc = subprocess.Popen([sys.executable, str(TOOL), "serve", "--lesson", str(self.path), "--port", "0"],
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=self.env)
        self.addCleanup(lambda: (proc.kill(), proc.wait(), proc.stdout.close(), proc.stderr.close()))
        url = proc.stdout.readline().strip()
        self.host, _, self.token = url.removeprefix("http://").partition("/live#")
        return proc

    def tool(self, *args):
        return subprocess.run([sys.executable, str(TOOL), *args], capture_output=True, text=True, env=self.env)

    def post(self, body, **headers):
        c = http.client.HTTPConnection(self.host, timeout=10)
        c.request("POST", "/answer", json.dumps(body), {"x-primer-token": self.token, **headers})
        code = c.getresponse().status
        c.close()
        return code

    def test_killed_after_the_answer_then_resumed(self):
        proc = self.serve()
        result = {}
        waiting = threading.Thread(target=lambda: result.update(r=self.tool("send", json.dumps([SHOW, ASK]))))
        waiting.start()
        for _ in range(100):
            if self.post({"id": "a1", "text": "D string", "guess": {"string": 1, "fret": 4}}) == 200:
                break
            time.sleep(0.05)
        os.kill(proc.pid, signal.SIGKILL)
        proc.wait()
        waiting.join()
        self.assertIn("> D string", pp.transcript_path(self.path).read_text(), "readable even though nobody finished")
        stopped = self.tool("send", json.dumps(SAY))
        self.assertEqual(stopped.returncode, 1)
        self.assertIn("The lesson is saved", stopped.stderr)

        self.serve()
        status = self.tool("status").stdout
        self.assertIn("LEARNER: D string", status)
        self.assertIn("has had no response", status)
        self.assertEqual(self.tool("send", json.dumps({"type": "reveal", "figure": "neck"})).returncode, 0)

    def test_an_answer_given_while_nobody_was_waiting_is_not_lost(self):
        self.serve()
        self.assertEqual(self.tool("send", json.dumps([SHOW, ASK]), "--timeout", "0").returncode, pp.STILL_WAITING)
        self.assertEqual(self.post({"id": "a1", "text": "later"}), 200)
        self.assertIn("has had no response", self.tool("wait").stdout)
        self.assertIn("LEARNER: later", self.tool("status").stdout)

    def test_only_our_page_may_answer(self):
        self.serve()
        self.tool("send", json.dumps([SHOW, ASK]), "--timeout", "0")
        body = {"id": "a1", "text": "x"}
        self.assertEqual(self.post(body, **{"x-primer-token": "wrong"}), 403)
        self.assertEqual(self.post(body, origin="http://evil.test"), 403)
        self.assertEqual(self.post(body, host="evil.test"), 403)
        self.assertNotIn("LEARNER", self.tool("status").stdout)
        mode = (self.dir / "cache/primer/present.json").stat().st_mode & 0o777
        self.assertEqual(mode, 0o600)

    def test_a_bad_event_in_a_list_says_what_was_already_shown(self):
        self.serve()
        got = self.tool("send", json.dumps([SAY, {"type": "nope"}]))
        self.assertEqual(got.returncode, 1)
        self.assertIn("The first 1 of 2 were shown", got.stderr)


if __name__ == "__main__":
    unittest.main()
