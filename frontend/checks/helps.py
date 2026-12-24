"""What helps a learner along: pointing to the question, hints, words they asked about, how sure, who is listening."""

import json, os, subprocess, sys, tempfile
from pathlib import Path
from common import SHOTS, T, launch, ok, two_machines

root = Path(tempfile.mkdtemp())
a, _ = two_machines(root)
env = {**os.environ, "XDG_CACHE_HOME": str(root / "c")}
base = [sys.executable, T, "--data-dir", str(a), "--session", "one"]
p = subprocess.Popen([*base, "serve", "--domain", "rpg", "--title", "Placeholder"], stdout=subprocess.PIPE, text=True, env=env)
url = p.stdout.readline().split()[1]


def tool(*x, text=None):
    return subprocess.run([*base, *x], input=text, capture_output=True, text=True, env=env)


def send(*steps):
    r = tool("send", "-", "--timeout", "0", text=json.dumps(steps))
    assert r.returncode in (0, 75), r


say = lambda t: {"type": "say", "text": t}
stop = lambda i, q: {"type": "stop", "id": i, "prompt": q}
boxes = {
    "kind": "boxes",
    "rows": [[{"id": "a", "label": "You act"}], [{"id": "b", "label": "It works", "tone": "good"}, {"id": "c", "label": "It goes wrong", "tone": "bad"}]],
    "arrows": [{"from": "a", "to": "b"}, {"from": "a", "to": "c", "label": "sometimes"}],
}
try:
    with launch() as b:
        pg = b.new_page(viewport={"width": 1440, "height": 900})
        er = []
        pg.on("pageerror", lambda e: er.append(str(e)))
        pg.on("console", lambda m: m.type in ("error", "warning") and er.append(m.text))
        shot = lambda n: (pg.wait_for_timeout(1500), pg.screenshot(path=f"{SHOTS}/{n}.png"))
        box = pg.get_by_label("Your reply")
        top = lambda s: pg.locator(s).first.bounding_box()["y"]
        pg.goto(url)
        send(say("Overwatch lets you act **out of turn**. A `zone` is not marked in code."), stop("s1", "What would you do with Overwatch?"))
        pg.locator(".question.now").wait_for()
        shot("h-short")
        ok("a short lesson starts at the top, box right under it", top(".beats") < 130 and top("form") < 420)

        pg.get_by_role("button", name="Give me a hint").click()
        pg.locator(".reply").wait_for()
        ok("a hint is asked for in words", "Can I have a hint?" in tool("wait").stdout)

        send({"type": "term", "term": "Overwatch", "meaning": "Holding your action until **something happens**."},
             {"type": "term", "term": "zone", "meaning": "An area you can cross in one move."},
             say("Use overwatch when you hold two zones. A `zone` in code stays plain."), stop("s2", "Is overwatch free?"))
        pg.locator(".question.now .known").wait_for()
        ok("explained words can be opened, code and definitions are left alone",
           pg.locator(".beats > p .known").all_inner_texts() == ["Overwatch", "overwatch", "zones"] and pg.locator(".term .known").count() == 0)
        pg.locator(".question.now .known").click()
        meaning = pg.locator(".meaning:popover-open")
        meaning.wait_for()
        pg.wait_for_timeout(200)
        at, word = meaning.bounding_box(), pg.locator(".question.now .known").bounding_box()
        ok("beside the word", "something happens" in meaning.inner_text() and 0 < min(abs(at["y"] - word["y"] - word["height"]), abs(word["y"] - at["y"] - at["height"])) < 12)
        shot("h-term")
        pg.keyboard.press("Escape")
        ok("and closed again", meaning.count() == 0)

        box.fill("No, it costs an action.")
        sure = pg.get_by_role("button", name="I’m guessing")
        sure.click()
        ok("marked, not sent", sure.get_attribute("aria-pressed") == "true" and pg.locator(".reply").count() == 1)
        box.press("Enter")
        pg.get_by_text("You were guessing").wait_for()
        ok("the tutor hears it was a guess", "that was a guess" in tool("wait").stdout)

        long = " ".join(["Armor soaks damage after a hit lands."] * 30)
        send({"type": "figure", "id": "b", "title": "Acting is a gamble", "draw": boxes}, say(long), say(long), stop("s3", "Same idea, or different?"))
        below = pg.get_by_role("button", name="Question below")
        below.wait_for()
        ok("the mark does not carry over", sure.get_attribute("aria-pressed") == "false")
        shot("h-below")
        below.click()
        pg.wait_for_timeout(900)
        talk, q = pg.locator(".talk").bounding_box(), pg.locator(".question.now").bounding_box()
        ok("it goes to the question, then leaves", q["y"] + q["height"] <= talk["y"] + talk["height"] + 1 and below.count() == 0)
        ok("ready to type", box.evaluate("e => e === document.activeElement"))
        shot("h-boxes")

        # Nobody is waiting, and the learner has not answered yet.
        ok("a pause between waits says nothing", pg.get_by_text("stepped away").count() == 0)
        pg.get_by_text("Claude has stepped away").wait_for(timeout=45000)
        shot("h-away")
        w = subprocess.Popen([*base, "wait"], stdout=subprocess.PIPE, text=True, env=env)
        pg.get_by_text("Claude has stepped away").wait_for(state="detached")
        ok("gone once someone listens", True)
        box.fill("Different.")
        box.press("Enter")
        w.communicate(timeout=15)

        send({"type": "working", "title": "Lose two dice, keep most of your chance",
              "lines": [["67%", "at least one six with six dice"], ["−15", "for the two dice you lose"]],
              "result": ["52%", "at least one six with four dice"]}, stop("s4", "Why so little?"))
        pg.locator(".figure .working").wait_for()
        shot("h-sum")
        ok("the sum fits its panel", pg.locator(".figure").evaluate("e => e.scrollWidth <= e.clientWidth && e.scrollHeight <= e.clientHeight"))
        pg.set_viewport_size({"width": 390, "height": 800})
        shot("h-phone")
        ok("no sideways scroll", pg.evaluate("document.documentElement.scrollWidth <= innerWidth"))
        still = b.new_context(reduced_motion="reduce").new_page()
        still.goto(url)
        still.locator(".beats > *").first.wait_for()
        ok("no motion for those who ask for none", still.locator(".beats > *").first.evaluate("e => getComputedStyle(e).animationName") == "none")
        ok("no errors on the page", not er) or print(er)
finally:
    p.kill()
