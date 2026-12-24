#!/usr/bin/env python3
"""Teach a lesson through a local browser page, and never lose one.

The page attaches to the Claude Code session the learner already runs: the session calls these
commands, the page draws what they say, and `send` hands back what the learner answered.

    serve  --lesson PATH [--title T] [--open]   run the page (start in the background)
    send   [JSON | -]                           one event, or a list of them; ends by waiting
                                                for the answer when the last one is an `ask`
    wait                                        go on waiting for the open question
    status [--lesson PATH]                      where the lesson stands, for picking it back up
    export --lesson PATH [--open]               write the page that reads back without a session
    schema                                      the events and figure specs, for the model

**The journal is the lesson.** Every beat is appended to `<slug>.lesson.jsonl` and flushed to
disk before anyone is shown it, and an answer is on disk before the learner is told it arrived.
Nothing is held only in memory, so a closed laptop, a killed session or a crashed bridge loses at
most what had not yet happened. Both the live page and the exported one are drawn from it.

**The learner can leave with everything.** Beside the journal, and kept current at every beat, is
`<slug>.transcript.md` with each figure as a plain SVG and its numbers as a table (and a CSV) in
`<slug>.figures/`. Those are ordinary files: they read on GitHub, in an editor, or on paper, with
primer gone.

Python 3.11+, stdlib only. Linux and macOS (it takes a POSIX file lock).
"""
from __future__ import annotations

import argparse
import csv
import fcntl
import io
import json
import os
import queue
import re
import secrets
import sys
import threading
import time
import urllib.error
import urllib.request
import webbrowser
import xml.etree.ElementTree as ET
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

VERSION = 1
SUFFIX = ".lesson.jsonl"
DIST = Path(__file__).resolve().parent.parent / "frontend" / "dist"
RUNTIME = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "primer" / "present.json"
PORT = 8791           # preferred, so an unsent draft kept by the browser is found again
WAIT_SECONDS = 540    # under Claude Code's ten-minute ceiling for one command
MAX_BODY = 200_000
MAX_PICTURE = 2_000_000
STILL_WAITING = 75    # EX_TEMPFAIL: not an error, ask again


class LessonError(Exception):
    """Something the caller can fix. The message says how."""


# --- what an event may contain ---------------------------------------------------------------

def _text(v: Any) -> bool:
    return isinstance(v, str) and 0 < len(v.strip()) and len(v) <= 8000


def _num(lo: float, hi: float):
    return lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and lo <= v <= hi


def _whole(lo: int, hi: int):
    return lambda v: isinstance(v, int) and not isinstance(v, bool) and lo <= v <= hi


def _list(item, lo: int = 1, hi: int = 40):
    return lambda v: isinstance(v, list) and lo <= len(v) <= hi and all(item(i) for i in v)


def _pair(v: Any) -> bool:
    return isinstance(v, list) and len(v) == 2 and all(_text(i) for i in v)


def _mark(v: Any) -> bool:
    return (isinstance(v, dict) and set(v) == {"string", "fret", "label"} and _text(v["label"])
            and _whole(0, 7)(v["string"]) and _whole(0, 24)(v["fret"]))


def _flag(v: Any) -> bool:
    return isinstance(v, bool)


#: type -> (required, optional, held). `held` is the part that gives the answer away: a blanked
#: figure must carry it apart from the spec, and it leaves this process only at the reveal.
FIGURES: dict[str, tuple[dict, dict, dict]] = {
    "fretboard": ({"strings": _list(_text, 1, 8), "tuning": _list(_whole(0, 100), 1, 8),
                   "frets": _whole(1, 24), "marks": _list(_mark)},
                  {"slide": _flag}, {"answer": _list(_mark)}),
    "advantage": ({"known": _text, "asked": _text, "knownPct": _num(0, 100)},
                  {"explore": _flag}, {"askedPct": _num(0, 100)}),
    "isostasy": ({"block": _text, "fluid": _text, "thickness": _num(1, 200),
                  "height": _num(0, 20), "maxHeight": _num(1, 20), "depthRange": _num(1, 200)},
                 {"explore": _flag}, {"ratio": _num(0, 50)}),
}
EVENTS: dict[str, tuple[dict, dict]] = {
    "say": ({"text": _text}, {}),
    "working": ({"title": _text, "lines": _list(_pair, 1, 12), "result": _pair}, {}),
    "show_figure": ({"spec": lambda v: isinstance(v, dict), "note": _text},
                    {"blank": _flag, "held": lambda v: isinstance(v, dict)}),
    "ask": ({"id": _text, "kind": lambda v: v in ("predict", "explain", "recall"), "prompt": _text},
            {"figure": _text}),
    "reveal": ({"figure": _text}, {}),
    "recap": ({"items": _list(_text, 1, 8)}, {}),
}
ID = re.compile(r"[A-Za-z][A-Za-z0-9_-]{0,63}")


