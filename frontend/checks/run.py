"""Runs every browser check. With names, only those: `python3 frontend/checks/run.py kinds article`."""

import subprocess
import sys
from pathlib import Path

here = Path(__file__).parent
names = sys.argv[1:] or ["lesson", "connection", "helps", "coming_back", "kinds", "article", "custom", "looks"]
bad = []
for name in names:
    print(f"== {name}", flush=True)
    if subprocess.run([sys.executable, str(here / f"{name}.py")]).returncode:
        bad.append(name)
print("FAILED: " + ", ".join(bad) if bad else "all browser checks passed")
sys.exit(bool(bad))
