"""The end of a lesson: asked-about words, the checks before finishing, reading the article."""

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


def send(*s):
    r = tool("send", "-", "--timeout", "0", text=json.dumps(s))
    assert r.returncode in (0, 75), r
    return r


fill = "Filler sentence that stands in for real teaching and runs on for a while. " * 6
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
        shot = lambda n, **k: pg.screenshot(path=f"{SHOTS}/{n}.png", **k)
        pg.goto(u)
        send(
            {
                "type": "figure",
                "id": "odds",
                "title": "A second try is worth doubling your dice",
                "draw": {"kind": "dice-odds", "dice": 4, "again": "Try again"},
            },
            {"type": "term", "term": "Overwatch", "meaning": "Holding your shot until **someone moves**, instead of firing now."},
            {"type": "stop", "id": "s1", "prompt": "Placeholder question?"},
        )
        pg.locator(".term").wait_for()
        time.sleep(0.3)
        shot("e-term")
        pg.get_by_label("Your reply").fill("ok")
        pg.keyboard.press("Enter")
        time.sleep(0.3)
        send({"type": "recap", "items": ["Filler point one.", "Filler point two."]})
        pg.get_by_text("writing your article").wait_for()
        shot("e-writing")
        (f / "README.md").write_text(
            f"# How a placeholder works\n\n{fill}\n\n![Chance by dice](figures/odd.svg)\n\n## Open threads\n\n- x\n"
        )
        r = tool("finish")
        print(r.stdout + r.stderr)
        ok("refused, with reasons", r.returncode == 1 and r.stdout.count("FIX") == 4)
        (f / "README.md").write_text(
            f"# How a placeholder works\n\n{fill}\n\nTo go on *overwatch* is to hold your shot.\n\n## The first few dice do most of the work\n\n{fill}\n\n![Chance of a six with one to eight dice](figures/odds.svg)\n\n{fill}\n\n## Sources\n\n- [Placeholder](https://example.com), for the filler.\n"
        )
        r = tool("check")
        print(r.stdout.strip())
        ok("passes", r.returncode == 0)
        r = tool("finish")
        print(r.stdout.strip() + r.stderr)
        pg.get_by_text("Read your article").click()
        pg.get_by_role("heading", name="How a placeholder works").wait_for()
        time.sleep(0.3)
        shot("e-article", full_page=True)
        fig = pg.locator(".reader figure")
        fig.get_by_role("button", name="2 dice, 52%").click()
        ok("figure in the article still works", "with 2 dice" in fig.inner_text())
        pg.get_by_role("button", name="Primer", exact=True).click()
        pg.get_by_text("min read").wait_for()
        shot("e-shelf")
        pg.get_by_role("button", name="How a placeholder").click()
        ok("opens from the shelf", pg.locator(".reader").count() == 1)
        pg.get_by_text("Back to your lessons").click()
        ok("and back", pg.get_by_text("Your articles").count() == 1)
        ok("no errors on the page", not er) or print(er)
finally:
    p.terminate()
    print(p.communicate())
