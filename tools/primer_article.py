"""Checks a finished lesson's article: that it will still read well on GitHub, years from now, without primer.

`problems` are things a reader would trip over, and stop a lesson from finishing. `doubts` are worth
a second look and stop nothing: only the writer can say whether they are wrong.
"""
from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import unquote

WORDS_A_MINUTE = 230
SECONDS_A_FIGURE = 20
LONGEST_PAUSE = 5 * 60          # a longer gap between two steps is time away, not time learning
SHORT_LESSON = 10               # minutes; below this, length says nothing

LINK = re.compile(r"(!?)\[((?:[^\[\]]|\[[^\]]*\])*)\]\(\s*<?([^)\s>]*)>?[^)]*\)")
ELSEWHERE = re.compile(r"^#+ +(open (threads|questions)|review (questions|prompts)|progress|next steps|what'?s next)\b.*$", re.I | re.M)
RETOLD = re.compile(r"\b(you (said|answered|asked|guessed|replied)|your (answer|guess|reply)|the learner|(earlier )?in (this|our|the) (lesson|session)|"
                    r"we (then )?(discussed|talked about|covered))\b", re.I)


def prose(text: str) -> str:
    """The words a reader reads: no code, comments, addresses or sources."""
    text = re.sub(r"<!--.*?-->|^(```|~~~).*?^\1\s*$", "", text, flags=re.S | re.M)
    text = re.split(r"^#+ +(?:Sources|References)\b", text, flags=re.I | re.M)[0]
    return LINK.sub(lambda m: "" if m[1] else m[2], text)


def minutes(text: str) -> int:
    figures = sum(1 for m in LINK.finditer(text) if m[1])
    return max(1, round(len(prose(text).split()) / WORDS_A_MINUTE + figures * SECONDS_A_FIGURE / 60))


def taught(events: list[dict[str, Any]]) -> int:
    """Minutes the lesson really took, leaving out the times the learner walked away."""
    at = [datetime.fromisoformat(e["at"]) for e in events if "at" in e]
    return round(sum(min((b - a).total_seconds(), LONGEST_PAUSE) for a, b in zip(at, at[1:])) / 60)


def check(folder: Path, events: list[dict[str, Any]]) -> tuple[list[str], list[str]]:
    path = folder / "README.md"
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    if not text.strip():
        return [f"write the article first: {path}"], []
    problems, doubts = [], []
    bare = re.sub(r"^(```|~~~).*?^\1\s*$|`[^`\n]*`|<!--.*?-->", "", text, flags=re.S | re.M)
    titles = re.findall(r"^# +\S.*$", bare, re.M)
    if len(titles) != 1 or not bare.lstrip().startswith("# "):
        problems.append("begin with one title, a single line starting '# '")

    used = set()
    for picture, words, target in LINK.findall(bare):
        what = "picture" if picture else "link"
        if picture and not words.strip():
            problems.append(f"the picture {target} needs words in its brackets, for anyone who can't see it")
        if re.match(r"(https?|mailto):", target):
            if re.search(r"//(localhost|127\.|\[::1\])", target):
                problems.append(f"{target} only works on this computer")
            elif picture:
                problems.append(f"the picture {target} lives on another site and could vanish. Use a figure from this lesson")
        elif target.startswith("#"):
            if target[1:] in {e["id"] for e in events if e["type"] == "figure"}:
                problems.append(f"[{words}]({target}) works only during a lesson. Link to figures/{target[1:]}.svg")
        elif target.startswith(("/", "~", "file:")) or not (folder / unquote(target.split("#")[0])).exists():
            drawn = re.fullmatch(r"figures/([\w-]+)\.svg", target)
            waiting = drawn and any(e["type"] == "figure" and e["id"] == drawn[1] for e in events)
            problems.append(f"{target} has not been drawn yet. Ask the learner to open or reload the page, which draws it"
                            if waiting else f"the {what} {target} points at nothing in this lesson's folder")
        elif target.startswith("figures/"):
            used.add(Path(target).stem)

    problems += [f"'{m[0].lstrip('# ')}' belongs in the learner's own files, not the article" for m in ELSEWHERE.finditer(bare)]
    sources = list(re.finditer(r"^#+ +(Sources|References)\b.*$", bare, re.I | re.M))
    if not sources:
        problems.append("end with a '## Sources' section")
    elif re.search(r"^#+ ", bare[sources[-1].end():], re.M):
        problems.append("Sources comes last")

    read = prose(text)
    plain = re.sub(r"[\s*_`]+", " ", read).lower()
    for term in dict.fromkeys(e["term"] for e in events if e["type"] == "term"):
        if term.lower() not in plain:
            problems.append(f"they had to ask what '{term}' means, and the article never explains it")

    tags = sorted(set(re.findall(r"</?([a-zA-Z][\w-]*)", bare)) - {"br", "sub", "sup", "http", "https"})
    if tags:
        doubts.append(f"raw HTML does not show in primer: <{'>, <'.join(tags)}>")
    unused = [e["id"] for e in events if e["type"] == "figure" and e["id"] not in used]
    if unused:
        doubts.append(f"figures not used: {', '.join(unused)}. Fine if they taught nothing the article keeps")
    retold = list(dict.fromkeys(m[0].lower() for m in RETOLD.finditer(read)))
    if retold:
        doubts.append(f"this may be retelling the lesson instead of the subject: {', '.join(repr(r) for r in retold[:5])}")
    lesson, reading = taught(events), minutes(text)
    if lesson >= SHORT_LESSON and not lesson / 5 <= reading <= lesson / 2.5:
        doubts.append(f"it reads in about {reading} min for a lesson of about {lesson}. Aim for {max(2, round(lesson / 4.5))} to {round(lesson / 3)}")
    return problems, doubts
