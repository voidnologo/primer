"""The connection fails in each way it can: the page says which, and comes back by itself when it can."""

import json, os, subprocess, sys, tempfile
from pathlib import Path
from common import T, launch, ok, two_machines

root = Path(tempfile.mkdtemp())
a, _ = two_machines(root)
env = {**os.environ, "XDG_CACHE_HOME": str(root / "c")}
base = [sys.executable, T, "--data-dir", str(a), "--session", "one"]
p = subprocess.Popen([*base, "serve", "--domain", "rpg", "--title", "Odds"], stdout=subprocess.PIPE, text=True, env=env)
url = p.stdout.readline().split()[1]


def send(*steps):
    subprocess.run([*base, "send", "-", "--timeout", "0"], input=json.dumps(steps), capture_output=True, text=True, env=env)


send({"type": "say", "text": "First words.\n\n- one\n- **two**\n  - inside two"}, {"type": "stop", "id": "s1", "prompt": "Ready?"})
try:
    with launch() as b:
        # The first try fails, as it once did in Brave: no reload needed.
        pg = b.new_page()
        status = pg.locator("header [role=status]")
        tries = []
        pg.route("**/events*", lambda r: (tries.append(1), r.abort() if len(tries) == 1 else r.continue_()))
        pg.goto(url)
        pg.get_by_text("Reconnecting").wait_for()
        pg.get_by_text("First words.").wait_for(timeout=8000)
        ok("a failed first load heals itself", len(tries) == 2 and "Saved" in status.inner_text())
        ok("lists nest and bold shows", pg.locator(".beats li li").count() == 1 and pg.locator(".beats li strong").count() == 1)

        # Primer answers but the stream never opens.
        pg2 = b.new_page()
        broken = [True]
        pg2.route("**/events*", lambda r: r.abort() if broken[0] else r.continue_())
        pg2.goto(url)
        pg2.get_by_text("Primer is running").wait_for(timeout=15000)
        broken[0] = False
        pg2.get_by_text("First words.").wait_for(timeout=15000)
        ok("a blocked connection is named, then recovers", pg2.get_by_text("Primer is running").count() == 0)
        pg2.close()

        pg3 = b.new_page()
        asked = []
        pg3.on("request", lambda r: "/events" in r.url and asked.append(1))
        pg3.goto(url.split("#")[0] + "#old")
        pg3.get_by_text("This link is out of date").wait_for()
        pg3.wait_for_timeout(2500)
        ok("an old link is named and not retried", len(asked) == 1)
        pg3.close()

        pg.get_by_label("Your reply").fill("half typed")
        p.terminate()
        p.wait()
        pg.get_by_text("reach Primer").wait_for(timeout=15000)
        ok("a stopped server is named, and the page keeps what it had",
           pg.get_by_text("First words.").is_visible() and pg.get_by_label("Your reply").input_value() == "half typed")

        # Started again, perhaps by another session: the tab left open finds it.
        base[base.index("one")] = "two"
        folder = next((a / "lessons" / "rpg").iterdir())
        p = subprocess.Popen([*base, "serve", "--lesson", str(folder)], stdout=subprocess.PIPE, text=True, env=env)
        ok("a restart keeps the same link", p.stdout.readline().split()[1] == url)
        pg.get_by_text("reach Primer").wait_for(state="detached", timeout=20000)
        ok("and the open tab carries on, words and all", pg.get_by_label("Your reply").input_value() == "half typed")
        pg.keyboard.press("Enter")
        pg.locator(".reply").wait_for()
finally:
    p.kill()
