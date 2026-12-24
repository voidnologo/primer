"""The front page and a whole lesson: picking, replying, early typing, reloading, switching, finishing."""

import json, os, subprocess, sys, time, tempfile, threading
from pathlib import Path
from common import SHOTS, T, launch, ok, two_machines

root = Path(tempfile.mkdtemp())
a, _ = two_machines(root)
env = {**os.environ, "XDG_CACHE_HOME": str(root / "c")}


def tool(*x, text=None, s="one"):
    return subprocess.run(
        [sys.executable, T, "--data-dir", str(a), "--session", s, *x], capture_output=True, text=True, env=env, input=text
    )


def bg(*x):
    out = {}
    t = threading.Thread(target=lambda: out.update(r=tool(*x)))
    t.start()
    return lambda: (t.join(30), out["r"])[1]


def send(*s, t="0"):
    r = tool("send", "-", "--timeout", t, text=json.dumps(s))
    assert r.returncode in (0, 75), r
    return r


def serve(*x, s="one"):
    p = subprocess.Popen(
        [sys.executable, T, "--data-dir", str(a), "--session", s, "serve", *x],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=env,
    )
    return p, p.stdout.readline().split()[1], p.stdout.readline()


say = lambda t: {"type": "say", "text": t}
stop = lambda i, p: {"type": "stop", "id": i, "prompt": p}
# older things on the shelf
for d, n, t in [
    ("distributed-systems", "2026-11-20-consensus-and-raft", "Consensus and Raft"),
    ("docker", "2026-12-02-image-layers", "What an image layer is"),
]:
    (a / "lessons" / d).mkdir(parents=True, exist_ok=True)
    (a / "lessons" / d / f"{n}.md").write_text(
        f'# {t}\n\n<!--primer-figure {{"x":1}} -->\nA cluster agrees by **majority**. One machine leads.\n\n## Why a majority\n\nAny two majorities share a machine.\n\n| Machines | Majority |\n|---|---|\n| 3 | 2 |\n| 5 | 3 |\n\n```python\nassert votes > len(cluster) // 2\n```\n\n> Quoted.\n\n<script>alert(1)</script>\n'
    )