def _fields(got: dict, required: dict, optional: dict, what: str) -> None:
    problems = [f"'{k}' is missing" for k in required if k not in got]
    for key, value in got.items():
        rule = required.get(key) or optional.get(key)
        if rule is None:
            allowed = ", ".join([*required, *optional])
            problems.append(f"'{key}' is not a field (allowed: {allowed})")
        elif not rule(value):
            problems.append(f"'{key}' has a value that does not fit: {json.dumps(value)[:80]}")
    if problems:
        raise LessonError(f"{what}: " + "; ".join(problems))


def check_figure(event: dict[str, Any]) -> None:
    spec, held, blank = event["spec"], event.get("held", {}), event.get("blank", False)
    kind = spec.get("type")
    if kind not in FIGURES:
        raise LessonError(f"unknown figure type {kind!r} (have: {', '.join(FIGURES)})")
    required, optional, answer = FIGURES[kind]
    base = {"type": _text, "id": lambda v: isinstance(v, str) and ID.fullmatch(v), "title": _text}
    what = f"figure '{spec.get('id')}'"
    if blank:
        early = [k for k in answer if k in spec]
        if early:
            raise LessonError(f"{what}: it is blank, but {early} gives the answer away. "
                              f"Move it from 'spec' to 'held'")
        if not held:
            raise LessonError(f"{what}: it is blank, so 'held' must carry the answer "
                              f"({', '.join(answer)})")
        _fields(held, {}, answer, f"{what} held")
    elif held:
        raise LessonError(f"{what}: 'held' is only for a blank figure")
    _fields(spec, base | required, optional | ({} if blank else answer), what)
    if kind == "fretboard":
        if len(spec["strings"]) != len(spec["tuning"]):
            raise LessonError(f"{what}: 'strings' and 'tuning' must be the same length")
        for m in [*spec["marks"], *held.get("answer", []), *spec.get("answer", [])]:
            if m["string"] >= len(spec["strings"]) or m["fret"] > spec["frets"]:
                raise LessonError(f"{what}: mark {m['label']!r} is off the neck")


# --- the journal -----------------------------------------------------------------------------

