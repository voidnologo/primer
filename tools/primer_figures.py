"""The figures a lesson can ask for by name: what each one takes, and the facts behind it.

The page only draws. Anything a learner might rely on is worked out here, once, and saved with the
lesson, so the picture, the tutor's words and the CSV beside the article cannot disagree.

    dice-odds    dice                       how many are being rolled now
                 [sides=6] [hit=sides]      a die at `hit` or higher counts
                 [need=1]                   how many have to count
                 [upto=8]                   how far the chart runs
                 [was]                      dice before some were lost, shown as empty outlines
                 [again]                    name of a second try that rerolls the misses: "With a prayer"
                 [hide]                     dice counts whose odds stay "?" until a `reveal` step

    turn-order   who                        in the order they act: name, side (0 or 1), [score],
                                            [does: [["Sprint", 1], ["Shoot", 2]]], [note]
                 sides                      two names: ["Your crew", "Raiders"]
                 now                        the name of whoever is acting
                 [round=1] [points]         points each has to spend in a turn
                 [die]                      6 draws scores as dice
                 [hide]                     names whose score and actions stay "?" until a `reveal` step

    boxes        rows                       rows of boxes, top to bottom: id, label, [note], [tone]
                 arrows                     from, to, [label], [dashed]
                 [trace]                    ids in the order something passes through them; adds a step button
                 [hide]                     ids whose label stays "?" until a `reveal` step
                                            tones: plain, now, good, bad

    map          grid                       rows of text, all one length: "#" wall, "." floor, "c" low cover,
                                            "~" slow ground, " " nothing
                 people                     name, side (0 or 1), at: [column, row] counted from 0
                 [sides]                    two names
                 [zones]                    name, box: [left, top, right, bottom], cells included
                 [sight]                    a name: draws what they can see, and lets the learner move them
                 [hide]                     names whose line of sight stays "?" until a `reveal` step

    fretboard    notes                      string (1 is the lowest), fret, [label], [tone: root, note, other]
                 [strings=EADG]             open notes, low to high, with octave: ["E1", "A1", "D2", "G2"]
                 [frets=[0, 12]]            first and last fret shown
                 [flats=false]              name notes with flats
                 [find]                     what to look for: the notes stay hidden and the learner taps to find them

    notation     bars                       bars of notes for one line of music: [string, fret, beats],
                                            or ["rest", beats]
                 [strings=EADG] [flats]     as above
                 [time=[4, 4]]              beats in a bar, and which note is one beat (4 or 8)
                 [clef=bass]                bass or treble; both are written an octave above how they sound
                 [show=both]                staff, tab or both
                 [hide]                     note numbers, counted from 1, whose names stay "?"

    model        parts                      solids that make up an object: name, shape, size, [at], [lying], [apart], [tone]
                                            box: [width, depth, height]   ramp: the same, climbing toward the back
                                            cylinder: [across, height]    sphere: [across]
                                            cone: [across the bottom, across the top, height]
                                            tube: [across, across the hole, height]
                                            at: [x, y, z] of the middle of its underside; z is up
                                            lying: "x" or "y" lays it along that line
                                            apart: [x, y, z] it moves when the learner takes the model apart
                                            tones: plain, now, good, bad
                 [unit=mm]
                 [layers]                   layer height: adds a slider that builds the model up layer by layer
                 [overhang]                 degrees from upright, usually 45: marks undersides that need support
                 [turn=[30, 25]]            degrees round and up it is first seen from
                 [hide]                     part names that stay "?"

    custom       says                       what it shows, in a line, for you and for the log
                 [data]                     whatever its code reads
                 [table]                    its numbers, headings first, kept as the CSV
                                            The code is figures/<id>.js in the lesson's folder: see primer/custom-figures.md
"""
from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass
from math import comb
from typing import Any, Callable

import primer_solids

Draw = dict[str, Any]
Table = list[list[Any]]


def _count(low: int, high: int) -> Any:
    return lambda v: isinstance(v, int) and not isinstance(v, bool) and low <= v <= high


def _name(v: Any) -> bool:
    return isinstance(v, str) and 0 < len(v.strip()) <= 28


def _short(longest: int) -> Any:
    return lambda v: isinstance(v, str) and 0 < len(v.strip()) <= longest


def _yes_no(v: Any) -> bool:
    return isinstance(v, bool)


def _one_of(*allowed: str) -> Any:
    return lambda v: v in allowed


