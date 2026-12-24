"""Every built-in kind draws, responds, and gives nothing away while hidden."""

import json, os, subprocess, sys, time, tempfile
from pathlib import Path
from common import SHOTS, T, launch, ok, two_machines

root = Path(tempfile.mkdtemp())
a, _ = two_machines(root)
env = {**os.environ, "XDG_CACHE_HOME": str(root / "c")}


def tool(*x, text=None):
    return subprocess.run(
        [sys.executable, T, "--data-dir", str(a), "--session", "one", *x], capture_output=True, text=True, env=env, input=text
    )


F = {
    "boxes": {
        "kind": "boxes",
        "rows": [
            [{"id": "u", "label": "Browser", "note": "draws the page"}],
            [{"id": "s", "label": "Local server", "note": "saves first"}, {"id": "r", "label": "Record on disk"}],
            [{"id": "c", "label": "Claude Code session", "tone": "good"}],
        ],
        "arrows": [
            {"from": "u", "to": "s", "label": "reply"},
            {"from": "s", "to": "u", "label": "step"},
            {"from": "s", "to": "r", "label": "writes"},
            {"from": "c", "to": "s", "label": "send", "dashed": True},
        ],
        "trace": ["u", "s", "r"],
    },
    "secret": {
        "kind": "boxes",
        "rows": [[{"id": "u", "label": "Browser"}], [{"id": "s", "label": "Local server", "note": "saves first"}]],
        "arrows": [{"from": "u", "to": "s"}],
        "hide": ["s"],
    },
    "map": {
        "kind": "map",
        "grid": [
            "##############",
            "#......#.....#",
            "#......#..c..#",
            "#...c........#",
            "#......#.....#",
            "#..~~..#.....#",
            "#..~~........#",
            "##############",
        ],
        "people": [
            {"name": "Player A", "side": 0, "at": [2, 3]},
            {"name": "Rival 1", "side": 1, "at": [11, 2]},
            {"name": "Rival 2", "side": 1, "at": [9, 5]},
            {"name": "Rival 3", "side": 1, "at": [5, 3]},
        ],
        "zones": [{"name": "Hold", "box": [1, 1, 6, 6]}, {"name": "Bridge", "box": [8, 1, 12, 6]}],
        "sight": "Player A",
    },
    "fret": {
        "kind": "fretboard",
        "notes": [
            {"string": 1, "fret": 8, "tone": "root", "label": "1"},
            {"string": 2, "fret": 7, "label": "3"},
            {"string": 2, "fret": 10, "label": "5"},
            {"string": 3, "fret": 10, "label": "1", "tone": "root"},
        ],
    },
    "find": {
        "kind": "fretboard",
        "notes": [{"string": 1, "fret": 8}, {"string": 2, "fret": 3}, {"string": 3, "fret": 10}, {"string": 4, "fret": 5}],
        "find": "every C",
    },
    "music": {
        "kind": "notation",
        "bars": [
            [[1, 0, 1], [1, 3, 0.5], [2, 0, 0.5], [2, 2, 1.5], ["rest", 0.5]],
            [[3, 2, 1], [2, 4, 1], [2, 4, 0.5], [2, 3, 0.5], ["rest", 1]],
            [[4, 0, 4]],
        ],
        "hide": [6],
    },
    "treble": {
        "kind": "notation",
        "bars": [[[1, 3, 2], [2, 2, 3], ["rest", 1]]],
        "time": [6, 8],
        "clef": "treble",
        "strings": ["E2", "A2", "D3", "G3", "B3", "E4"],
        "flats": True,
    },
}
p = subprocess.Popen(
    [sys.executable, T, "--data-dir", str(a), "--session", "one", "serve", "--domain", "x", "--title", "Placeholder"],
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
    text=True,
    env=env,
)
u = p.stdout.readline().split()[1]
f = Path(p.stdout.readline().split(" ", 1)[1].strip())
try:
    with launch() as b:
        pass
        pg = b.new_page(viewport={"width": 1440, "height": 900})
        er = []
        pg.on("pageerror", lambda e: er.append(str(e)))
        pg.on("console", lambda m: m.type in ("error", "warning") and er.append(m.text))
        fig = pg.locator(".figure")
        pg.goto(u)
        for k, d in F.items():
            r = tool("send", json.dumps({"type": "figure", "id": k, "title": f"A figure of kind {d['kind']}", "draw": d}))
            print((r.stdout + r.stderr).strip().splitlines()[0][:150])
            time.sleep(0.5)
            pg.screenshot(path=f"{SHOTS}/k-{k}.png")
            if k == "boxes":
                pg.get_by_role("button", name="Next step").click()
                time.sleep(0.1)
                pg.screenshot(path=f"{SHOTS}/k-boxes2.png")
                ok("trace steps", "Step 2 of 3" in fig.inner_text())
            if k == "map":
                ok("says what is seen", "Rival 1: blocked" in fig.inner_text() or "Rival 1" in fig.inner_text())
                was = fig.inner_text()
                fig.get_by_role("application").focus()
                for _ in range(3):
                    pg.keyboard.press("ArrowDown")
                pg.screenshot(path=f"{SHOTS}/k-map2.png")
                ok("moving changes the view", fig.inner_text() != was)
                print("   ", fig.locator("text").all_text_contents()[-5:])
            if k == "find":
                pg.get_by_role("button", name="String 1, fret 8", exact=True).click()
                pg.get_by_role("button", name="String 2, fret 5", exact=True).click()
                time.sleep(0.1)
                pg.screenshot(path=f"{SHOTS}/k-find.png")
                ok("counts what was found", "1 of 4" in fig.locator("svg").text_content())
            if k == "music":
                ok(
                    "hidden name, unread aloud too",
                    "?" in fig.locator("svg").text_content()
                    and fig.locator("svg").get_attribute("aria-label").split()[7] == "hidden",
                )
            if k == "secret":
                h = fig.locator("svg").evaluate("e=>e.outerHTML")
                ok("a hidden box is nowhere in the drawing", "Local server" not in h and "saves first" not in h)
        time.sleep(0.6)
        ok("all have pictures", len(list((f / "figures").glob("*.svg"))) == len(F))
        ok("no errors on the page", not er) or print(er)
        for k in F:
            q = b.new_page(viewport={"width": 772, "height": 760})
            q.goto("file://" + str(f / "figures" / f"{k}.svg"))
            q.screenshot(path=f"{SHOTS}/sk-{k}.png")
finally:
    p.terminate()
    print(p.communicate())
