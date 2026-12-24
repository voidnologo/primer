# Session 5: Lessons move to the browser

**Date:** 2026-12-24
**Goal:** Replace full terminal lessons with a graphical page, keeping Claude Code as the tutor.
**Pull requests:** #30 to #36, then the one that adds models and the light look.

## Overview

The maintainer wanted lessons with real graphics, a clear place to type and scroll-back, without losing what the terminal gave for free: lessons that are files, readable on GitHub, and never lost. The session began by building too early. He stopped it, asked for interactive design first, and that became the working rule: discussion, then requirements, then architecture, then code (Proposal 0006).

All of 0006 is now built except teaching a real lesson (step 5) and retiring the old terminal path (7b).

## Changes made

**Record, resume, sync (step 1).** `primer_lesson.py` serves a local page and drives it from the learner's own session. Every step is flushed to `notes/lesson.jsonl` first. Any session can resume from the record and the tutor's notes. Two machines that diverge keep both copies. Fixed an older bug on the way: a commit whose push failed was never pushed again.

**The page (step 2).** React, built to one committed file. "Night table" was chosen from three mockups. The cursor stays in the reply box, early typing is kept, and long answers open at their start. A reply sent while no session is listening is held, and the page says so.

**Figures (steps 3 and 7a).** `dice-odds`, `turn-order`, `boxes`, `map`, `fretboard`, `notation`. Each can hide an answer until revealed, be linked to again, be redrawn with only a change (`like`), be graded, and leaves an SVG and a CSV.

**The article (step 4).** `primer/article.md` guides it. `primer_article.py` stops a lesson from finishing with broken pictures, no sources, or a word the learner asked about left unexplained.

**Custom figures (step 6).** Written by a background helper, tried on the open page, run in a sealed frame, kept privately, offered back by pull request.

**Models and the light look (step 8).** Added at the end, when the maintainer asked for them. `model` turns, comes apart, slides through its print layers and marks what needs support. Drawn as SVG with no 3D library.

**Browser checks.** `frontend/checks/` drives the real server and page with a script as the tutor. Runs in CI.

## Key design decisions

D-0034 to D-0040 in `DECISIONS.md`.

## What went wrong, and what it taught

- **Built before agreeing.** Cost a throwaway prototype. Parts were reused from `experiment/browser-page`.
- **A method named `finish`** overrode one in Python's own request handler that runs after every request, so viewing a page could have ended the lesson. Tests now fail on any server error output.
- **Wrong odds in a mockup.** It said praying after a miss gives 77%. That is the chance before rolling; after a miss it is 52%. Caught before it was built, and the reason numbers are now worked out in one place and printed for the tutor.
- **Hidden answers leaked** through screen-reader labels. Found by rereading F-06.
- **A T shape was called printable.** Only the middle of each underside was tested, and the middle was the part resting on the post. Found by trying the example a slicer lesson would use first.
- **One stuck custom figure stalled the rest.** Each now gets its own address.
- **Stacked pull requests conflicted** after a squash merge.
- **macOS CI runners** were often unavailable, so the job was removed. The one full run took five minutes, probably from a slow name lookup, since fixed. **That fix has not been confirmed on a Mac.** If `/primer` is slow to start there, look at `server_bind` first.

## Not tested

- A real lesson, taught by a session that has only read the guides.
- Brave, Firefox, Safari, macOS.
- A session left waiting for an hour. The script is `experiments/primer_wait_test.py` on `experiment/browser-page`.
- A helper writing a custom figure from `custom-figures.md` alone. An earlier trial built a sight-line map in 80 seconds under a similar contract.
- The `gh` steps for contributing a figure.
- Whether any article is good.

## Drift check

- **Goals served:** 1 and 5 (figures to try, asked-about words followed into the article, reviews on the front page), 3 (a page instead of a terminal), 4 (`offer` shows everything before anything is public).
- **Self-contained:** holds. Python and a browser. Node only for people changing the page.
- **Privacy:** holds. Lessons, custom figures and grades stay in the private repo.
- **Productive struggle:** at risk, not broken. A panel of finished figures makes it easy to show before asking. `hide` and `reveal` exist for this. Watch whether the tutor uses them.
- **Currency:** unchanged. The article has to cite sources, but nothing checks that the discovery pass ran for a browser lesson.

## Next session

See `continuation.md`. In short: teach one real lesson, then fix what it shows.

`experiment/browser-page` holds prototypes and trials for reference. It can be deleted once step 5 is done.