def _list_of(test: Any, low: int, high: int) -> Any:
    return lambda v: isinstance(v, list) and low <= len(v) <= high and all(test(i) for i in v)


def _things(low: int, high: int) -> Any:
    return _list_of(lambda i: isinstance(i, dict), low, high)


def _fields(what: str, given: Any, rules: dict[str, Any]) -> list[str]:
    if not isinstance(given, dict):
        return [f"{what} has to be an object"]
    known = {k.rstrip("?"): test for k, test in rules.items()}
    wrong = [f"{what} needs '{k}'" for k in rules if not k.endswith("?") and k not in given]
    for key, value in given.items():
        if key not in known:
            wrong.append(f"{what} has no '{key}' (it takes: {', '.join(known)})")
        elif not known[key](value):
            wrong.append(f"{what}: '{key}' does not fit: {str(value)[:60]}")
    return wrong


def _each(what: str, given: list[Any], rules: dict[str, Any]) -> list[str]:
    return [p for n, item in enumerate(given, 1) for p in _fields(f"{what} #{n}", item, rules)]


def _missing(what: str, wanted: list[Any], there: Any) -> list[str]:
    return [f"'{w}' is not in {what}" for w in wanted if w not in there]


def _repeats(what: str, names: list[Any]) -> list[str]:
    return [f"two in {what} share a name"] if len(set(names)) < len(names) else []


# --- dice-odds -------------------------------------------------------------------------------

def chance(dice: int, p: float, need: int) -> float:
    return sum(comb(dice, k) * p ** k * (1 - p) ** (dice - k) for k in range(need, dice + 1))


def _odds_wrong(d: Draw) -> list[str]:
    sides, upto = d.get("sides", 6), d.get("upto", 8)
    wrong = ["'hit' is higher than the die goes"] if d.get("hit", sides) > sides else []
    if max(d["dice"], d.get("was", 1), *d.get("hide", [1])) > upto:
        wrong.append(f"the chart stops at {upto} dice; raise 'upto'")
    return wrong


def _odds_table(d: Draw) -> Table:
    sides, need = d.get("sides", 6), d.get("need", 1)
    p = (sides - d.get("hit", sides) + 1) / sides
    tries = [p] + ([1 - (1 - p) ** 2] if "again" in d else [])
    return [["Dice", "First roll %", *([f"{d['again']} %"] if "again" in d else [])],
            *([n, *(round(100 * chance(n, t, need), 2) for t in tries)] for n in range(1, d.get("upto", 8) + 1))]


def _odds_said(d: Draw, rows: Table) -> str:
    row = rows[d["dice"]]
    return f"{row[0]} dice: " + ", ".join(f"{h.removesuffix(' %')} {int(v + 0.5)}%" for h, v in zip(rows[0][1:], row[1:]))


# --- turn-order ------------------------------------------------------------------------------

def _action(v: Any) -> bool:
    return isinstance(v, list) and len(v) == 2 and _name(v[0]) and _count(0, 6)(v[1])


ACTOR = {"name": _name, "side": _count(0, 1), "score?": _count(-99, 999), "does?": _list_of(_action, 0, 6),
         "note?": _short(60)}


def _turns_wrong(d: Draw) -> list[str]:
    wrong = _each("who", d["who"], ACTOR)
    if wrong:
        return wrong
    names = [a["name"] for a in d["who"]]
    wrong = _repeats("'who'", names) + _missing("'who'", [d["now"], *d.get("hide", [])], names)
    for actor in d["who"]:
        spent = sum(cost for _, cost in actor.get("does", []))
        if spent > d.get("points", 6):
            wrong.append(f"{actor['name']} spends {spent} of {d.get('points', 6)} points")
    return wrong


def _turns_table(d: Draw) -> Table:
    return [["Order", "Name", "Side", "Score", "Actions"],
            *([n, a["name"], d["sides"][a["side"]], a.get("score", ""),
               ", ".join(f"{what} ({cost})" for what, cost in a.get("does", []))] for n, a in enumerate(d["who"], 1))]


# --- boxes -----------------------------------------------------------------------------------

BOX = {"id": _short(24), "label": _short(40), "note?": _short(60), "tone?": _one_of("plain", "now", "good", "bad")}
ARROW = {"from": _short(24), "to": _short(24), "label?": _short(30), "dashed?": _yes_no}
WIDE = 700
BOX_ROWS = {1: (120, 0), 2: (116, 226), 3: (100, 186)}      # few rows get taller boxes: height, row to row


