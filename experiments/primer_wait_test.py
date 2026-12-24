#!/usr/bin/env python3
"""Does a Claude Code session keep listening while a learner is away for an hour?

Throwaway test. Saves nothing outside your temp folder and touches no repository.

1. Open a terminal in any folder and start:   claude
2. Paste this line, with the real path to this file:

   Run `python3 ~/Downloads/primer_wait_test.py wait` with a 600000 ms timeout. Each time it prints
   STILL WAITING, run it again. When it prints LEARNER, tell me what it said and stop.

3. Open http://127.0.0.1:8799 in your browser. Leave it for an hour or more. Let the laptop
   sleep for part of it if that is what you would normally do.
4. Type anything in the box and press Send. Claude should answer in the terminal.
5. In another terminal run:   python3 ~/Downloads/primer_wait_test.py report
   and paste the result into the Primer chat, with a word on how full /context looks.
"""
import http.server, json, os, subprocess, sys, tempfile, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

HOME = Path(tempfile.gettempdir()) / f"primer-wait-test-{os.getuid()}"
LOG, PORT = HOME / "log.jsonl", 8799
PAGE = b"""<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width"><title>Wait test</title>
<body style="font:18px system-ui;max-width:32em;margin:3em auto;padding:0 1em"><h1>Wait test</h1>
<p>Leave this for an hour, then send something.</p><form method=post><input name=text required style="font:inherit;width:70%">
<button style="font:inherit">Send</button></form>"""


def note(kind, **more):
    HOME.mkdir(mode=0o700, exist_ok=True)
    with open(LOG, "a") as f:
        f.write(json.dumps({"t": time.time(), "kind": kind, **more}) + "\n")


def events():
    return [json.loads(x) for x in LOG.read_text().splitlines()] if LOG.exists() else []


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *_): pass

    def ok(self):
        return self.headers.get("host") == f"127.0.0.1:{PORT}" and self.headers.get("origin") in (None, f"http://127.0.0.1:{PORT}")

    def send(self, body):
        self.send_response(200 if self.ok() else 403)
        self.send_header("content-type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(body if self.ok() else b"refused")

    def do_GET(self): self.send(PAGE)

    def do_POST(self):
        body = self.rfile.read(min(int(self.headers.get("content-length") or 0), 10000)).decode()
        if self.ok():
            note("answer", text=urllib.parse.parse_qs(body).get("text", [""])[0])
        self.send(b"<p style='font:18px system-ui'>Sent. Look at the terminal.")


def up():
    try:
        urllib.request.urlopen(f"http://127.0.0.1:{PORT}", timeout=2)
        return True
    except OSError:
        return False


cmd = sys.argv[1] if len(sys.argv) > 1 else ""
if cmd == "serve":
    http.server.ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
elif cmd == "wait":
    if not up():
        LOG.unlink(missing_ok=True)
        subprocess.Popen([sys.executable, __file__, "serve"], start_new_session=True,
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    note("wait")
    end = time.time() + int(sys.argv[2] if len(sys.argv) > 2 else 540)
    while time.time() < end:
        found = [e for e in events() if e["kind"] == "answer"]
        if found:
            note("heard")
            print("LEARNER:", found[-1]["text"])
            break
        time.sleep(1)
    else:
        print("STILL WAITING")
elif cmd == "report":
    seen = events()
    waits = [e["t"] for e in seen if e["kind"] == "wait"]
    answer = next((e["t"] for e in seen if e["kind"] == "answer"), None)
    heard = next((e["t"] for e in seen if e["kind"] == "heard"), None)
    gaps = [b - a for a, b in zip(waits, waits[1:])]
    print(f"waits: {len(waits)}, over {(max(waits) - min(waits)) / 60 if waits else 0:.0f} minutes")
    print(f"longest gap between waits: {max(gaps, default=0) / 60:.1f} minutes")
    print("answer heard after:", f"{heard - answer:.0f} seconds" if heard and answer else "NOT HEARD" if answer else "no answer sent")
else:
    print(__doc__)
