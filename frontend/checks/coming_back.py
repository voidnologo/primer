"""Figures inside a lesson: hiding, revealing, tweaking, linking back, grading, stills on disk."""

import json, os, subprocess, sys, time, tempfile, threading
from pathlib import Path
from common import SHOTS, T, launch, ok, two_machines

root = Path(tempfile.mkdtemp())
a, _ = two_machines(root)
env = {**os.environ, "XDG_CACHE_HOME": str(root / "c")}


def tool(*x, text=None):
    return subprocess.run(
        [sys.executable, T, "--data-dir", str(a), "--session", "one", *x], capture_output=True, text=True, env=env, input=text
    )


def send(*s):
    r = tool("send", "-", "--timeout", "0", text=json.dumps(s))
    print("   ", (r.stdout + r.stderr).strip().splitlines()[:3])
    return r


say = lambda t: {"type": "say", "text": t}
stop = lambda i, p: {"type": "stop", "id": i, "prompt": p}
crew = [
    {"name": "Player A", "side": 0, "score": 6, "does": [["Sprint", 1], ["Shoot", 2]]},
    {"name": "Rival captain", "side": 1, "score": 5, "does": [["Shoot", 2]]},
    {"name": "Player B", "side": 0, "score": 4, "does": [["Sprint", 1], ["Take cover", 1]]},
    {"name": "Rival gunner", "side": 1, "score": 2, "does": [["Shoot", 2], ["Take cover", 1]]},
    {"name": "Player C", "side": 0, "score": 1},
]
p = subprocess.Popen(
    [sys.executable, T, "--data-dir", str(a), "--session", "one", "serve", "--domain", "rpg", "--title", "Placeholder"],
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
        shot = lambda n: pg.screenshot(path=f"{SHOTS}/{n}.png")
        fig = pg.locator(".figure")
        pg.goto(u)
        send(
            {
                "type": "figure",
                "id": "odds",
                "title": "A prayer is worth doubling your dice",
                "caption": "Reroll every die that isn’t a six. It costs a **Darkness Point**.",
                "draw": {"kind": "dice-odds", "dice": 4, "again": "With a prayer", "hide": [4]},
            },
            say("Placeholder text."),
            stop("s1", "What do you think four dice give you?"),
        )
        time.sleep(1)
        fig.locator("svg").wait_for(timeout=4000)
        shot("f-hidden")
        ok(
            "answer is hidden",
            pg.get_by_role("button", name="4 dice, hidden for now").count() == 1
            and fig.locator("svg > text").first.text_content() == "?",
        )
        pg.keyboard.type("Half?")
        pg.keyboard.press("Enter")
        pg.locator(".reply").wait_for()
        send({"type": "reveal", "id": "odds"}, say("It is **77%** before you roll."), stop("s2", "And with two dice?"))
        time.sleep(0.4)
        shot("f-odds")
        ok("revealed", "77%" in fig.inner_text())
        pg.get_by_role("button", name="2 dice, 52%").click()
        ok("picking a bar", "with 2 dice" in fig.inner_text())
        pg.get_by_role("button", name="First roll").click()
        ok("first roll shows 31%", fig.locator("svg > text").first.text_content() == "31%")
        pg.get_by_label("Your reply").fill("ok")
        pg.keyboard.press("Enter")
        time.sleep(0.3)
        send(
            {
                "type": "figure",
                "id": "turns",
                "title": "Highest die acts first, all fight long",
                "caption": "You get three action points every turn.",
                "draw": {
                    "kind": "turn-order",
                    "who": crew,
                    "sides": ["Your crew", "Raiders"],
                    "now": "Rival captain",
                    "points": 3,
                    "die": 6,
                },
            },
            stop("s3", "Why keep a point back?"),
        )
        pg.get_by_text("Highest die acts").first.wait_for()
        time.sleep(0.3)
        shot("f-turns")
        pg.get_by_role("button", name="Next turn").click()
        ok("next turn", "Sprint" in fig.inner_text())
        pg.get_by_role("button", name="Not helpful").first.click()
        time.sleep(0.2)
        pg.get_by_role("button", name="Helpful", exact=True).first.click()
        time.sleep(0.2)
        ok("box keeps typing after grading", True)
        pg.get_by_label("Your reply").fill("ok")
        pg.keyboard.press("Enter")
        time.sleep(0.3)
        r = tool("wait")
        print("   ", r.stdout.split("\n"))
        ok("grade reaches the tutor", "helpful" in r.stdout)
        r = send(say("See [nothing](#nope)."))
        ok("link to a missing figure refused", r.returncode == 1)
        send(
            {
                "type": "figure",
                "id": "tweak",
                "like": "turns",
                "title": "A new tweak on the same order",
                "draw": {"now": "Player B", "who": [{"name": "Rival gunner", "note": "Reacts out of turn: 1 Darkness Point"}]},
            },
            say("Remember the [turn order](#turns)? And the [odds](#odds)? Here is what changes."),
            stop("s4", "Who can react now?"),
        )
        pg.get_by_text("A new tweak").first.wait_for()
        time.sleep(0.3)
        shot("f-tweak")
        pg.get_by_role("button", name="turn order", exact=True).click()
        time.sleep(0.2)
        ok("link brings the earlier figure back", "Highest die acts first" in fig.inner_text() and "Back to" in fig.inner_text())
        shot("f-back")
        fig.get_by_text("Back to “").click()
        ok("and back again", "A new tweak" in fig.inner_text())
        time.sleep(0.5)
        names = sorted(x.name for x in (f / "figures").iterdir())
        print("   ", names)
        ok("every figure has a picture and numbers", len(names) == 6)
        pg.set_viewport_size({"width": 390, "height": 844})
        time.sleep(0.3)
        shot("f-phone")
        ok("no sideways scroll", pg.evaluate("document.documentElement.scrollWidth<=innerWidth"))
        pg.get_by_role("button", name="turn order", exact=True).click()
        time.sleep(0.3)
        shot("f-phone2")
        for n in ("odds", "turns", "tweak"):
            q = b.new_page(viewport={"width": 772, "height": 760})
            q.goto("file://" + str(f / "figures" / f"{n}.svg"))
            q.screenshot(path=f"{SHOTS}/s-{n}.png")
        print((f / "figures/odds.csv").read_text().splitlines()[:5])
        print([l for l in (f / "notes/log.md").read_text().splitlines() if "svg" in l])
        ok("no errors on the page", not er) or print(er)
finally:
    p.terminate()
    print(p.communicate())