def boxes_place(d: Draw) -> dict[str, list[float]]:
    """Where each box goes: x, y, width, height, in a drawing 700 wide."""
    most = max(len(r) for r in d["rows"])
    wide = min(240, (WIDE - 56 * (most - 1)) / most)
    high, step = BOX_ROWS.get(len(d["rows"]), (84, 156))
    place = {}
    for n, row in enumerate(d["rows"]):
        gap = (WIDE - wide * len(row)) / len(row)
        for k, box in enumerate(row):
            place[box["id"]] = [round(gap / 2 + k * (wide + gap), 1), n * step + 4, round(wide, 1), high]
    return place


def _crosses(a: list[float], b: list[float], box: list[float]) -> bool:
    """Does the straight line between two boxes' middles pass through a third?"""
    (x0, y0), (x1, y1) = ((p[0] + p[2] / 2, p[1] + p[3] / 2) for p in (a, b))
    low, high = 0.0, 1.0
    for start, change, near, far in ((x0, x1 - x0, box[0], box[0] + box[2]), (y0, y1 - y0, box[1], box[1] + box[3])):
        if change == 0:
            if not near < start < far:
                return False
        else:
            t = sorted(((near - start) / change, (far - start) / change))
            low, high = max(low, t[0]), min(high, t[1])
    return low < high


def _boxes_wrong(d: Draw) -> list[str]:
    every = [b for row in d["rows"] for b in row]
    wrong = _each("box", every, BOX) + _each("arrow", d["arrows"], ARROW)
    if wrong:
        return wrong
    room = min(b[2] for b in boxes_place(d).values()) / 9 if every else 0        # letters that fit across a box
    for b in every:
        if len(b["label"]) > 2 * room - 4 or max(map(len, b["label"].split())) > room or len(b.get("note", "")) > 1.5 * room:
            wrong.append(f"the words in '{b['id']}' don't fit a box with this many in a row. Shorten them or use more rows")
    if wrong:
        return wrong
    ids = [b["id"] for b in every]
    wrong = _repeats("'rows'", ids) + _missing("'rows'", [*d.get("trace", []), *d.get("hide", [])], ids)
    for a in d["arrows"]:
        lost = _missing("'rows'", [a["from"], a["to"]], ids)
        wrong += lost
        if a["from"] == a["to"]:
            wrong.append(f"an arrow from '{a['from']}' to itself can't be drawn; say it in the note")
        elif not lost and not wrong:
            place = boxes_place(d)
            left, right = sorted((place[a["from"]], place[a["to"]]))
            if left[1] == right[1] and len(a.get("label", "")) * 8.5 > right[0] - left[0] - left[2] - 20:
                wrong.append(f"'{a['label']}' does not fit between '{a['from']}' and '{a['to']}'. Shorten it or put them in different rows")
            for other in ids:
                if other not in (a["from"], a["to"]) and _crosses(place[a["from"]], place[a["to"]], place[other]):
                    wrong.append(f"the arrow {a['from']} to {a['to']} would run behind '{other}'. Move a box or go through it")
    return wrong


def _boxes_table(d: Draw) -> Table:
    label = {b["id"]: b["label"] for row in d["rows"] for b in row}
    return [["From", "To", "What passes"], *([label[a["from"]], label[a["to"]], a.get("label", "")] for a in d["arrows"])]


# --- map -------------------------------------------------------------------------------------

PERSON = {"name": _name, "side": _count(0, 1), "at": _list_of(_count(0, 40), 2, 2)}
ZONE = {"name": _name, "box": _list_of(_count(0, 40), 4, 4)}
CLEAR, COVER, BLOCKED = "o", "c", "x"


def _between(a: tuple[int, int], b: tuple[int, int]) -> list[tuple[int, int]]:
    """Cells whose inside the line from middle to middle passes through, ends left out. Corners don't count."""
    out = []
    for x in range(min(a[0], b[0]), max(a[0], b[0]) + 1):
        for y in range(min(a[1], b[1]), max(a[1], b[1]) + 1):
            if (x, y) not in (a, b) and _crosses([*a, 1, 1], [*b, 1, 1], [x + 1e-9, y + 1e-9, 1 - 2e-9, 1 - 2e-9]):
                out.append((x, y))
    return out


