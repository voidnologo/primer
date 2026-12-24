#!/usr/bin/env python3
"""Tests for primer_lesson: a lesson that is walked away from always comes back whole."""
import http.client
import json
import os
import queue
import signal
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

import primer_figures
import primer_lesson as pl
from test_primer_sync import git, make_repo, two_machines

TOOL = Path(pl.__file__)
SAY = {"type": "say", "text": "Cover adds to the target number."}
STOP = {"type": "stop", "id": "s1", "prompt": "What happens if you move?"}


class Case(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        cache = mock.patch.object(pl, "CACHE", self.root / "cache")
        cache.start()
        self.addCleanup(cache.stop)

    def lesson(self, data, *steps, name="2027-01-05-coriolis", write=True):
        lesson = pl.Lesson(data / "lessons" / "rpg" / name, "Coriolis combat", "rpg", write=write)
        self.addCleanup(lesson.close)
        for step in steps:
            lesson.teach(step)
        return lesson

    def server(self, lesson, data=None):
        server = pl.Server(lesson, data)
        self.addCleanup(server.server_close)
        return server


class TestRecord(Case):
    def test_every_step_is_on_disk_before_it_can_be_shown(self):
        lesson = self.lesson(self.root)
        for n, step in enumerate((SAY, STOP), 2):
            lesson.teach(step)
            self.assertEqual(len(lesson.path.read_text().splitlines()), n)

    def test_a_line_cut_short_by_a_crash_is_dropped_and_the_rest_kept(self):
        lesson = self.lesson(self.root, SAY)
        lesson.close()
        with open(lesson.path, "ab") as f:
            f.write(b'{"type":"say","text":"half a sen')
        again = self.lesson(self.root)
        self.assertEqual(again.events, lesson.events)
        again.teach(STOP)
        self.assertEqual(json.loads(lesson.path.read_text().splitlines()[-1])["id"], "s1")

    def test_damage_elsewhere_is_reported_and_nothing_is_rewritten(self):
        lesson = self.lesson(self.root, SAY)
        lesson.close()
        damaged = lesson.path.read_bytes() + b"<<<<<<< HEAD\n{}\n"
        lesson.path.write_bytes(damaged)
        with self.assertRaisesRegex(pl.LessonError, "line 3"):
            pl.Lesson(lesson.folder, write=True)
        self.assertEqual(lesson.path.read_bytes(), damaged)

    def test_a_full_disk_leaves_no_half_line_behind(self):
        lesson = self.lesson(self.root, SAY)
        before = lesson.path.read_bytes()
        with mock.patch.object(pl.os, "fsync", side_effect=OSError(28, "No space left")):
            with self.assertRaises(OSError):
                lesson.teach(STOP)
        self.assertEqual(lesson.path.read_bytes(), before)
        self.assertIsNone(lesson.open_stop)

    def test_two_sessions_cannot_write_one_lesson(self):
        lesson = self.lesson(self.root, SAY)
        with self.assertRaisesRegex(pl.LessonError, "already open"):
            pl.Lesson(lesson.folder, write=True)

    def test_a_newer_record_is_refused_not_misread(self):
        folder = self.root / "lessons" / "x" / "y"
        (folder / "notes").mkdir(parents=True)
        (folder / "notes" / "lesson.jsonl").write_text('{"type":"lesson","v":99,"title":"x"}\n')
        with self.assertRaisesRegex(pl.LessonError, "newer primer"):
            pl.Lesson(folder)

    def test_asking_after_a_lesson_that_is_not_there_does_not_create_it(self):
        with self.assertRaisesRegex(pl.LessonError, "no lesson"):
            pl.Lesson(self.root / "lessons" / "rpg" / "typo", write=True)
        self.assertFalse((self.root / "lessons").exists())

    def test_refused_steps_name_the_problem_and_record_nothing(self):
        lesson = self.lesson(self.root, SAY, STOP)
        size = lesson.path.stat().st_size
        for step, problem in (("text", "'type'"), ({"type": "reply", "id": "s1", "text": "x"}, "one of"),
                              ({"type": "say", "text": " "}, "'text'"), ({**SAY, "color": "red"}, "not a field"),
                              ({"type": "stop", "id": "../x", "prompt": "?"}, "'id'"), (SAY, "is stopped at 's1'")):
            with self.subTest(step=step), self.assertRaisesRegex(pl.LessonError, problem):
                lesson.teach(step)
        self.assertEqual(lesson.path.stat().st_size, size)

    def test_a_reply_is_taken_once_and_may_be_anything(self):
        lesson = self.lesson(self.root, SAY, STOP)
        lesson.reply("s1", "wait, what is a zone?")
        with self.assertRaises(pl.LessonError):
            lesson.reply("s1", "again")


ODDS = {"type": "figure", "id": "odds", "title": "Odds", "draw": {"kind": "dice-odds", "dice": 4, "again": "Try again"}}
ORDER = {"type": "figure", "id": "order", "title": "Order", "draw": {
    "kind": "turn-order", "sides": ["Us", "Them"], "now": "Bo", "points": 3,
    "who": [{"name": "Al", "side": 0, "does": [["Run", 1], ["Hit", 2]]}, {"name": "Bo", "side": 1, "score": 2}]}}


class TestFigures(Case):
    def test_the_numbers_are_right_and_saved_with_the_figure(self):
        rows = self.lesson(self.root).teach(ODDS)["table"]
        self.assertEqual([round(v) for v in rows[4]], [4, 52, 77])      # 1-(5/6)^4 and 1-(5/6)^8
        self.assertEqual([round(v) for v in rows[8]], [8, 77, 95])
        two = primer_figures.table({"kind": "dice-odds", "dice": 2, "hit": 5, "need": 2})
        self.assertAlmostEqual(two[2][1], 100 / 9, places=1)            # both dice at five or six

    def test_a_figure_that_makes_no_sense_is_refused_in_words(self):
        for draw, why in (({"kind": "pie"}, "one of: dice-odds"), ({"kind": "dice-odds"}, "needs 'dice'"),
                          ({"kind": "dice-odds", "dice": 9}, "raise 'upto'"),
                          ({"kind": "dice-odds", "dice": 2, "colour": "red"}, "no 'colour'"),
                          ({**ORDER["draw"], "now": "Cy"}, "'Cy' is not in 'who'"),
                          ({**ORDER["draw"], "points": 2}, "Al spends 3 of 2")):
            with self.assertRaises(pl.LessonError) as refused:
                pl.check({**ODDS, "draw": draw})
            self.assertIn(why, str(refused.exception))

    def test_an_earlier_figure_can_return_with_a_tweak(self):
        lesson = self.lesson(self.root, ORDER)
        new = lesson.teach({"type": "figure", "id": "order-2", "title": "Now this", "like": "order",
                            "draw": {"who": [{"name": "Al", "note": "Acts out of turn"}]}})
        self.assertEqual([a.get("note") for a in new["draw"]["who"]], ["Acts out of turn", None])
        self.assertEqual(new["draw"]["who"][0]["does"], ORDER["draw"]["who"][0]["does"])
        self.assertNotIn("note", lesson.figures["order"]["draw"]["who"][0])
        with self.assertRaisesRegex(pl.LessonError, "'like': 'order'"):
            lesson.teach(ORDER)

    def test_words_can_point_back_only_at_figures_that_exist(self):
        lesson = self.lesson(self.root, ORDER)
        lesson.teach({"type": "say", "text": "Remember the [turn order](#order)?"})
        self.assertIn("[turn order](../figures/order.svg)", pl.log_markdown(lesson))
        self.assertIn("![Order](../figures/order.svg)", pl.log_markdown(lesson))
        for step in ({"type": "say", "text": "See [this](#nope)."}, {"type": "reveal", "id": "nope"}):
            with self.assertRaisesRegex(pl.LessonError, "no figure 'nope'"):
                lesson.teach(step)

    def test_only_a_drawing_is_kept_as_a_picture(self):
        ns = 'xmlns="http://www.w3.org/2000/svg"'
        self.assertTrue(pl.picture(f"<svg {ns}><rect width='1'/></svg>").endswith("\n"))
        for bad in (f"<svg {ns}><script>x</script></svg>", f"<svg {ns}><rect onclick='x'/></svg>",
                    f"<svg {ns} xmlns:x='http://www.w3.org/1999/xlink'><g x:href='http://a.test'/></svg>",
                    f"<svg {ns}><rect fill='url(http://a.test/x)'/></svg>", f"<svg {ns}><foreignObject/></svg>", "<svg"):
            with self.assertRaises(pl.LessonError):
                pl.picture(bad)


class TestComingBack(Case):
    """A new session knows only what `status` prints, so that has to be enough."""

    def test_it_carries_the_tutors_notes_the_words_and_the_next_move(self):
        lesson = self.lesson(self.root, SAY, STOP)
        pl.put(lesson.folder / "notes" / "tutor.md", "Thinks cover stacks.\n")
        text = pl.summary(lesson)
        for part in ("Thinks cover stacks.", SAY["text"], "NEXT: run `wait`", "do not ask it again"):
            self.assertIn(part, text)
        lesson.reply("s1", "you lose it")
        self.assertIn("the learner's last reply has had no response yet", pl.summary(lesson))

    def test_the_list_shows_unfinished_lessons_newest_first_and_survives_a_bad_one(self):
        with mock.patch.object(pl, "datetime") as clock:
            clock.fromisoformat = pl.datetime.fromisoformat
            for n, name in enumerate(("old", "new", "done")):
                clock.now.return_value.astimezone.return_value.isoformat.return_value = f"2027-01-0{n + 1}T10:00:00-05:00"
                self.lesson(self.root, SAY, name=name).close()
        done = self.lesson(self.root, name="done")
        done.add({"type": "end"})
        bad = self.root / "lessons" / "x" / "bad" / "notes"
        bad.mkdir(parents=True)
        (bad / "lesson.jsonl").write_text("nonsense\n")
        found, broken = pl.all_lessons(self.root)
        self.assertEqual([x.folder.name for x in found if not x.finished], ["new", "old"])
        self.assertEqual(len(broken), 1)

    def test_the_original_session_is_offered_only_where_it_lives(self):
        lesson = self.lesson(self.root)
        lesson.add({"type": "session", "id": "abc-123", "machine": "g14"})
        with mock.patch.object(pl, "machine", return_value="g14"):
            self.assertEqual(pl.reopen_command(lesson), "claude --resume abc-123")
        with mock.patch.object(pl, "machine", return_value="work-mac"):
            self.assertIsNone(pl.reopen_command(lesson))

    def test_the_log_reads_as_markdown_and_shows_stray_html(self):
        lesson = self.lesson(self.root, SAY, {"type": "working", "title": "Odds", "lines": [["50%", "a|b"]],
                                              "result": ["25%", "both miss"]}, STOP)
        lesson.reply("s1", "a <b>\nb")
        text = pl.log_markdown(lesson)
        for part in ("> a &lt;b>\n> b", "| 50% | a\\|b |", "**What happens if you move?**", "Not finished yet"):
            self.assertIn(part, text)


class TestTwoMachines(Case):
    def setUp(self):
        super().setUp()
        self.linux, self.mac = two_machines(self.root)

    def open_on(self, data, name):
        lesson = self.lesson(data)
        lesson.add({"type": "session", "id": f"on-{name}", "machine": name})
        return lesson

    def test_started_on_one_and_finished_on_the_other(self):
        here = self.open_on(self.linux, "g14")
        here.teach(SAY), here.teach(STOP)
        self.server(here, self.linux).sync()
        here.close()
        pl.primer_sync.sync(self.mac)
        there = self.lesson(self.mac)
        self.assertEqual(there.events, here.events)
        there.reply("s1", "you lose it")
        self.server(there, self.mac).sync()
        pl.primer_sync.sync(self.linux)
        self.assertEqual(self.lesson(self.linux).reply_to("s1")["text"], "you lose it")

    def both_carry_on(self):
        here = self.open_on(self.linux, "g14")
        here.teach(SAY), here.teach(STOP)
        first = self.server(here, self.linux)
        first.sync()
        pl.primer_sync.sync(self.mac)
        there = self.open_on(self.mac, "Work Mac")
        there.reply("s1", "said on the mac")
        second = self.server(there, self.mac)
        second.sync()
        here.reply("s1", "said on linux")
        first.sync()
        return here, first, there, second

    def test_carried_on_in_both_places_keeps_both(self):
        here, first, there, _ = self.both_carry_on()
        self.assertIn("BOTH KEPT", first.saved["text"])
        self.assertEqual(first.gone, "")
        found, broken = pl.all_lessons(self.linux)
        self.assertEqual(broken, [])
        self.assertEqual({x.folder.name: x.reply_to("s1")["text"] for x in found},
                         {"2027-01-05-coriolis": "said on linux",
                          "2027-01-05-coriolis--from-work-mac": "said on the mac"})
        # Git replaced files while the lesson was open. It must still be ours to write.
        here.teach({"type": "say", "text": "after the merge"})
        self.assertIn("after the merge", here.path.read_text())
        self.assertEqual(git(self.linux, "status", "--porcelain", "--", "learner").stdout, "")

    def test_the_other_open_page_is_told_and_its_words_survive(self):
        _, _, there, second = self.both_carry_on()
        page = pl.queue.Queue()
        second.pages.append(page)
        second.sync()
        self.assertIn("carried on from another machine", second.gone)
        self.assertIn("another machine", json.loads(page.get_nowait())["gone"])
        texts = {x.reply_to("s1")["text"] for x in pl.all_lessons(self.mac)[0]}
        self.assertEqual(texts, {"said on linux", "said on the mac"})

    def test_a_page_left_open_picks_up_what_was_done_elsewhere(self):
        here = self.open_on(self.linux, "g14")
        here.teach(SAY), here.teach(STOP)
        first = self.server(here, self.linux)
        first.sync()
        pl.primer_sync.sync(self.mac)
        there = self.lesson(self.mac)
        there.reply("s1", "from the mac")
        self.server(there, self.mac).sync()
        first.sync()
        self.assertEqual(first.gone, "")
        self.assertEqual(here.reply_to("s1")["text"], "from the mac")
        here.teach(SAY)
        with self.assertRaisesRegex(pl.LessonError, "already open"):
            pl.Lesson(here.folder, write=True)

    def test_offline_says_so_and_syncs_later(self):
        here = self.lesson(self.linux, SAY)
        server = self.server(here, self.linux)
        remote = self.root / "remote.git"
        remote.rename(self.root / "away")
        server.sync()
        self.assertFalse(server.saved["ok"])
        self.assertIn("not synced", server.saved["text"])
        self.assertTrue(server.dirty)
        (self.root / "away").rename(remote)
        server.sync()
        self.assertEqual(server.saved["text"], "Saved and synced")


class TestStarting(Case):
    def test_the_page_starts_without_looking_up_this_machines_name(self):
        with mock.patch("socket.getfqdn", side_effect=AssertionError("slow on macOS")):
            self.server(self.lesson(self.root))


class TestRunning(Case):
    """The real program over real HTTP, killed the way a dead battery kills it."""

    def setUp(self):
        super().setUp()
        self.data = make_repo(self.root)
        self.env = {**os.environ, "XDG_CACHE_HOME": str(self.root / "xdg")}

    def tool(self, *args, text=None, session="sess-1"):
        return subprocess.run([sys.executable, str(TOOL), "--data-dir", str(self.data), "--session", session, *args],
                              capture_output=True, text=True, env=self.env, input=text)

    def serve(self, *args, session="sess-1"):
        proc = subprocess.Popen([sys.executable, str(TOOL), "--data-dir", str(self.data), "--session", session,
                                 "serve", *args], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=self.env)
        def stop():
            proc.kill()
            errors = proc.communicate()[1]
            self.assertEqual(errors, "", "the server hit an error while answering a request")
        self.addCleanup(stop)
        self.host, _, self.token = proc.stdout.readline().removeprefix("page: http://").strip().partition("/#")
        self.folder = proc.stdout.readline().removeprefix("lesson: ").strip()
        return proc

    def ask(self, path, body=None, **headers):
        c = http.client.HTTPConnection(self.host, timeout=10)
        c.request("POST" if body is not None else "GET", path, json.dumps(body) if body is not None else None,
                  {"x-primer-token": self.token, **headers})
        got = c.getresponse()
        out = got.status, got.read().decode()
        c.close()
        return out

    def begin(self, **kw):
        return self.serve("--domain", "RPG", "--title", "Coriolis: combat!", **kw)

    def test_killed_mid_question_and_picked_up_by_another_session(self):
        proc = self.begin()
        self.assertTrue(self.folder.endswith("-coriolis-combat"))
        self.tool("notes", "-", text="Next: initiative.\n")
        self.assertEqual(self.tool("send", json.dumps([SAY, STOP]), "--timeout", "0").returncode, pl.STILL_WAITING)
        self.ask("/draft", {"id": "s1", "text": "you lose the cov"})
        os.kill(proc.pid, signal.SIGKILL)
        proc.wait()
        self.assertIn("The lesson is saved", self.tool("wait").stderr)

        listed = self.tool("list", session="sess-2").stdout
        self.assertIn("Coriolis: combat!", listed)
        self.assertIn("claude --resume sess-1", listed)
        self.serve("--lesson", self.folder, session="sess-2")
        status = self.tool("status", session="sess-2").stdout
        self.assertIn("Next: initiative.", status)
        self.assertIn("run `wait`", status)
        self.assertEqual(json.loads(self.ask("/draft?id=s1")[1])["text"], "you lose the cov")
        heard = {}
        waiting = threading.Thread(target=lambda: heard.update(r=self.tool("wait", session="sess-2")))
        waiting.start()
        time.sleep(0.3)
        self.assertEqual(self.ask("/reply", {"id": "s1", "text": "you lose the cover"})[0], 200)
        waiting.join()
        self.assertEqual(heard["r"].stdout, "LEARNER: you lose the cover\n")

    def test_a_restart_keeps_the_address_so_an_open_tab_finds_it(self):
        proc = self.begin()
        was = self.host, self.token
        proc.terminate()
        proc.wait()
        self.serve("--lesson", self.folder, session="sess-2")
        self.assertEqual((self.host, self.token), was)
        self.assertEqual((self.root / "xdg/primer/address.json").stat().st_mode & 0o777, 0o600)
        self.serve(session="sess-3")                 # the usual address is busy
        self.assertNotEqual(self.host, was[0])
        self.assertNotEqual(self.token, was[1])

    def test_a_damaged_address_is_replaced(self):
        kept = self.root / "xdg/primer/address.json"
        kept.parent.mkdir(parents=True)
        for bad in ("{", "[]", '{"port": 80, "token": "x"}'):
            kept.write_text(bad)
            proc = self.serve()
            self.assertEqual(self.ask("/front")[0], 200)
            proc.terminate()
            proc.wait()
            self.assertEqual(json.loads(kept.read_text())["token"], self.token)

    def test_how_sure_they_were_reaches_the_tutor_and_the_record(self):
        self.begin()
        self.tool("send", json.dumps(STOP), "--timeout", "0")
        self.assertEqual(self.ask("/reply", {"id": "s1", "text": "x", "sure": "very"})[0], 400)
        self.assertEqual(self.ask("/reply", {"id": "s1", "text": "you lose it", "sure": "guessing"})[0], 200)
        self.assertEqual(self.tool("wait").stdout, "LEARNER: you lose it\nLEARNER said that was a guess\n")
        self.assertIn("that was a guess", self.tool("status").stdout)
        self.tool("send", json.dumps({**STOP, "id": "s2"}), "--timeout", "0")
        self.ask("/reply", {"id": "s2", "text": "yes"})
        self.assertEqual(self.tool("wait").stdout, "LEARNER: yes\n")

    def test_the_page_is_told_whether_anyone_is_listening(self):
        server = self.server(self.lesson(self.root, STOP))
        told = queue.Queue()
        with server.changed:
            server.pages.append(told)
            self.assertFalse(server.start_over()["listening"])
            server.listener(+1), server.listener(+1), server.listener(-1)
            self.assertTrue(server.start_over()["listening"])
            server.listener(-1)
        self.assertEqual([json.loads(told.get_nowait())["yes"] for _ in range(told.qsize())], [True, False])

    def test_stopping_the_page_commits_the_lesson(self):
        proc = self.begin()
        self.tool("send", json.dumps(SAY))
        proc.terminate()
        proc.wait(timeout=20)
        self.assertNotIn('"end"', (Path(self.folder) / "notes/lesson.jsonl").read_text())
        files = git(self.data, "ls-tree", "-r", "--name-only", "HEAD").stdout
        self.assertIn("notes/lesson.jsonl", files)
        self.assertIn("notes/log.md", files)
        self.assertNotIn(".tmp", files)
        self.assertEqual(git(self.data, "status", "--porcelain").stdout, "")

    def test_two_sessions_teach_two_lessons_at_once(self):
        self.begin()
        self.serve("--domain", "bass", "--title", "Intervals", session="sess-2")
        self.tool("send", json.dumps({"type": "say", "text": "A fifth is seven semitones."}), session="sess-2")
        self.assertNotIn("semitones", self.tool("status").stdout)
        self.assertIn("semitones", self.tool("status", session="sess-2").stdout)

    def test_it_finishes_only_with_an_article(self):
        self.begin()
        self.tool("send", json.dumps(SAY))
        self.assertIn("write the article first", self.tool("finish").stdout)
        (Path(self.folder) / "README.md").write_text("# Coriolis combat\n\nText.\n")
        self.assertIn("## Sources", self.tool("finish").stdout)
        self.assertNotIn("no unfinished", self.tool("list").stdout)
        (Path(self.folder) / "README.md").write_text("# Coriolis combat\n\nText.\n\n## Sources\n\n- The book\n")
        self.ask("/"), self.tool("status")      # looking at a lesson never ends it
        self.assertNotIn("no unfinished", self.tool("list").stdout)
        self.assertEqual(self.tool("finish").returncode, 0)
        self.assertIn("no unfinished lessons", self.tool("list").stdout)
        self.assertIn("this lesson is finished", self.tool("send", json.dumps(SAY)).stderr)

    def test_a_slip_in_a_list_shows_none_of_it(self):
        self.begin()
        self.assertIn("one of", self.tool("send", json.dumps([SAY, {"type": "nope"}])).stderr)
        self.assertNotIn(SAY["text"], self.tool("status").stdout)

    def later(self, *args, **kw):
        """Run a command that waits, and give back a way to collect what it printed."""
        got = {}
        t = threading.Thread(target=lambda: got.update(r=self.tool(*args, **kw)))
        t.start()
        time.sleep(0.4)
        return lambda: (t.join(20), got["r"])[1]

    def test_a_new_lesson_picked_on_the_front_page(self):
        self.serve()
        front = json.loads(self.ask("/front")[1])
        self.assertEqual((front["unfinished"], front["articles"], front["due"]), ([], [], 0))
        heard = self.later("wait")
        self.assertEqual(self.ask("/pick", {"kind": "new", "text": "zone control"})[0], 200)
        self.assertIn("something new: zone control", heard().stdout)
        self.assertIn("Use `open`", self.tool("send", json.dumps(SAY)).stderr)
        self.assertEqual(self.tool("open", "--domain", "rpg", "--title", "Zone control").returncode, 0)
        self.assertEqual(self.tool("send", json.dumps(SAY)).returncode, 0)
        self.assertIn(SAY["text"], self.tool("status").stdout)
        self.assertTrue(json.loads(self.ask("/front")[1])["unfinished"][0]["here"])

    def test_changing_to_another_unfinished_lesson_mid_question(self):
        self.begin()
        first = self.folder
        self.tool("send", json.dumps(STOP), "--timeout", "0")
        self.assertEqual(self.tool("open", "--domain", "bass", "--title", "Intervals").returncode, 0)
        self.tool("send", json.dumps({**STOP, "prompt": "How far is A to E?"}), "--timeout", "0")
        heard = self.later("wait")
        self.assertEqual(self.ask("/pick", {"kind": "lesson", "folder": first})[0], 200)
        self.assertIn(f"--lesson {first}", heard().stdout)
        self.tool("open", "--lesson", first)
        self.assertIn("What happens if you move?", self.tool("status").stdout)
        self.assertEqual(self.tool("list").stdout.count("waiting for the learner"), 2)
        self.assertEqual(self.ask("/pick", {"kind": "lesson", "folder": "/etc"})[0], 409)

    def test_what_is_said_while_no_session_listens_is_handed_over_later(self):
        self.begin()
        self.tool("send", json.dumps(STOP), "--timeout", "0")
        gone = subprocess.Popen([sys.executable, str(TOOL), "--data-dir", str(self.data), "--session", "sess-1", "wait"],
                                env=self.env, stdout=subprocess.PIPE)
        time.sleep(0.5)
        gone.kill()
        gone.communicate()
        time.sleep(1.5)
        self.ask("/reply", {"id": "s1", "text": "you lose it"})
        self.ask("/pick", {"kind": "review"})
        got = self.tool("wait").stdout
        self.assertIn("LEARNER: you lose it", got)
        self.assertIn("due for review", got)
        self.assertNotIn("PICKED", self.tool("wait", "--timeout", "0").stdout)

    def test_the_shelf_holds_finished_work_and_opens_nothing_else(self):
        old = self.data / "lessons" / "docker"
        old.mkdir(parents=True)
        (old / "2026-01-02-layers.md").write_text("# Image layers\n\nText.\n")
        (old / "2026-01-03-half.STATE.md").write_text("# Half done\n")
        (self.data / "learner").mkdir(exist_ok=True)
        (self.data / "learner" / "review-queue.md").write_text(
            "- due:2026-01-01 | int:1 | ef:2.50 | reps:0 | docker | Q:: q | A:: the answer\n")
        self.begin()
        (Path(self.folder) / "README.md").write_text("# Not finished\n")
        status, raw = self.ask("/front")
        front = json.loads(raw)
        self.assertEqual([a["title"] for a in front["articles"]], ["Image layers"])
        self.assertEqual(front["due"], 1)
        self.assertNotIn("the answer", raw)
        self.assertIn("Text.", self.ask("/article?path=" + front["articles"][0]["path"])[1])
        for path in ("learner/review-queue.md", "../../etc/passwd", "/etc/passwd"):
            self.assertEqual(self.ask("/article?path=" + path)[0], 404, path)

    def test_a_review_needs_no_article_and_a_finished_lesson_stays_finished(self):
        self.serve()
        self.tool("open", "--domain", "review", "--title", "Review")
        folder = self.tool("list").stdout.split("folder: ")[1].splitlines()[0]
        self.tool("send", json.dumps(SAY))
        self.assertEqual(self.tool("finish").returncode, 0)
        self.assertIn("finished", self.tool("open", "--lesson", folder).stderr)
        self.assertEqual(json.loads(self.ask("/front")[1])["articles"], [])

    def test_a_figures_picture_numbers_and_grade_are_kept(self):
        self.begin()
        self.assertIn("4 dice: First roll 52%, Try again 77%", self.tool("send", json.dumps(ODDS)).stdout)
        self.tool("send", json.dumps(STOP), "--timeout", "0")
        art = Path(self.folder) / "figures"
        self.assertTrue((art / "odds.csv").read_text().startswith("Dice,First roll %,Try again %\n1,16.67,30.56\n"))
        svg = '<svg xmlns="http://www.w3.org/2000/svg"/>'
        self.assertEqual(self.ask("/still", {"id": "../../x", "svg": svg})[0], 409)
        self.assertEqual(self.ask("/still", {"id": "odds", "svg": svg})[0], 200)
        self.assertEqual((art / "odds.svg").read_text(), svg + "\n")
        self.assertEqual(self.ask("/grade", {"id": "odds", "helped": False})[0], 200)
        self.assertIn("waiting for the learner at 's1'", self.tool("status").stdout)     # a grade is not a reply
        heard = self.later("wait")
        self.ask("/reply", {"id": "s1", "text": "hm"})
        self.assertEqual(heard().stdout, "LEARNER marked figure 'odds' not helpful\nLEARNER: hm\n")

    def test_the_chosen_look_is_there_from_the_first_moment(self):
        self.begin()
        self.assertIn('data-look="night"', self.ask("/")[1][:200])
        self.ask("/look", {"look": "day"})
        self.assertIn('data-look="day"', self.ask("/")[1][:200])
        self.ask("/look", {"look": "<script>"})
        self.assertIn('data-look="day"', self.ask("/")[1][:200])

    def test_a_custom_figure_arrives_while_the_learner_is_thinking(self):
        self.begin()
        self.tool("send", json.dumps(STOP), "--timeout", "0")
        custom = {"type": "figure", "id": "gears", "title": "Gears", "draw": {"kind": "custom", "says": "Two gears", "data": {"a": 1}}}
        self.assertIn("write its code first", self.tool("send", json.dumps(custom)).stderr)
        art = Path(self.folder) / "figures"
        art.mkdir()
        (art / "gears.js").write_text("Primer.figure(() => null) // </script>")
        self.assertIn("UNTRIED", self.tool("try", "gears").stdout)
        self.assertIn("still at 's1'", self.tool("send", json.dumps(custom)).stdout)
        self.assertIn("is stopped at 's1'", self.tool("send", json.dumps(ODDS)).stderr)
        again = {**custom, "id": "gears-2", "like": "gears", "draw": {"data": {"a": 2}}}
        self.assertIn("is stopped", self.tool("send", json.dumps(again)).stderr)         # only a finished custom figure may cut in

    def test_a_custom_figure_is_served_alone_and_sealed(self):
        self.begin()
        art = Path(self.folder) / "figures"
        art.mkdir()
        (art / "gears.js").write_text("Primer.figure(() => 'my code </script>')")
        (self.data / "learner").mkdir(exist_ok=True)
        (self.data / "learner" / "secret.js").write_text("secret")
        c = http.client.HTTPConnection(self.host, timeout=10)
        c.request("GET", f"/events?t={self.token}")
        begun = json.loads(c.getresponse().readline().decode().removeprefix("data: "))
        c.close()
        path = begun["frames"].split("/", 3)[3]
        there = f"f1.localhost:{self.host.split(':')[1]}"

        def frame(path, host=there):
            c = http.client.HTTPConnection(self.host, timeout=10)
            c.request("GET", path, headers={"host": host})
            got = c.getresponse()
            out = got.status, got.getheader("content-security-policy"), got.read().decode()
            c.close()
            return out
        status, policy, body = frame(f"/{path}/{begun['rel']}/gears")
        self.assertEqual(status, 200)
        for rule in ("default-src 'none'", "sandbox allow-scripts", f"frame-ancestors http://{self.host}"):
            self.assertIn(rule, policy)
        self.assertNotIn("connect-src", policy)
        self.assertIn("my code <\\/script>", body)
        self.assertNotIn(self.token, body)
        for bad in ("/", "/front", f"/frame/wrong/{begun['rel']}/gears", f"/{path}/{begun['rel']}/nope",
                    f"/{path}/learner/../learner/secret", f"/{path}/{begun['rel']}/..%2f..%2f..%2f..%2flearner%2fsecret"):
            self.assertEqual(frame(bad)[0], 404, bad)
        self.assertEqual(frame(f"/{path}/{begun['rel']}/gears", self.host)[0], 403)

    def test_keeping_using_and_offering_a_custom_figure(self):
        self.begin()
        art = Path(self.folder) / "figures"
        art.mkdir()
        (art / "gears.js").write_text("// two gears\n")
        self.tool("send", json.dumps({"type": "figure", "id": "gears", "title": "Gears",
                                      "draw": {"kind": "custom", "says": "Two gears", "data": {"teeth": [24, 12]}}}))
        keep = ("keep", "gears", "--name", "Gear ratio", "--about", "How fast each turns")
        self.assertIn("picture has not been drawn", self.tool(*keep).stderr)
        (art / "gears.svg").write_text("<svg/>")
        self.assertIn("gear-ratio", self.tool(*keep).stdout)
        self.assertIn("How fast each turns", self.tool("library").stdout)
        self.assertEqual(self.tool("use", "gear-ratio", "--as", "gears-2").returncode, 0)
        self.assertEqual((art / "gears-2.js").read_text(), "// two gears\n")
        self.assertIn("nothing in it looks personal", self.tool("offer", "gear-ratio").stdout)
        about = self.data / "figures" / "gear-ratio" / "about.json"
        about.write_text(about.read_text().replace("How fast", "me@example.com asked how fast"))
        got = self.tool("offer", "gear-ratio")
        self.assertEqual(got.returncode, 1)
        self.assertIn("LOOKS PERSONAL, take it out first: about.json: me@example.com", got.stdout)

    def test_only_our_page_may_reply(self):
        self.begin()
        self.tool("send", json.dumps(STOP), "--timeout", "0")
        body = {"id": "s1", "text": "x"}
        for bad in ({"x-primer-token": "wrong"}, {"origin": "http://evil.test"}, {"host": "evil.test"}):
            self.assertEqual(self.ask("/reply", body, **bad)[0], 403, bad)
        self.assertEqual(self.ask("/events?t=wrong")[0], 403)
        self.assertEqual(self.ask("/front", **{"x-primer-token": "wrong"})[0], 403)
        self.assertEqual(self.ask("/pick", {"kind": "review"}, origin="http://evil.test")[0], 403)
        self.assertNotIn("LEARNER (", self.tool("status").stdout)
        kept = next((self.root / "xdg/primer/serving").iterdir())
        self.assertEqual(kept.stat().st_mode & 0o777, 0o600)

    def test_a_lesson_outside_the_data_folder_is_refused(self):
        got = self.tool("serve", "--lesson", str(self.root / "elsewhere"))
        self.assertIn("a lesson lives under", got.stderr)


if __name__ == "__main__":
    unittest.main()