(a / "learner").mkdir(exist_ok=True)
(a / "learner/review-queue.md").write_text(
    "## Prompts\n"
    + "\n".join(f"- due:2026-01-0{i} | int:1 | ef:2.50 | reps:0 | docker | Q:: q{i} | A:: a{i}" for i in range(1, 5))
    + "\n"
)
p0, _, _ = serve("--domain", "bass", "--title", "Intervals", s="old")
tool(
    "send",
    "-",
    "--timeout",
    "0",
    text=json.dumps([say("A fifth is seven semitones."), stop("b1", "How far is it from A up to E?")]),
    s="old",
)
p0.terminate()
p0.wait()
p, u, l = serve()
print(l.strip())
with launch() as b:
    pass
    pg = b.new_page(viewport={"width": 1440, "height": 900})
    er = []
    pg.on("pageerror", lambda e: er.append(str(e)))
    pg.on("console", lambda m: m.type in ("error", "warning") and er.append(m.text))
    shot = lambda n: pg.screenshot(path=f"{SHOTS}/{n}.png")
    foc = lambda: pg.evaluate("document.activeElement.getAttribute('aria-label')")
    box = pg.get_by_label("Your reply")
    pg.goto(u)
    pg.get_by_text("Your articles").wait_for()
    pg.get_by_text("Raft").wait_for()
    shot("front")
    pg.get_by_text("Consensus and Raft").click()
    pg.get_by_text("Any two majorities").wait_for()
    shot("article")
    ok(
        "no comment or script in article",
        "primer-figure" not in pg.content() and "alert(1)</script>" not in pg.locator("article").inner_html(),
    )
    pg.get_by_text("Back to your lessons").click()
    w = bg("wait")
    time.sleep(0.5)
    pg.get_by_role("textbox").fill("Combat in Coriolis, I'm running it Friday")
    pg.keyboard.press("Enter")
    r = w()
    print(r.stdout.strip())
    ok("Claude heard the pick", "Friday" in r.stdout)
    pg.get_by_text("Getting your lesson").wait_for()
    shot("getting")
    print(tool("open", "--domain", "rpg", "--title", "Coriolis combat").stdout.strip())
    pg.get_by_role("heading", name="Coriolis combat").wait_for()
    shot("empty")
    w = bg(
        "send",
        json.dumps(
            [
                {"type": "plan", "parts": ["Dice pools", "Your odds", "Cover", "Zones", "Turn order"], "now": "Your odds"},
                say("Every die you roll has a one in six chance of a six. **Six dice** give you a 67% chance of at least one."),
                stop("s1", "You rush the shot and lose two dice. What happens to your chance?"),
            ]
        ),
    )
    pg.get_by_text("You rush").wait_for()
    shot("plain")
    ok("cursor in box", foc() == "Your reply")
    pg.keyboard.type("I lose a third of the dice, so a third of the chance? About 45%.")
    pg.keyboard.press("Enter")
    r = w()
    ok("reply heard", "a third" in r.stdout)
    pg.locator(".reply").wait_for()
    time.sleep(0.2)
    shot("thinking")
    ok("box still focused and empty", foc() == "Your reply" and box.input_value() == "")
    pg.keyboard.type("early ")
    w = bg(
        "send",
        json.dumps(
            [
                say(
                    "Good instinct, but it falls less than that, to **52%**. The first few dice do most of the work, so losing the last two hurts less than you’d expect."
                ),
                {
                    "type": "working",
                    "title": "Lose two dice, keep most of your chance",
                    "lines": [["67%", "at least one six with six dice"], ["−15", "for the two dice you lose"]],
                    "result": ["52%", "at least one six with four dice"],
                },
                stop("s2", "Now you have eight dice and lose two. Is that better or worse than losing two from six?"),
            ]
        ),
    )
    pg.get_by_text("Now you have eight").wait_for()
    time.sleep(0.3)
    shot("lesson")
    ok("early typing kept", box.input_value() == "early ")
    pg.keyboard.type("words")
    time.sleep(0.6)
    pg.reload()
    pg.get_by_text("Now you have eight").wait_for()
    time.sleep(0.4)
    ok("draft survives reload", box.input_value() == "early words")
    box.fill("")
    pg.get_by_text("Take a side path").click()
    ok("side path starts a sentence", box.input_value().endswith("into ") and foc() == "Your reply")
    pg.keyboard.type("armor")
    ok("and cursor is at its end", box.input_value().endswith("into armor"))
    box.fill("")
    pg.get_by_text("Explain it another way").click()
    r = w()
    ok("explain again sent", "another way" in r.stdout)
    long = " ".join(["Armor soaks damage after a hit lands."] * 30)
    send(say(long), say(long), say(long), stop("s3", "Same idea, or different?"))
    pg.get_by_text("Same idea").wait_for()
    time.sleep(0.2)
    top = pg.evaluate(
        "(()=>{const t=document.querySelector('.talk').getBoundingClientRect(),r=[...document.querySelectorAll('.reply')].at(-1).getBoundingClientRect();return r.top-t.top})()"
    )
    ok(f"long answer opens at its start ({top:.0f}px)", 0 <= top < 40)
    shot("long")
    # nobody listening
    box.fill("Different.")
    pg.keyboard.press("Enter")
    pg.get_by_text("isn’t listening").wait_for(timeout=12000)
    shot("unheard")
    r = tool("wait")
    print("wait after unheard:", r.stdout.strip()[:80])
    send(say("Right."), stop("s4", "Ready for cover?"))
    pg.get_by_text("Ready for cover").wait_for()
    ok("warning gone", pg.get_by_text("isn’t listening").count() == 0)
    # change lesson midway from the front page
    pg.get_by_role("button", name="Primer", exact=True).click()
    pg.get_by_text("Also unfinished").wait_for()
    shot("front-mid")
    w = bg("wait")
    time.sleep(0.5)
    pg.get_by_role("button", name="Intervals").click()
    r = w()
    print(r.stdout.strip())
    f = r.stdout.split("--lesson ")[1].strip().strip("'")
    tool("open", "--lesson", f)
    pg.get_by_text("How far is it").wait_for()
    ok("switched lesson", True)
    print(tool("status").stdout[-170:].strip())
    w = bg("wait")
    time.sleep(0.4)
    box.fill("Seven.")
    pg.keyboard.press("Enter")
    w()
    send({"type": "recap", "items": ["A fifth is **seven** semitones.", "It is one string up, two frets along."]})
    Path(f, "README.md").write_text("# Intervals\n\nText.\n\n## Sources\n\n- A book\n")
    print(tool("finish").stdout.strip())
    pg.get_by_text("See your lessons").wait_for()
    shot("done")
    pg.get_by_text("See your lessons").click()
    pg.get_by_text("Your articles").wait_for()
    time.sleep(0.5)
    ok(
        "finished lesson is on the shelf",
        pg.locator(".rows b", has_text="Intervals").count() == 1 and pg.locator(".carry h2").inner_text() == "Coriolis combat",
    )
    time.sleep(0.3)
    r = tool("open", "--lesson", f)
    pg.get_by_role("alert").get_by_text("finished").wait_for()
    ok("trouble shown on the page", r.returncode == 1)
    tool("open", "--lesson", [l for l in tool("list").stdout.splitlines() if "folder" in l][0].split(": ")[1])
    pg.get_by_text("Ready for cover").wait_for()
    pg.set_viewport_size({"width": 390, "height": 800})
    time.sleep(0.3)
    shot("phone")
    ok("no sideways scroll", pg.evaluate("document.documentElement.scrollWidth<=innerWidth"))
    ok("no errors on the page", not er) or print(er)
p.terminate()
print(p.communicate())