def sight(grid: list[str], a: tuple[int, int], b: tuple[int, int]) -> str:
    """Clear, in cover, or blocked. Low cover helps only someone right beside it."""
    crossed = _between(a, b)
    if any(grid[y][x] in "# " for x, y in crossed):
        return BLOCKED
    beside = any(grid[y][x] == "c" and max(abs(x - b[0]), abs(y - b[1])) == 1 for x, y in crossed)
    return COVER if beside else CLEAR


def map_sight(d: Draw) -> dict[str, str] | None:
    """For every cell the watcher could stand in, what they would see: one letter for each person."""
    if "sight" not in d:
        return None
    return {f"{x},{y}": "".join("-" if p["name"] == d["sight"] else sight(d["grid"], (x, y), tuple(p["at"]))
                                for p in d["people"])
            for y, row in enumerate(d["grid"]) for x, cell in enumerate(row) if cell in ".~"}


def _map_wrong(d: Draw) -> list[str]:
    grid, people = d["grid"], d["people"]
    wrong = _each("person", people, PERSON) + _each("zone", d.get("zones", []), ZONE)
    if len({len(r) for r in grid}) != 1 or not 3 <= len(grid[0]) <= 24:
        wrong.append("every row of 'grid' has to be the same length, from 3 to 24")
    if odd := sorted(set("".join(grid)) - set("#.c~ ")):
        wrong.append(f"'grid' has {odd}; it takes '#', '.', 'c', '~' and spaces")
    if wrong:
        return wrong
    names = [p["name"] for p in people]
    wrong = _repeats("'people'", names) + _missing("'people'", [*([d["sight"]] if "sight" in d else []), *d.get("hide", [])], names)
    for p in people:
        x, y = p["at"]
        if y >= len(grid) or x >= len(grid[0]):
            wrong.append(f"{p['name']} is off the map")
        elif grid[y][x] not in ".~":
            wrong.append(f"{p['name']} is standing in {'cover' if grid[y][x] == 'c' else 'a wall'} at {x},{y}; use a floor cell beside it")
    if len({tuple(p["at"]) for p in people}) < len(people):
        wrong.append("two people share a cell")
    for z in d.get("zones", []):
        left, top, right, bottom = z["box"]
        if not (left <= right < len(grid[0]) and top <= bottom < len(grid)):
            wrong.append(f"zone '{z['name']}' does not fit the map")
    return wrong


SEEN = {CLEAR: "clear", COVER: "in cover", BLOCKED: "blocked", "-": "the one looking"}


def _map_table(d: Draw) -> Table:
    def zone(p: Any) -> str:
        x, y = p["at"]
        return next((z["name"] for z in d.get("zones", []) if z["box"][0] <= x <= z["box"][2] and z["box"][1] <= y <= z["box"][3]), "")
    seen = {}
    if "sight" in d:
        here = next(p["at"] for p in d["people"] if p["name"] == d["sight"])
        seen = {p["name"]: "-" if p["name"] == d["sight"] else sight(d["grid"], tuple(here), tuple(p["at"])) for p in d["people"]}
    return [["Name", "Zone", "Column", "Row", *([f"Seen by {d['sight']}"] if seen else [])],
            *([p["name"], zone(p), *p["at"], *([SEEN[seen[p["name"]]]] if seen else [])] for p in d["people"])]


def _map_said(d: Draw, rows: Table) -> str:
    if "sight" not in d:
        return ", ".join(f"{r[0]} at {r[2]},{r[3]}" for r in rows[1:])
    return f"{d['sight']} sees: " + ", ".join(f"{r[0]} {r[4]}" for r in rows[1:] if r[0] != d["sight"])


# --- fretboard and notation ------------------------------------------------------------------

BASS = ["E1", "A1", "D2", "G2"]
STEPS = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
SHARPS = ["C", "C♯", "D", "D♯", "E", "F", "F♯", "G", "G♯", "A", "A♯", "B"]
FLATS = ["C", "D♭", "D", "E♭", "E", "F", "G♭", "G", "A♭", "A", "B♭", "B"]


def _open_note(v: Any) -> bool:
    return isinstance(v, str) and re.fullmatch(r"[A-G][#b]?[0-6]", v) is not None


def pitch(note: str) -> int:
    """Semitones up from C0."""
    return STEPS[note[0]] + {"#": 1, "b": -1}.get(note[1], 0) + 12 * int(note[-1])


