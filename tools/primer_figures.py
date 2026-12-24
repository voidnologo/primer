"""The figures a lesson can ask for by name: what each one takes, and the numbers behind it.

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
"""
from __future__ import annotations

from math import comb
from typing import Any


def _count(low: int, high: int) -> Any:
    return lambda v: isinstance(v, int) and not isinstance(v, bool) and low <= v <= high


def _name(v: Any) -> bool:
    return isinstance(v, str) and 0 < len(v.strip()) <= 28


def _list_of(test: Any, low: int, high: int) -> Any:
    return lambda v: isinstance(v, list) and low <= len(v) <= high and all(test(i) for i in v)


def _action(v: Any) -> bool:
    return isinstance(v, list) and len(v) == 2 and _name(v[0]) and _count(0, 6)(v[1])


ACTOR = {"name": _name, "side": _count(0, 1), "score?": _count(-99, 999), "does?": _list_of(_action, 0, 6),
         "note?": lambda v: isinstance(v, str) and 0 < len(v) <= 60}

#: A trailing "?" marks a field that may be left out.
KINDS: dict[str, dict[str, Any]] = {
    "dice-odds": {"dice": _count(1, 12), "sides?": _count(2, 20), "hit?": _count(2, 20), "need?": _count(1, 6),
                  "upto?": _count(2, 12), "was?": _count(1, 12), "again?": _name, "hide?": _list_of(_count(1, 12), 1, 12)},
    "turn-order": {"who": lambda v: isinstance(v, list) and 2 <= len(v) <= 8, "sides": _list_of(_name, 2, 2),
                   "now": _name, "round?": _count(1, 99), "points?": _count(1, 6), "die?": _count(2, 20),
                   "hide?": _list_of(_name, 1, 8)},
}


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


def problems(draw: Any) -> list[str]:
    """Everything wrong with a figure, in words that say how to fix it."""
    kind = draw.get("kind") if isinstance(draw, dict) else None
    if kind not in KINDS:
        return [f"'draw' needs a 'kind', one of: {', '.join(KINDS)}"]
    given = {k: v for k, v in draw.items() if k != "kind"}
    wrong = _fields(kind, given, KINDS[kind])
    if wrong:
        return wrong
    if kind == "dice-odds":
        sides, upto = given.get("sides", 6), given.get("upto", 8)
        if given.get("hit", sides) > sides:
            wrong.append("'hit' is higher than the die goes")
        if max(given["dice"], given.get("was", 1), *given.get("hide", [1])) > upto:
            wrong.append(f"the chart stops at {upto} dice; raise 'upto'")
    if kind == "turn-order":
        for n, actor in enumerate(given["who"], 1):
            wrong += _fields(f"who #{n}", actor, ACTOR)
        if wrong:
            return wrong
        names = [a["name"] for a in given["who"]]
        if len(set(names)) < len(names):
            wrong.append("two in 'who' share a name")
        wrong += [f"'{n}' is not in 'who'" for n in [given["now"], *given.get("hide", [])] if n not in names]
        for actor in given["who"]:
            spent = sum(cost for _, cost in actor.get("does", []))
            if spent > given.get("points", 6):
                wrong.append(f"{actor['name']} spends {spent} of {given.get('points', 6)} points")
    return wrong


def changed(earlier: dict[str, Any], change: dict[str, Any]) -> dict[str, Any]:
    """An earlier figure with a tweak. People in `who` are matched by name, so a tweak names only them."""
    new = {**earlier, **change}
    if isinstance(change.get("who"), list) and isinstance(earlier.get("who"), list):
        tweaks = {a.get("name"): a for a in change["who"] if isinstance(a, dict)}
        new["who"] = [{**a, **tweaks.pop(a["name"], {})} for a in earlier["who"]] + list(tweaks.values())
    return {k: v for k, v in new.items() if v is not None}


def chance(dice: int, p: float, need: int) -> float:
    return sum(comb(dice, k) * p ** k * (1 - p) ** (dice - k) for k in range(need, dice + 1))


def table(draw: dict[str, Any]) -> list[list[Any]]:
    """The figure's numbers, headings first. The page draws from these; the CSV holds them."""
    if draw["kind"] == "dice-odds":
        sides, need = draw.get("sides", 6), draw.get("need", 1)
        p = (sides - draw.get("hit", sides) + 1) / sides
        tries = [p] + ([1 - (1 - p) ** 2] if "again" in draw else [])
        return [["Dice", "First roll %", *([f"{draw['again']} %"] if "again" in draw else [])],
                *([n, *(round(100 * chance(n, t, need), 2) for t in tries)] for n in range(1, draw.get("upto", 8) + 1))]
    return [["Order", "Name", "Side", "Score", "Actions"],
            *([n, a["name"], draw["sides"][a["side"]], a.get("score", ""),
               ", ".join(f"{what} ({cost})" for what, cost in a.get("does", []))] for n, a in enumerate(draw["who"], 1))]


def said(draw: dict[str, Any]) -> str:
    """The figure in one line, for a tutor who cannot see it."""
    rows = table(draw)
    if draw["kind"] == "dice-odds":
        row = rows[draw["dice"]]
        return f"{row[0]} dice: " + ", ".join(f"{h.removesuffix(' %')} {int(v + 0.5)}%" for h, v in zip(rows[0][1:], row[1:]))
    return f"{draw['now']} is acting. Order: " + ", ".join(str(r[1]) for r in rows[1:])
