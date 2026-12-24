"""What the browser checks share. They drive the real server and page, with a script in the tutor's place."""

import atexit
import contextlib
import os
import sys
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright

TOOLS = Path(__file__).resolve().parents[2] / "tools"
sys.path.insert(0, str(TOOLS))
from test_primer_sync import two_machines  # noqa: E402,F401

T = str(TOOLS / "primer_lesson.py")
SHOTS = os.environ.get("PRIMER_SHOTS") or tempfile.mkdtemp(prefix="primer-shots-")
Path(SHOTS).mkdir(parents=True, exist_ok=True)
failed = []


def ok(what, passed):
    print("ok  " if passed else "FAIL", what, flush=True)
    if not passed:
        failed.append(what)
    return passed


@contextlib.contextmanager
def launch():
    """Chromium, or the browser named in PRIMER_BROWSER."""
    with sync_playwright() as p:
        # Playwright switches off site isolation, which desktop browsers have on. Custom figures rely on it:
        # without it, one that never stops running freezes the lesson with it.
        yield p.chromium.launch(executable_path=os.environ.get("PRIMER_BROWSER") or None, args=["--site-per-process"])


@atexit.register
def report():
    print(f"pictures: {SHOTS}")
    if failed:
        print(f"{len(failed)} FAILED")
        os._exit(1)