class Lesson:
    """An append-only journal and the few facts derived from it."""

    def __init__(self, path: Path, title: str = "", write: bool = True) -> None:
        self.path = path
        self.events: list[dict[str, Any]] = []
        self.file = None
        if not write and not path.exists():
            raise LessonError(f"no lesson at {path}")
        if write:
            path.parent.mkdir(parents=True, exist_ok=True)
            self.file = open(path, "a+b")
            try:
                fcntl.flock(self.file, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                self.file.close()
                raise LessonError(f"{path.name} is already open in another session") from None
        self._load()
        if write and not self.events:
            self._write({"type": "lesson", "v": VERSION, "title": title or slug(path)})

    def _load(self) -> None:
        raw = self.path.read_bytes()
        whole = raw[:raw.rfind(b"\n") + 1]
        for n, line in enumerate(whole.splitlines(), 1):
            if not line.strip():
                continue
            try:
                self.events.append(json.loads(line))
            except ValueError:
                raise LessonError(f"{self.path.name} line {n} is not readable JSON. Fix or remove "
                                  f"that line; the rest of the lesson is intact") from None
        if self.events and self.events[0].get("v", 0) > VERSION:
            raise LessonError("this lesson was written by a newer primer: run /primer update")
        # A line with no newline is a write the machine died in the middle of. It was never
        # shown to anyone, so dropping it returns the lesson to the last thing that happened.
        if len(whole) != len(raw) and self.file:
            self.file.truncate(len(whole))
            os.fsync(self.file.fileno())

    def _write(self, event: dict[str, Any]) -> None:
        event = {**event, "at": datetime.now().astimezone().isoformat(timespec="seconds")}
        self.file.write(json.dumps(event, ensure_ascii=False, separators=(",", ":")).encode() + b"\n")
        self.file.flush()
        os.fsync(self.file.fileno())
        self.events.append(event)

    def close(self) -> None:
        if self.file:
            self.file.close()

    @property
    def title(self) -> str:
        return self.events[0]["title"]

    def answer_to(self, ask: str) -> dict[str, Any] | None:
        return next((e for e in self.events if e["type"] == "answer" and e["id"] == ask), None)

    @property
    def open_ask(self) -> dict[str, Any] | None:
        return next((e for e in self.events if e["type"] == "ask" and not self.answer_to(e["id"])), None)

    def figure(self, fid: str) -> dict[str, Any] | None:
        return next((e for e in self.events if e["type"] == "show_figure" and e["spec"]["id"] == fid), None)

    def revealed(self, fid: str) -> bool:
        return any(e["type"] == "reveal" and e["figure"] == fid for e in self.events)

    def add(self, event: Any) -> dict[str, Any]:
        """Check one tutor event against its rules and the lesson so far, then record it."""
        if not isinstance(event, dict) or event.get("type") not in EVENTS:
            raise LessonError(f"an event needs a 'type', one of: {', '.join(EVENTS)}")
        kind = event["type"]
        required, optional = EVENTS[kind]
        _fields({k: v for k, v in event.items() if k != "type"}, required, optional, kind)
        if self.open_ask:
            raise LessonError(f"question '{self.open_ask['id']}' is still open. Run `wait` and "
                              f"respond to the answer before sending more")
        if kind == "show_figure":
            check_figure(event)
            if self.figure(event["spec"]["id"]):
                raise LessonError(f"figure id '{event['spec']['id']}' is already used in this lesson")
        elif kind == "reveal":
            shown = self.figure(event["figure"])
            if not shown or not shown.get("blank") or self.revealed(event["figure"]):
                raise LessonError(f"'{event['figure']}' is not a blank figure waiting for its reveal")
        elif kind == "ask":
            if any(e["type"] == "ask" and e["id"] == event["id"] for e in self.events):
                raise LessonError(f"question id '{event['id']}' is already used in this lesson")
            if "figure" in event and not self.figure(event["figure"]):
                raise LessonError(f"question points at figure '{event['figure']}', which is not shown")
            if event["kind"] == "predict":
                shown = self.figure(event.get("figure", ""))
                if not shown or not shown.get("blank") or self.revealed(event["figure"]):
                    raise LessonError("a 'predict' question needs a 'figure' that is still blank")
        self._write(event)
        return self.events[-1]

    def answer(self, ask: str, text: str, guess: Any = None) -> dict[str, Any]:
        if not self.open_ask or self.open_ask["id"] != ask:
            raise LessonError("that question is not open")
        if not _text(text):
            raise LessonError("the answer is empty or too long")
        self._write({"type": "answer", "id": ask, "text": text.strip(),
                     **({"guess": guess} if guess is not None else {})})
        return self.events[-1]

    def for_page(self, event: dict[str, Any]) -> dict[str, Any]:
        """The event as the browser may see it: no answer before its reveal."""
        if event["type"] == "show_figure":
            # The note says what the figure shows, which for a blank one is the answer.
            return {k: v for k, v in event.items() if k not in ("held", "note")}
        if event["type"] == "reveal":
            return {**event, "held": self.figure(event["figure"])["held"]}
        return event

    def page_events(self) -> list[dict[str, Any]]:
        return [self.for_page(e) for e in self.events]

    def summary(self) -> str:
        """The lesson as text for a session that was not there, answers to blanks included."""
        out = [f"LESSON {self.title}", f"file: {self.path}", ""]
        for e in self.events[1:]:
            k = e["type"]
            out.append({
                "say": lambda: f"tutor: {e['text']}",
                "working": lambda: f"tutor (sum) {e['title']}: " + "; ".join(
                    " ".join(p) for p in [*e["lines"], e["result"]]),
                "show_figure": lambda: f"figure '{e['spec']['id']}': {json.dumps(e['spec'], ensure_ascii=False)}"
                    + f"\n  note: {e.get('note', '')}"
                    + (f"\n  held back: {json.dumps(e['held'], ensure_ascii=False)}" if e.get("held") else ""),
                "ask": lambda: f"question '{e['id']}' ({e['kind']}): {e['prompt']}",
                "answer": lambda: f"LEARNER: {e['text']}",
                "reveal": lambda: f"revealed '{e['figure']}'",
                "recap": lambda: "recap: " + " | ".join(e["items"]),
            }.get(k, lambda: f"({k})")())
        last, ask = self.events[-1]["type"], self.open_ask
        out += ["", "NEXT: " + (
            f"question '{ask['id']}' is open. Run `wait`; do not ask it again" if ask else
            "the learner's last answer has had no response yet. Respond to it" if last == "answer" else
            "the lesson has not begun" if last == "lesson" else
            "the recap is done. Export the page and write the artifact" if last == "recap" else
            "carry on from the last line above; the learner has seen everything listed")]
        return "\n".join(out)


def slug(path: Path) -> str:
    return path.name.removesuffix(SUFFIX)


def lesson_path(value: str) -> Path:
    path = Path(value).expanduser().resolve()
    if not path.name.endswith(SUFFIX):
        raise LessonError(f"a lesson file ends in {SUFFIX} (got {path.name})")
    return path


# --- the written lesson: Markdown, SVG and CSV, for anywhere ---------------------------------

SVG = "{http://www.w3.org/2000/svg}"
DRAWS = {SVG + t for t in ("svg", "g", "defs", "pattern", "clipPath", "path", "rect", "circle", "ellipse",
                           "line", "polyline", "polygon", "text", "tspan")}


def figures_dir(path: Path) -> Path:
    return path.with_name(slug(path) + ".figures")


def transcript_path(path: Path) -> Path:
    return path.with_name(slug(path) + ".transcript.md")


def put(path: Path, text: str) -> None:
    """Replace a file whole, and leave it alone when nothing changed, so git stays quiet."""
    if path.exists() and path.read_text(encoding="utf-8") == text:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(path)


def save_picture(lesson: Lesson, fid: str, svg: str, table: Any) -> None:
    """Keep a figure's still picture. It comes from our own page, and is checked anyway: it is
    about to be committed and opened by other programs."""
    shown = lesson.figure(fid)
    if not shown:
        raise LessonError(f"no figure '{fid}' in this lesson")
    if "<!" in svg:
        raise LessonError("a picture may not carry declarations")
    try:
        root = ET.fromstring(svg)
    except ET.ParseError as bad:
        raise LessonError(f"the picture is not well-formed: {bad}") from None
    for el in root.iter():
        if el.tag not in DRAWS:
            raise LessonError(f"a picture may not contain <{el.tag.rpartition('}')[2]}>")
        for name, value in el.attrib.items():
            if name.lower().startswith("on") or "href" in name.lower() or name == "style" \
                    or re.search(r"url\(\s*[\"']?(?!#)[^#\"')]", value):
                raise LessonError(f"a picture may not carry '{name}={value[:40]}'")
    blank = bool(shown.get("blank")) and not lesson.revealed(fid)
    if root.get("data-state") != ("blank" if blank else "shown"):
        return   # drawn a moment before the reveal landed; the page sends the newer one next
    if table is not None and not (isinstance(table, list) and len(table) <= 500 and all(
            isinstance(row, list) and len(row) <= 20 and all(isinstance(c, str) for c in row) for row in table)):
        raise LessonError("a table is a list of rows of text")
    folder = figures_dir(lesson.path)
    put(folder / f"{fid}.svg", svg + "\n")
    if table:
        out = io.StringIO()
        csv.writer(out, lineterminator="\n").writerows(table)
        put(folder / f"{fid}.csv", out.getvalue())


def plain(text: str) -> str:
    """Lesson text as ordinary Markdown: ties lose their color, and stray HTML stays visible."""
    text = re.sub(r"\[(.+?)\]\((?:root|other|crust|mantle)\)", r"\1", text)
    return text.replace("&", "&amp;").replace("<", "&lt;")


def quoted(text: str) -> str:
    return "\n".join(f"> {line}".rstrip() for line in plain(text).splitlines())


def rows(table: list[list[str]]) -> list[str]:
    cells = [[plain(c).replace("|", "\\|").replace("\n", " ") for c in row] for row in table]
    return ["| " + " | ".join(r) + " |" for r in (cells[0], ["---"] * len(cells[0]), *cells[1:])]


def figure_markdown(lesson: Lesson, event: dict[str, Any]) -> list[str]:
    """A figure for a reader with no primer: the picture, what it shows, and its numbers."""
    fid, title = event["spec"]["id"], plain(event["spec"]["title"])
    hidden = bool(event.get("blank")) and not lesson.revealed(fid)
    folder = figures_dir(lesson.path)
    out = [f"**{title}**", ""]
    if (folder / f"{fid}.svg").exists():
        out += [f"![{re.sub(r'[][]', '', title)}](<{folder.name}/{fid}.svg>)", ""]
    if hidden:
        return out + ["*The answer in this figure had not been revealed yet.*", ""]
    if event.get("note"):
        out += [plain(event["note"]), ""]
    data = folder / f"{fid}.csv"
    if data.exists():
        with open(data, newline="", encoding="utf-8") as f:
            table = list(csv.reader(f))
        out += [*rows(table), ""]
    return out


def transcript(lesson: Lesson) -> str:
    began = lesson.events[0].get("at", "")[:10]
    out = [f"# {plain(lesson.title)}", "", f"*The lesson as it was taught, {began}.*", ""]
    for e in lesson.events[1:]:
        if e["type"] == "say":
            out += [plain(e["text"]), ""]
        elif e["type"] == "working":
            out += [f"**{plain(e['title'])}**", "", *rows([["", ""], *e["lines"], [f"**{e['result'][0]}**", e["result"][1]]]), ""]
        elif e["type"] == "show_figure":
            out += figure_markdown(lesson, e)
        elif e["type"] == "ask":
            out += [f"**Question:** {plain(e['prompt'])}", ""]
        elif e["type"] == "answer":
            out += ["My answer:", "", quoted(e["text"]), ""]
        elif e["type"] == "recap":
            out += ["## What to keep", "", *(f"- {plain(i)}" for i in e["items"]), ""]
    if lesson.events[-1]["type"] != "recap":
        out += ["*Not finished yet.*", ""]
    return "\n".join(out)


def missing_pictures(lesson: Lesson) -> list[str]:
    """Figures whose picture is absent, or was drawn before the reveal."""
    late = []
    for e in lesson.events:
        if e["type"] == "show_figure":
            path = figures_dir(lesson.path) / f"{e['spec']['id']}.svg"
            state = "blank" if e.get("blank") and not lesson.revealed(e["spec"]["id"]) else "shown"
            if not path.exists() or f'data-state="{state}"' not in path.read_text(encoding="utf-8"):
                late.append(e["spec"]["id"])
    return late


# --- the page that reads back on its own -----------------------------------------------------

def embed(value: Any) -> str:
    """JSON that cannot close, or open, the <script> element it is placed in."""
    text = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    for char, code in (("<", "\\u003c"), (">", "\\u003e"), ("&", "\\u0026"),
                       ("\u2028", "\\u2028"), ("\u2029", "\\u2029")):
        text = text.replace(char, code)
    return text


def bundle(name: str) -> str:
    path = DIST / f"{name}.html"
    if not path.exists():
        raise LessonError(f"{path} is missing. It ships with primer: run /primer update")
    return path.read_text(encoding="utf-8")


SLOT = re.compile(r'(<script type="application/json" id="lesson">)\s*null\s*(</script>)')


def export(lesson: Lesson) -> Path:
    """One file, no session, no server, no network: the lesson as it was taught."""
    page = bundle("review")
    html, places = SLOT.subn(lambda m: m[1] + embed(lesson.page_events()) + m[2], page)
    if places != 1:
        raise LessonError("the review page has no place for the lesson: rebuild the frontend")
    out = lesson.path.with_name(slug(lesson.path) + ".view.html")
    tmp = out.with_suffix(".tmp")
    tmp.write_text(html, encoding="utf-8")
    tmp.replace(out)
    return out


# --- the bridge ------------------------------------------------------------------------------

class Bridge(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, lesson: Lesson, port: int) -> None:
        self.lesson, self.changed, self.pages = lesson, threading.Condition(), []
        self.token, self.page = secrets.token_urlsafe(24), bundle("live").encode()
        try:
            super().__init__(("127.0.0.1", port), Handler)
        except OSError:
            super().__init__(("127.0.0.1", 0), Handler)
        self.host = f"127.0.0.1:{self.server_address[1]}"

    def tell(self, event: dict[str, Any]) -> None:
        """Call with `changed` held, after the event is on disk."""
        line = json.dumps(self.lesson.for_page(event), ensure_ascii=False)
        for page in self.pages:
            page.put(line)
        self.changed.notify_all()
        self.write_up()

    def write_up(self) -> None:
        """Keep the Markdown current. The journal is already safe, so a failure here only waits."""
        try:
            put(transcript_path(self.lesson.path), transcript(self.lesson))
        except OSError as problem:
            print(f"primer_present: transcript not updated: {problem}", file=sys.stderr, flush=True)


class Handler(BaseHTTPRequestHandler):
    server: Bridge

    def log_message(self, *_: Any) -> None:
        """Quiet: request lines would put lesson text in the terminal."""

    def reply(self, code: int, body: Any = None, kind: str = "application/json") -> None:
        data = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        for name, value in (("content-type", f"{kind}; charset=utf-8"), ("content-length", str(len(data))),
                            ("cache-control", "no-store"), ("x-content-type-options", "nosniff"),
                            ("referrer-policy", "no-referrer"), ("content-security-policy", LIVE_CSP)):
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(data)

    def local(self) -> bool:
        """Any page the learner has open can reach this port; only ours may use it."""
        return (self.headers.get("host") == self.server.host
                and self.headers.get("origin") in (None, f"http://{self.server.host}"))

    def allowed(self, token: str | None) -> bool:
        return self.local() and secrets.compare_digest((token or "").encode(), self.server.token.encode())

    def do_GET(self) -> None:
        path, _, query = self.path.partition("?")
        if path == "/live" and self.local():
            return self.reply(200, self.server.page, "text/html")
        if path == "/events" and self.allowed(query.removeprefix("t=")):
            return self.stream()
        if path == "/wait" and self.allowed(self.headers.get("x-primer-token")):
            return self.wait(query)
        self.reply(403, {"error": "refused"})

    def stream(self) -> None:
        mine: queue.Queue[str] = queue.Queue()
        with self.server.changed:
            # A reconnecting page starts over from the journal rather than guessing what it missed.
            first = json.dumps({"type": "restart", "events": self.server.lesson.page_events()}, ensure_ascii=False)
            self.server.pages.append(mine)
        try:
            self.send_response(200)
            self.send_header("content-type", "text/event-stream; charset=utf-8")
            self.send_header("cache-control", "no-store")
            self.end_headers()
            self.wfile.write(f"data: {first}\n\n".encode())
            while True:
                self.wfile.flush()
                try:
                    self.wfile.write(f"data: {mine.get(timeout=15)}\n\n".encode())
                except queue.Empty:
                    self.wfile.write(b": still here\n\n")
        except OSError:
            pass
        finally:
            with self.server.changed:
                self.server.pages.remove(mine)

    def wait(self, query: str) -> None:
        fields = dict(p.partition("=")[::2] for p in query.split("&"))
        lesson, ask = self.server.lesson, fields.get("id", "")
        with self.server.changed:
            self.server.changed.wait_for(lambda: lesson.answer_to(ask), float(fields.get("s", WAIT_SECONDS)))
            answer = lesson.answer_to(ask)
        self.reply(200, {"answer": answer["text"] if answer else None})

    def do_POST(self) -> None:
        if not self.allowed(self.headers.get("x-primer-token")):
            return self.reply(403, {"error": "refused"})
        size = int(self.headers.get("content-length") or 0)
        if size > (MAX_PICTURE if self.path == "/picture" else MAX_BODY):
            return self.reply(413, {"error": "too large"})
        try:
            body = json.loads(self.rfile.read(size))
            with self.server.changed:
                if self.path == "/picture":
                    save_picture(self.server.lesson, body["id"], body["svg"], body.get("table"))
                    self.server.write_up()
                    return self.reply(200, {"saved": True})
                if self.path == "/answer":
                    event = self.server.lesson.answer(body["id"], body["text"], body.get("guess"))
                elif self.path == "/send":
                    event = self.server.lesson.add(body)
                else:
                    return self.reply(404, {"error": "no such path"})
                self.server.tell(event)
        except LessonError as problem:
            return self.reply(409, {"error": str(problem)})
        except (ValueError, KeyError, TypeError):
            return self.reply(400, {"error": "not a valid request"})
        except OSError as problem:   # disk full, or the folder went away: nothing was recorded
            return self.reply(507, {"error": f"could not save: {problem.strerror}"})
        self.reply(200, {"saved": True})


LIVE_CSP = ("default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; "
            "font-src data:; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")


# --- commands --------------------------------------------------------------------------------

def running() -> dict[str, Any]:
    try:
        return json.loads(RUNTIME.read_text())
    except (OSError, ValueError):
        raise LessonError("no lesson page is running. Start one with `serve --lesson PATH`") from None


def call(path: str, body: Any = None, timeout: float = 30) -> dict[str, Any]:
    at = running()
    request = urllib.request.Request(f"http://{at['host']}{path}", None if body is None else json.dumps(body).encode(),
                                     {"x-primer-token": at["token"], "content-type": "application/json"})
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(request, timeout=timeout) as got:
            return json.load(got)
    except urllib.error.HTTPError as refused:
        raise LessonError(json.load(refused)["error"]) from None
    except OSError:
        raise LessonError("the lesson page has stopped. The lesson is saved: start it again with "
                          f"`serve --lesson {at['lesson']}`") from None


def cmd_serve(args: argparse.Namespace) -> int:
    lesson = Lesson(lesson_path(args.lesson), args.title)
    bridge = Bridge(lesson, args.port)
    url = f"http://{bridge.host}/live#{bridge.token}"
    RUNTIME.parent.mkdir(parents=True, exist_ok=True)
    RUNTIME.unlink(missing_ok=True)
    with open(os.open(RUNTIME, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as f:
        json.dump({"host": bridge.host, "token": bridge.token, "lesson": str(lesson.path)}, f)
    print(f"{url}\nsaving to {lesson.path}", flush=True)
    if args.open:
        webbrowser.open(url)
    try:
        bridge.serve_forever()
    except KeyboardInterrupt:
        return 0


def _wait(ask: str, seconds: int) -> int:
    got = call(f"/wait?id={ask}&s={seconds}", timeout=seconds + 30)["answer"]
    if got is None:
        print("STILL WAITING. The question is saved and stays open. Run primer_sync.py so another "
              "machine could pick this up, then `wait` again or end the turn.")
        return STILL_WAITING
    print(f"LEARNER: {got}")
    return 0


def cmd_send(args: argparse.Namespace) -> int:
    try:
        events = json.loads(sys.stdin.read() if args.event == "-" else args.event)
    except ValueError as bad:
        raise LessonError(f"that is not JSON: {bad}") from None
    events = events if isinstance(events, list) else [events]
    for n, event in enumerate(events):
        try:
            call("/send", event)
        except LessonError as problem:
            done = f"The first {n} of {len(events)} were shown; do not resend them. " if n else ""
            raise LessonError(f"{done}{problem}") from None
    if events and events[-1].get("type") == "ask":
        return _wait(events[-1]["id"], args.timeout)
    print("shown")
    return 0


def cmd_wait(args: argparse.Namespace) -> int:
    lesson = Lesson(Path(running()["lesson"]), write=False)
    if lesson.open_ask:
        return _wait(lesson.open_ask["id"], args.timeout)
    print(lesson.summary().splitlines()[-1])
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    print(Lesson(lesson_path(args.lesson or running()["lesson"]), write=False).summary())
    return 0


def cmd_export(args: argparse.Namespace) -> int:
    path = lesson_path(args.lesson or running()["lesson"])
    lesson = Lesson(path, write=False)
    for _ in range(20):   # an open page sends the last pictures within a moment
        late = missing_pictures(lesson)
        if not late:
            break
        time.sleep(0.25)
    put(transcript_path(path), transcript(lesson))
    out = export(lesson)
    print(f"transcript: {transcript_path(path)}\npage: {out.as_uri()}")
    if late:
        print(f"\nNO PICTURE YET for: {', '.join(late)}. Run `serve --open` on this lesson, let the page load, and export again.")
    artifact = path.with_name(slug(path) + ".md")
    written = artifact.read_text(encoding="utf-8") if artifact.exists() else ""
    absent = [e for e in lesson.events if e["type"] == "show_figure"
              and f"{figures_dir(path).name}/{e['spec']['id']}.svg" not in written]
    if absent:
        print(f"\n{artifact.name} does not show {len(absent)} figure(s) yet. Place each one where the write-up teaches it:\n")
        for e in absent:
            print("\n".join(figure_markdown(lesson, e)))
    if args.open:
        webbrowser.open(out.as_uri())
    return 0


SCHEMA = """Events, sent in order. Text may use **key term** and [words](tie), where tie is the
color of a figure part: root, other, crust, mantle.

  {"type":"say","text":"..."}
  {"type":"working","title":"...","lines":[["+10","two strings over"]],"result":["12","an octave"]}
  {"type":"show_figure","spec":{...},"note":"..."}
  {"type":"show_figure","blank":true,"spec":{...},"held":{...},"note":"..."}    held = the answer
      note: what the finished figure shows, in a sentence or two, for the written lesson. It is
      held back until the reveal, so state the answer in it.
  {"type":"ask","id":"a1","kind":"predict","figure":"ID","prompt":"..."}   answered in the figure
  {"type":"ask","id":"a2","kind":"explain","prompt":"..."}         or "recall"; answered in words
  {"type":"reveal","figure":"ID"}
  {"type":"recap","items":["..."]}

Figure specs. Every one has "type", "id" and "title".

  fretboard  strings (top line first), tuning (MIDI numbers, same order), frets,
             marks [{"string":3,"fret":3,"label":"Root"}], slide (true lets the shape move)
             held: answer [marks]
             4-string bass: "strings":["G","D","A","E"], "tuning":[43,38,33,28]
  advantage  known, asked (row names), knownPct, explore (true adds the target slider and graph)
             held: askedPct
  isostasy   block, fluid (names), thickness, height, maxHeight, depthRange (km), explore
             held: ratio (root depth for each km of height)
"""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("serve"); p.set_defaults(run=cmd_serve)
    p.add_argument("--lesson", required=True); p.add_argument("--title", default="")
    p.add_argument("--port", type=int, default=PORT); p.add_argument("--open", action="store_true")
    p = sub.add_parser("send"); p.set_defaults(run=cmd_send)
    p.add_argument("event", nargs="?", default="-"); p.add_argument("--timeout", type=int, default=WAIT_SECONDS)
    p = sub.add_parser("wait"); p.set_defaults(run=cmd_wait)
    p.add_argument("--timeout", type=int, default=WAIT_SECONDS)
    p = sub.add_parser("status"); p.set_defaults(run=cmd_status); p.add_argument("--lesson", default="")
    p = sub.add_parser("export"); p.set_defaults(run=cmd_export)
    p.add_argument("--lesson", default=""); p.add_argument("--open", action="store_true")
    p = sub.add_parser("schema"); p.set_defaults(run=lambda _: print(SCHEMA) or 0)
    args = parser.parse_args(argv)
    try:
        return args.run(args)
    except LessonError as problem:
        print(f"primer_present: {problem}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
