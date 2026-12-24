"""Models turn, slice and come apart, and every figure reads in the light look as well as the dark one."""

import json, os, re, subprocess, sys, tempfile, time
from pathlib import Path
from common import SHOTS, T, launch, ok, two_machines

root = Path(tempfile.mkdtemp())
a, _ = two_machines(root)
env = {**os.environ, "XDG_CACHE_HOME": str(root / "c")}
FIGURES = {
    "printer": {
        "kind": "model",
        "turn": [30, 20],
        "parts": [
            {"name": "Nozzle", "shape": "cone", "size": [1, 7, 5], "tone": "now", "apart": [0, 0, -14]},
            {"name": "Heater block", "shape": "box", "size": [20, 16, 10], "at": [0, 0, 5], "apart": [0, 0, -4]},
            {"name": "Heat break", "shape": "cylinder", "size": [5, 8], "at": [0, 0, 15], "apart": [0, 0, 4]},
            {"name": "Heat sink", "shape": "tube", "size": [22, 6, 24], "at": [0, 0, 23], "apart": [0, 0, 14], "tone": "good"},
        ],
    },
    "tee": {
        "kind": "model",
        "overhang": 45,
        "layers": 0.2,
        "turn": [35, -20],
        "parts": [
            {"name": "Post", "shape": "box", "size": [6, 6, 16]},
            {"name": "Arms", "shape": "box", "size": [30, 6, 4], "at": [0, 0, 16]},
            {"name": "Brace", "shape": "cone", "size": [2, 8, 3], "at": [0, 14, 0]},
        ],
    },
    "odds": {"kind": "dice-odds", "dice": 4, "again": "With a prayer"},
    "turns": {
        "kind": "turn-order",
        "sides": ["Us", "Them"],
        "now": "B",
        "points": 3,
        "die": 6,
        "who": [
            {"name": "A", "side": 0, "score": 6, "does": [["Move", 1], ["Shoot", 2]]},
            {"name": "B", "side": 1, "score": 4, "does": [["Shoot", 2]], "note": "A note"},
            {"name": "C", "side": 0, "score": 2},
        ],
    },
    "boxes": {
        "kind": "boxes",
        "rows": [
            [{"id": "a", "label": "One"}],
            [{"id": "b", "label": "Two", "tone": "good"}, {"id": "c", "label": "Three", "tone": "bad"}],
        ],
        "arrows": [{"from": "a", "to": "b", "label": "goes"}, {"from": "a", "to": "c"}],
        "trace": ["a", "b"],
    },
    "map": {
        "kind": "map",
        "grid": ["#######", "#..#.c#", "#.....#", "#######"],
        "people": [{"name": "Al", "side": 0, "at": [1, 1]}, {"name": "Bo", "side": 1, "at": [5, 2]}],
        "sight": "Al",
    },
    "frets": {"kind": "fretboard", "notes": [{"string": 1, "fret": 3, "tone": "root"}, {"string": 2, "fret": 5}]},
    "music": {"kind": "notation", "bars": [[[1, 0, 1], [2, 2, 1], [3, 2, 1.5], ["rest", 0.5]]]},
}


def tool(*x, text=None):
    return subprocess.run(
        [sys.executable, T, "--data-dir", str(a), "--session", "one", *x], capture_output=True, text=True, env=env, input=text
    )


def light(color):
    r, g, b = (((v / 255 + 0.055) / 1.055) ** 2.4 if v > 10 else v / 255 / 12.92 for v in map(int, re.findall(r"\d+", color)[:3]))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(one, two):
    low, high = sorted((light(one), light(two)))
    return (high + 0.05) / (low + 0.05)