def spell(semitone: int, flats: bool) -> str:
    return (FLATS if flats else SHARPS)[semitone % 12]


def _strings(d: Draw) -> list[int]:
    return [pitch(n) for n in d.get("strings", BASS)]


FRET_NOTE = {"string": _count(1, 8), "fret": _count(0, 24), "label?": _short(6), "tone?": _one_of("root", "note", "other")}


def _fretboard_wrong(d: Draw) -> list[str]:
    wrong = _each("note", d["notes"], FRET_NOTE)
    first, last = d.get("frets", [0, 12])
    if not 3 <= last - first <= 15:
        wrong.append("'frets' has to show between 3 and 15 frets")
    if wrong:
        return wrong
    for n in d["notes"]:
        if n["string"] > len(_strings(d)):
            wrong.append(f"there is no string {n['string']}; string 1 is the lowest")
        if not first <= n["fret"] <= last:
            wrong.append(f"fret {n['fret']} is outside the frets shown")
    if len({(n["string"], n["fret"]) for n in d["notes"]}) < len(d["notes"]):
        wrong.append("two notes share a place")
    return wrong


def fretboard_names(d: Draw) -> list[list[str]]:
    """The name of every note shown, lowest string first."""
    first, last = d.get("frets", [0, 12])
    return [[spell(s + f, d.get("flats", False)) for f in range(first, last + 1)] for s in _strings(d)]


def _fretboard_table(d: Draw) -> Table:
    return [["String", "Fret", "Note", "Label"],
            *([n["string"], n["fret"], spell(_strings(d)[n["string"] - 1] + n["fret"], d.get("flats", False)), n.get("label", "")]
              for n in d["notes"])]


LENGTHS = (4, 3, 2, 1.5, 1, 0.5)


def _played(v: Any) -> bool:
    if not isinstance(v, list) or not v or v[-1] not in LENGTHS or isinstance(v[-1], bool):
        return False
    return (len(v) == 2 and v[0] == "rest") or (len(v) == 3 and _count(1, 8)(v[0]) and _count(0, 24)(v[1]))


def _notation_wrong(d: Draw) -> list[str]:
    beats = d.get("time", [4, 4])[0]
    wrong = []
    for n, bar in enumerate(d["bars"], 1):
        total = sum(note[-1] for note in bar)
        if total != beats:
            wrong.append(f"bar {n} holds {total:g} beats and needs {beats}")
        wrong += [f"bar {n} uses string {x[0]}, and there are {len(_strings(d))}" for x in bar
                  if x[0] != "rest" and x[0] > len(_strings(d))]
    if d.get("time", [4, 4])[1] not in (4, 8):
        wrong.append("the second number in 'time' has to be 4 or 8")
    count = sum(1 for bar in d["bars"] for x in bar if x[0] != "rest")
    if sum(len(b) for b in d["bars"]) > 24:
        wrong.append("that is too many notes to read at once; 24 is the most")
    return wrong + [f"there is no note {h}" for h in d.get("hide", []) if h > count]


def notation_notes(d: Draw) -> list[dict[str, Any]]:
    """Every note and rest in order: when it falls, its name, and how far up the staff it sits."""
    flats, clef = d.get("flats", False), d.get("clef", "bass")
    bottom = 4 * 7 + 2 if clef == "treble" else 2 * 7 + 4       # the bottom line: E4, or G2
    out = []
    for n, bar in enumerate(d["bars"], 1):
        at = 1.0
        for x in bar:
            note: dict[str, Any] = {"bar": n, "beat": at, "beats": x[-1]}
            if x[0] != "rest":
                semitone = _strings(d)[x[0] - 1] + x[1]
                name, written = spell(semitone, flats), semitone + 12      # written an octave above how it sounds
                octave = written // 12
                note |= {"string": x[0], "fret": x[1], "name": name, "step": octave * 7 + "CDEFGAB".index(name[0]) - bottom}
            out.append(note)
            at += x[-1]
    return out


def _notation_table(d: Draw) -> Table:
    return [["Bar", "Beat", "Note", "String", "Fret", "Beats"],
            *([n["bar"], f"{n['beat']:g}", n.get("name", "rest"), n.get("string", ""), n.get("fret", ""), f"{n['beats']:g}"]
              for n in notation_notes(d))]


# --- model -----------------------------------------------------------------------------------

