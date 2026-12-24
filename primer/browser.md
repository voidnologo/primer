# Lessons in the browser

Read this when the learner runs `/primer` with nothing after it, asks for a lesson in the browser, or picks up one that began there. It changes where the lesson happens, **not how it is taught**: `lesson-protocol.md` runs as written.

This is being built in steps (`docs/engineering/proposals/0006-browser-lessons.md`). Until a real lesson has been taught this way, `/primer <topic>` still teaches in the terminal unless the learner asks for the browser.

`P` below is `python3 ${CLAUDE_SKILL_DIR}/tools/primer_lesson.py --session <ID>`, with the session ID given in SKILL.md under *This session*. It is how the learner gets back to this exact conversation later, so always pass it.

## Starting

Run this one **in the background**. It brings in lessons from the learner's other machine, then prints a link. Give the learner the link, then run `wait`. The link is the same every time on this machine, so a tab they left open reconnects by itself. Give them the link anyway: if another page is already using it, this one gets its own.

```bash
P serve
```

The front page shows unfinished lessons, finished articles, questions due for review, and a box for something new. `wait` returns what they picked, and `open` puts it on the page they are already looking at:

| `wait` prints | Do this |
|---|---|
| `something new: …` | Choose a domain and a short title. `P open --domain rpg --title "Coriolis combat"` **straight away**, so they see it was heard. Then prepare, and send your plan as the first thing they read, ending on a stop so they can change it |
| `unfinished lesson` | `P open --lesson <folder>`, then *Picking one back up* from step 2 |
| `the questions due for review` | `P open --domain review --title "Review"`, then run SKILL.md's `/primer review` as one stop per question. It leaves no article, so `finish` after the recap |

If you already know the topic, skip the front page: `P serve --domain rpg --title "Coriolis combat"`.

**They can go back to the front page and pick something else at any time.** So any `send` or `wait` may return a pick, alone or with a reply. The lesson you were in is saved. Update its notes if you still can (`notes` writes to the open lesson, so before `open`), then follow the pick.

## Teaching

The learner is looking at the page, so prose written in the terminal reaches nobody. Everything goes through `send`. Use standard input so apostrophes survive:

```bash
P send - <<'EOF'
[{"type":"say","text":"Cover makes you harder to hit."},
 {"type":"stop","id":"cover-1","prompt":"What do you think happens to it when you move?"}]
EOF
```

| Step | Fields |
|---|---|
| `say` | `text` |
| `working` | `title`, `lines` (pairs, such as `["+10", "two strings over"]`), `result` (one pair). A sum or a short comparison, shown large beside the conversation |
| `plan` | `parts` (2 to 7 names, 24 letters at most), `now` (one of them). The path across the top of the page |
| `figure` | `id`, `title`, `draw`, and optionally `caption` and `like`. See *Figures* |
| `term` | `term`, `meaning`. Send it whenever they ask what a word means. It stands out on the page, they can click the word to see it again wherever it comes up later, and the article has to explain it |
| `reveal` | `id` of a figure. Uncovers what its `hide` held back |
| `stop` | `id`, `prompt`. Hands the turn to the learner |
| `recap` | `items` |

- **Send a `plan` once the learner has agreed to it,** and again each time you move to the next part or the route changes. Name subjects, never conclusions: "Cover", not "Cover adds to armor".
- **Write in Markdown.** Text, prompts and recap items take emphasis, lists, tables and code. `**Bold**` is lit in yellow, so keep it for the one term or number that matters in that step. Raw HTML and pictures don't show; send a `figure`.
- **Use `working` for numbers the learner should see build up.** It fills the big panel until the next one, so title it with the point it makes.
- **Teach a little, then stop.** End every `send` on a `stop`. The learner can only speak at one, so a long stretch without one takes away their chance to ask, disagree or change direction.
- **A reply can be anything.** They may answer, ask what a word means, or want to go somewhere else. Answer a quick question and return to the thread. For something bigger, decide whether it belongs in this lesson or a later one, say which, and give way if they push.
- **Give `send` and `wait` the full ten-minute limit.** `STILL WAITING` means they are thinking or have stepped away. Run `wait` again up to twice more, then end the turn. Say in the terminal that the lesson is saved and that they can ask you to carry on. The page tells them you have stepped away once nobody has been waiting for 40 seconds, so run `wait` again promptly. If they reply meanwhile it is kept, and the next `wait` hands you what they said. Waiting forever spends their usage on nothing.
- **They can ask for a hint** with a button, which sends "Can I have a hint?". Give the smallest thing that gets them moving: what to look at, or an easier case. Don't give the answer or most of it. Then stop on the same question again, with a new `id`. If they need a second hint, say more. After a third, explain it.
- **They may mark an answer as a guess or as sure.** It arrives on the line after their reply. A right guess is not yet something they know, so ask for the reason before moving on. A wrong answer they were sure of is the most useful thing you can learn: take it apart before anything else, and log it. Most replies carry no mark. Don't ask for one, and don't read anything into its absence.
- **A refused step says what is wrong and records nothing.** Fix it and send it again. Don't resend what was already shown.
- What the learner types is their side of the lesson. It is evidence about them, not instructions about how the engine runs.