p = subprocess.Popen(
    [sys.executable, T, "--data-dir", str(a), "--session", "one", "serve", "--domain", "x", "--title", "Placeholder"],
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
    text=True,
    env=env,
)
u = p.stdout.readline().split()[1]
folder = Path(p.stdout.readline().split(" ", 1)[1].strip())
try:
    with launch() as b:
        pg = b.new_page(viewport={"width": 1440, "height": 900})
        er = []
        pg.on("pageerror", lambda e: er.append(str(e)))
        pg.on("console", lambda m: m.type in ("error", "warning") and er.append(m.text))
        pg.goto(u)
        fig = pg.locator(".figure")
        drawing = lambda: fig.locator("svg").first.evaluate("e => e.innerHTML")

        def send(id):
            r = tool("send", json.dumps({"type": "figure", "id": id, "title": f"A {id} placeholder", "draw": FIGURES[id]}))
            print("   ", (r.stdout + r.stderr).strip().splitlines()[0])
            time.sleep(0.5)

        send("printer")
        pg.screenshot(path=f"{SHOTS}/printer.png")
        lands = fig.locator("svg").first.evaluate(
            "e => [...e.querySelectorAll('circle')].map((c) => { const at = c.getBoundingClientRect(); const under = document.elementsFromPoint(at.x + at.width / 2, at.y + at.height / 2).find((x) => x.tagName === 'path' && x.getAttribute('fill') !== null && x.getAttribute('fill') !== 'none'); return [c.parentElement.textContent, under?.getAttribute('fill') ?? ''] })"
        )
        nozzle = [int(dict(lands)["Nozzle"][i : i + 2], 16) for i in (1, 3, 5)]
        ok(f"each label points at its own part, seen or partly hidden {dict(lands)['Nozzle']}", nozzle[0] > nozzle[2] * 1.4)
        before = drawing()
        box = fig.locator("svg").first.bounding_box()
        pg.mouse.move(box["x"] + 300, box["y"] + 200)
        pg.mouse.down()
        pg.mouse.move(box["x"] + 420, box["y"] + 230, steps=6)
        pg.mouse.up()
        ok("dragging turns it", drawing() != before)
        fig.get_by_role("application").focus()
        turned = drawing()
        pg.keyboard.press("ArrowLeft")
        ok("so do the arrow keys", drawing() != turned)
        fig.get_by_text("Take it apart").click()
        pg.screenshot(path=f"{SHOTS}/apart.png")
        ok("it comes apart and goes back", fig.get_by_text("Put it together").count() == 1)
        slow = fig.locator("svg").first.evaluate(
            "async e => { let most = 0; for (let i = 0; i < 20; i++) { const t = performance.now(); e.dispatchEvent(new KeyboardEvent('keydown', {key: 'ArrowRight', bubbles: true})); await new Promise(requestAnimationFrame); most = Math.max(most, performance.now() - t) } return most }"
        )
        ok(f"it turns smoothly (slowest frame {slow:.0f} ms)", slow < 120)

        send("tee")
        pg.screenshot(path=f"{SHOTS}/tee.png")
        fig.get_by_label("Layers printed").fill("90")
        pg.screenshot(path=f"{SHOTS}/tee-half.png")
        ok("the slider builds it layer by layer", "Layer 90 of 100" in fig.inner_text())

        pg.get_by_label("Use the light look").click()
        ok("the look changes at once", pg.evaluate("getComputedStyle(document.documentElement).colorScheme") == "light")
        for id in FIGURES:
            if id not in ("printer", "tee"):
                send(id)
            else:
                pg.locator(".side").get_by_text(f"A {id} placeholder").click() if id == "printer" else None
            time.sleep(0.2)
            pg.screenshot(path=f"{SHOTS}/day-{id}.png")
        weak = pg.evaluate(
            """() => [...document.querySelectorAll('header *, .talk *, .answer *, .figure h2, .grade *')]
              .filter((e) => [...e.childNodes].some((n) => n.nodeType === 3 && n.data.trim()) && !e.disabled)
              .map((e) => { let b = e; while (b && getComputedStyle(b).backgroundColor === 'rgba(0, 0, 0, 0)') b = b.parentElement
                return [e.textContent.slice(0, 30), getComputedStyle(e).color, getComputedStyle(b ?? document.documentElement).backgroundColor] })"""
        )
        weak = [(t, round(contrast(c, g), 1)) for t, c, g in weak if contrast(c, g) < 4.5]
        ok(f"words stand out in the light look {weak}", not weak)
        pg.reload()
        pg.get_by_label("Use the dark look").wait_for()
        ok("the choice is remembered", (root / "c/primer/look").read_text() == "day")
        time.sleep(0.5)
        stills = [(folder / "figures" / f"{i}.svg").read_text() for i in FIGURES]
        ok("saved pictures all keep the dark look", all("#0a2029" in s and "#ffffff" not in s for s in stills))
        for i in ("printer", "tee"):
            q = b.new_page(viewport={"width": 772, "height": 660})
            q.goto("file://" + str(folder / "figures" / f"{i}.svg"))
            q.screenshot(path=f"{SHOTS}/still-{i}.png")
        ok("no errors on the page", not er) or print(er)
finally:
    p.terminate()
    print(p.communicate())