def _length(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) and abs(v) <= 10_000


PART = {"name": _name, "shape": lambda v: v in primer_solids.SIZES, "size": _list_of(_length, 1, 3), "at?": _list_of(_length, 3, 3),
        "lying?": _one_of("x", "y"), "apart?": _list_of(_length, 3, 3), "tone?": _one_of("plain", "now", "good", "bad")}


def _model_wrong(d: Draw) -> list[str]:
    wrong = _each("part", d["parts"], PART)
    if wrong:
        return wrong
    names = [p["name"] for p in d["parts"]]
    wrong = _repeats("'parts'", names) + _missing("'parts'", d.get("hide", []), names)
    for p in d["parts"]:
        wants = primer_solids.SIZES[p["shape"]]
        size = p["size"]
        if len(size) != len(wants):
            wrong.append(f"{p['name']}: a {p['shape']} takes [{', '.join(wants)}]")
        elif any(s < 0 or (s == 0 and p["shape"] != "cone") for s in size) or (p["shape"] == "cone" and (size[2] <= 0 or max(size[:2]) <= 0)):
            wrong.append(f"{p['name']}: sizes have to be more than zero")
        elif p["shape"] == "tube" and size[1] >= size[0]:
            wrong.append(f"{p['name']}: the hole is as wide as the tube")
    if wrong:
        return wrong
    built = primer_solids.build(d)
    if len(built["faces"]) > 1500:
        wrong.append("that is too much to turn smoothly; use fewer round parts")
    if "layers" in d:
        count = (built["high"][2] - built["low"][2]) / d["layers"] if d["layers"] > 0 else 0
        if not 2 <= count <= 1000:
            wrong.append(f"'layers' of {d['layers']} would make {count:.0f} layers; it has to be from 2 to 1000")
    return wrong


def _model_table(d: Draw) -> Table:
    hanging = primer_solids.build(d)["hanging"]
    rows = [["Part", "Shape", "Width", "Depth", "Height", "Bottom at", *(["Steepest overhang"] if "overhang" in d else [])]]
    for p in d["parts"]:
        box = primer_solids.part_box(p)
        rows.append([p["name"], p["shape"], *(round(b - a, 2) for a, b in box), round(box[2][0], 2),
                     *([f"{hanging[p['name']]}°" if p["name"] in hanging else ""] if "overhang" in d else [])])
    return rows


def _model_said(d: Draw, rows: Table) -> str:
    built, unit = primer_solids.build(d), d.get("unit", "mm")
    size = [b - a for a, b in zip(built["low"], built["high"])]
    out = [f"{' x '.join(f'{s:g}' for s in (round(v, 2) for v in size))} {unit}"]
    if "layers" in d:
        out.append(f"{math.ceil(size[2] / d['layers'] - 1e-6)} layers of {d['layers']:g} {unit}")
    if "overhang" in d:
        steep = ", ".join(f"{name} ({angle}° from upright)" for name, angle in built["hanging"].items())
        out.append(f"needs support under: {steep}" if steep else "needs no support")
    return "; ".join(out)


# --- custom ----------------------------------------------------------------------------------

def _rows(v: Any) -> bool:
    return (isinstance(v, list) and 1 <= len(v) <= 500 and all(isinstance(r, list) and len(r) == len(v[0]) for r in v)
            and all(isinstance(c, (str, int, float)) for r in v for c in r))


def _custom_wrong(d: Draw) -> list[str]:
    return ["'data' is too big; send what the figure needs, not everything you have"] if len(json.dumps(d.get("data", {}))) > 100_000 else []


# --- the library -----------------------------------------------------------------------------

@dataclass(frozen=True)
class Kind:
    fields: dict[str, Any]                          # a trailing "?" marks one that may be left out
    wrong: Callable[[Draw], list[str]]              # what the fields can't show on their own
    table: Callable[[Draw], Table]                  # its facts, headings first: the CSV, and the page's numbers
    said: Callable[[Draw, Table], str]              # one line, for a tutor who can't see it
    extra: Callable[[Draw], Any] = lambda d: None   # anything else worked out here for the page to draw


