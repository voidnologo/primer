# Continuation — fast resume

> Lean pointer for picking up primer dev. Read first at `session-start`. Kept short and current; history lives in `sessions/` and `DECISIONS.md`.

**Project:** primer — adaptive Primer-style learning system. Class/instance: public core (engine) + private per-user data repo (profile + lessons).

**Engine:** v0.11.0. Nine Python test suites under `tools/`, eight browser checks under `frontend/checks/`, all green.

## Last session (5) — lessons moved to the browser

Proposal 0006 went from an idea to nearly all of its steps built. `/primer` alone opens a front page. A lesson is a conversation beside a figure panel, saved before it is shown, resumable from any session or machine, and ends in a checked article. Seven built-in figure kinds, including 3D models, plus custom ones built mid-lesson. Dark and light looks. Record: `sessions/session-5-notes.md`. Decisions: D-0034 to D-0041.

**One real lesson has been completed in the browser, but on the plain step 1 page.** It was a 27-minute tabletop RPG lesson, resumed from an unfinished terminal one, on one machine in Brave. Every reply came through, and saving, syncing and finishing worked. The learner found it cleaner than the terminal: Claude's working was hidden, so it was easier to focus, and waits were fine. Lists, bold, indents and clear paragraphs helped a lot.

**The page as it is now, with figures, plan and front page, has not taught a real lesson.** Scripts with placeholder text have driven it end to end. Treat claims about its teaching quality as unproven.

**Since then:** in that lesson the page failed its first connection and stayed on "Disconnected" until a reload. The cause was never found. The page now reconnects by itself and says what went wrong (#38). It then gained (D-0041): one lasting address per machine, a note when Claude has stepped away, a button to a question that is out of sight, hints, clickable explained words, "I'm guessing" and "I'm sure", larger sums and diagrams, short lessons that start at the top, and gentle motion. None of these has met a real lesson yet.

## Next up

**1. Teach one real lesson on the current page** (step 5). The maintainer wants the core of *Coriolis: The Third Horizon* (not *The Great Dark*), as a player: dice pools, odds, praying, turn order, actions. Cover and zones come in a later lesson. Watch for:

- Does the tutor read `browser.md` and choose figures unprompted? Session 4's worst finding was a visual layer that worked and was never used (F-15).
- Does it stop often enough, and send a `plan` once agreed?
- Do hints help without giving the answer away? Do the "guessing" and "sure" marks get used, and does the tutor act on them?
- Does the wait loop hold? A session waits nine minutes at a time, and three waits end the turn.
- Close the terminal mid-question, then resume on the other machine. **This is also the only macOS test there is:** CI has none, by choice.
- Is the article worth rereading in ten to fifteen minutes? No script can tell.
- Brave: `connection.py` passes there with a clean profile. The other checks haven't been run in it: `PRIMER_BROWSER=/path/to/brave python3 frontend/checks/run.py`.

Fix what that shows before adding anything.

**2. Show the maintainer the five newest figure kinds** (`boxes`, `map`, `fretboard`, `notation`, `model`) and the light look. `frontend/checks/kinds.py` and `looks.py` save pictures of all of them; set `PRIMER_SHOTS` to choose where. He approved the look of the odds and turn order figures, not these.

**3. Then step 7b:** make the browser the default and retire the old graphics and full terminal lessons. Not before step 1 succeeds; it removes the working fallback.

Older items, from Session 4 and earlier, are in `pending-tasks.md` and were not touched this session.

## How this maintainer works

- **Agree first, then build.** Discuss and ask before designing anything new; write requirements and plans once aligned. Small fixes he reports can go straight in.
- He doesn't write JavaScript and is a visual learner. Show pictures or something to click, not code. Two or three options with a recommendation work well.
- **Build tools, not lessons.** Use placeholder scenarios; don't spend tokens teaching something he isn't taking.
- One pull request per step. He merges. Branch from fresh `main`: squash merges make stacked branches conflict.
- Commit and push as you go.

## Working on the page

```bash
cd frontend && npm ci && npm run check && npm run build     # commit the built files too; CI compares them
python3 frontend/checks/run.py                              # needs: pip install playwright && playwright install chromium
```

Where things are: `frontend/README.md` (page, adding a figure kind), `tools/primer_lesson.py` (server and commands), `tools/primer_figures.py` (figure facts), `primer/browser.md` (what the tutor reads).

## Don't re-litigate

`DECISIONS.md` is settled; touch it only with new evidence. For the browser work: the page attaches to the learner's own Claude Code session, not the Agent SDK (**D-0034**, because of sign-in rules); the record is written before anything is shown (**D-0034**); numbers live in Python, once (**D-0036**); custom figures run sealed and rely on site isolation (**D-0039**).

**Class-level lessons that keep recurring:**

- Tests written from the code agree with the code. Write them from the promise (D-0029). This session: a hidden answer was read out by the screen-reader label.
- A capability can be correct, documented and never used, because the cheaper option reads as good enough (F-15).
- Test the thing that should fail. Trying to break custom figures found that one hang stalled every later figure.
- New machinery assumes a fresh instance; the gap shows at adoption.