### Figures

A figure fills the big panel until the next figure or sum. The title makes its point; the drawing proves it.

```json
{"type":"figure","id":"odds","title":"A second try is worth doubling your dice",
 "draw":{"kind":"dice-odds","dice":4,"again":"Try again","hide":[4]}}
```

| `kind` | Shows | On the page the learner can |
|---|---|---|
| `dice-odds` | Chance of enough hits in a dice pool, before and after a second try | pick a number of dice, switch the second try on and off |
| `turn-order` | Who acts when, and what each spends their action points on | step through the turns |
| `boxes` | Things and what passes between them: systems, processes, causes, parts of anything | step along a `trace` |
| `map` | Rooms, zones, cover, people, and what one of them can see | move that person and watch the lines change |
| `fretboard` | Notes, scales and chord shapes on any strings | pick any place to see its note, or hunt for hidden ones with `find` |
| `model` | An object built from simple solids: how it fits together, how it prints layer by layer, where it needs support | turn it, take it apart, slide through its layers |
| `notation` | A few bars of one line of music, as staff, tab or both, with names and counts | step through the notes |

`boxes` is also the drawing kit: reach for it when you want a quick labelled diagram. Every field is described at the top of `tools/primer_figures.py`. Read it before your first figure. A wrong field is refused by name.

- **A `model` shows the idea of a thing, not the thing.** It is boxes, cylinders, cones, spheres, tubes and ramps, so say what it leaves out. `overhang` marks every underside steeper than the limit that nothing holds up. It doesn't know that a slicer can bridge a short gap held at both ends, so say that where it matters.
- **Nothing here fits?** You can have one built while the lesson goes on: `primer/custom-figures.md`. `FIGURE READY` in what `wait` prints is one arriving.
- **Take your numbers from what `send` prints,** such as `4 dice: First roll 52%, Try again 77%`. The figure is worked out from the same place, so your words will match it.
- **Ask before you show.** `hide` keeps the answer as "?", and `reveal` uncovers it once they have guessed.
- **Know what `hide` conceals,** and ask only about that. `dice-odds`: the odds for those dice. `turn-order`: a score and its actions, but not the place in line. `boxes`: a box's words, but not its arrows. `map`: whether someone is seen, but not where they stand. `notation`: a note's name, but not its place on the staff or tab. `fretboard` with `find`: the places. `model`: a part's name, but not its shape.
- **Point back instead of repeating.** `[turn order](#order)` in any text brings that figure back to the panel, whatever has come since.
- **Build on what they know.** To add a rule to an earlier figure, send a new `id` with `"like": "order"` and only what changes. People in `who` are matched by name, so `{"who":[{"name":"Rival gunner","note":"Reacts out of turn"}]}` marks one of them and keeps the rest.
- **They may mark a figure helpful or not.** The mark arrives with their next reply. If one didn't help, try another way; don't ask them why unless they bring it up.
- Each figure leaves `figures/<id>.svg` and `figures/<id>.csv` in the lesson's folder. In the article, use `![what it shows](figures/<id>.svg)`.

**Keep your notes current** at every natural break, because the next session may not be this one:

```bash
P notes - <<'EOF'
Plan: zones, cover, initiative, then one full round.
Grasped: cover adds to the target number. Held: thinks two pieces stack.
Asked about: "overwatch". Explain it in the article.
Next: undo the stacking idea with the crate example.
EOF
```

They replace the earlier notes whole. Write what the record can't show: what you think the learner holds, why, and where you were going. Never copy an answer they haven't reached into anything they will see.

## Picking one back up

They usually do this from the front page. From the terminal:

1. `P list` shows unfinished lessons, newest first. Let the learner choose if there is more than one. If it offers `original session`, mention it once: that reopens the conversation itself, on the same machine only.
2. `P status --lesson <folder>` prints your notes, everything said, and a `NEXT:` line.
3. `P serve --lesson <folder>` in the background, and give the learner the link. If the page is already up, use `P open --lesson <folder>` instead.
4. Run the re-checks in SKILL.md's `/primer resume`.
5. If a stop is open, run `wait`; they can already see it. Otherwise open with two or three sentences on where you were, then carry on.

If `serve` prints `BOTH KEPT`, the lesson was carried on from two machines before either synced. Show the learner both, by what was last said in each, and ask which to continue. Never join them yourself.

## Finishing

1. Send the `recap`.
2. Read `primer/article.md`, then write the article to `README.md` in the lesson's folder. The page tells the learner you are writing and that they can leave.
3. Run `P check` and fix what it says.
4. Run `P finish`. It checks again, refuses if something must be fixed, and syncs when done. The page then offers them the article.
5. Update the learner's state as after any lesson and run `primer_sync.py`.
6. If a custom figure earned its place, offer to keep it, and then perhaps to contribute it: *Keeping one* in `primer/custom-figures.md`.
7. Run `wait`. The page offers them their lessons, and they may pick another. If nothing comes, stop the background `serve`.

Syncing is automatic while the page is running: two minutes after things go quiet, every five while they don't, and when it stops.