_strings_field = _list_of(_open_note, 1, 8)
KINDS = {
    "dice-odds": Kind(
        {"dice": _count(1, 12), "sides?": _count(2, 20), "hit?": _count(2, 20), "need?": _count(1, 6), "upto?": _count(2, 12),
         "was?": _count(1, 12), "again?": _name, "hide?": _list_of(_count(1, 12), 1, 12)},
        _odds_wrong, _odds_table, _odds_said),
    "turn-order": Kind(
        {"who": _things(2, 8), "sides": _list_of(_name, 2, 2), "now": _name, "round?": _count(1, 99), "points?": _count(1, 6),
         "die?": _count(2, 20), "hide?": _list_of(_name, 1, 8)},
        _turns_wrong, _turns_table, lambda d, rows: f"{d['now']} is acting. Order: " + ", ".join(str(r[1]) for r in rows[1:])),
    "boxes": Kind(
        {"rows": _list_of(_things(1, 5), 1, 5), "arrows": _things(0, 20), "trace?": _list_of(_short(24), 2, 20),
         "hide?": _list_of(_short(24), 1, 12)},
        _boxes_wrong, _boxes_table,
        lambda d, rows: "; ".join(f"{r[0]} to {r[1]}{f' ({r[2]})' if r[2] else ''}" for r in rows[1:]) or "no arrows", boxes_place),
    "map": Kind(
        {"grid": _list_of(lambda v: isinstance(v, str), 3, 16), "people": _things(0, 10), "sides?": _list_of(_name, 2, 2),
         "zones?": _things(1, 8), "sight?": _name, "hide?": _list_of(_name, 1, 10)},
        _map_wrong, _map_table, _map_said, map_sight),
    "fretboard": Kind(
        {"notes": _things(1, 24), "strings?": _strings_field, "frets?": _list_of(_count(0, 24), 2, 2), "flats?": _yes_no,
         "find?": _short(60)},
        _fretboard_wrong, _fretboard_table,
        lambda d, rows: ", ".join(f"{r[2]} (string {r[0]}, fret {r[1]})" for r in rows[1:]), fretboard_names),
    "notation": Kind(
        {"bars": _list_of(_list_of(_played, 1, 8), 1, 4), "strings?": _strings_field, "flats?": _yes_no,
         "time?": _list_of(_count(2, 12), 2, 2), "clef?": _one_of("bass", "treble"), "show?": _one_of("staff", "tab", "both"),
         "hide?": _list_of(_count(1, 24), 1, 24)},
        _notation_wrong, _notation_table, lambda d, rows: " ".join(str(r[2]) for r in rows[1:]), notation_notes),
    "model": Kind(
        {"parts": _things(1, 16), "unit?": _short(8), "layers?": _length, "overhang?": _count(0, 89), "turn?": _list_of(_count(-360, 360), 2, 2),
         "hide?": _list_of(_name, 1, 16)},
        _model_wrong, _model_table, _model_said, primer_solids.build),
    "custom": Kind(
        {"says": _short(300), "data?": lambda v: isinstance(v, dict), "table?": _rows},
        _custom_wrong, lambda d: d.get("table", []), lambda d, rows: d["says"]),
}


def problems(draw: Any) -> list[str]:
    """Everything wrong with a figure, in words that say how to fix it."""
    kind = draw.get("kind") if isinstance(draw, dict) else None
    if kind not in KINDS:
        return [f"'draw' needs a 'kind', one of: {', '.join(KINDS)}"]
    given = {k: v for k, v in draw.items() if k != "kind"}
    return _fields(kind, given, KINDS[kind].fields) or KINDS[kind].wrong(given)


def changed(earlier: Draw, change: Draw) -> Draw:
    """An earlier figure with a tweak. People are matched by name, so a tweak names only the ones it changes."""
    new = {**earlier, **change}
    for people in ("who", "people", "parts"):
        if isinstance(change.get(people), list) and isinstance(earlier.get(people), list):
            tweaks = {a.get("name"): a for a in change[people] if isinstance(a, dict)}
            new[people] = [{**a, **tweaks.pop(a["name"], {})} for a in earlier[people]] + list(tweaks.values())
    return {k: v for k, v in new.items() if v is not None}


def facts(draw: Draw) -> dict[str, Any]:
    """What is saved beside a figure so that nothing has to work it out again."""
    extra = KINDS[draw["kind"]].extra(draw)
    return {"table": table(draw), **({} if extra is None else {"extra": extra})}


def table(draw: Draw) -> Table:
    return KINDS[draw["kind"]].table(draw)


def said(draw: Draw) -> str:
    return KINDS[draw["kind"]].said(draw, table(draw))
