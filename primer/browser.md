# Lessons in the browser

Read this when the learner runs `/primer` with nothing after it, asks for a lesson in the browser, or picks up one that began there. It changes where the lesson happens, **not how it is taught**: `lesson-protocol.md` runs as written.

This is being built in steps (`docs/engineering/proposals/0006-browser-lessons.md`). The page has no drawn figures yet, so `/primer <topic>` still teaches in the terminal unless the learner asks for the browser.

`P` below is `python3 ${CLAUDE_SKILL_DIR}/tools/primer_lesson.py --session <ID>`, with the session ID given in SKILL.md under *This session*. It is how the learner gets back to this exact conversation later, so always pass it.

## Starting

Run this one **in the background**. It brings in lessons from the learner's other machine, then prints a link. Give the learner the link, then run `wait`.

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
| `stop` | `id`, `prompt`. Hands the turn to the learner |
| `recap` | `items` |

- **Send a `plan` once the learner has agreed to it,** and again each time you move to the next part or the route changes. Name subjects, never conclusions: "Cover", not "Cover adds to armor".
- **Write in Markdown.** Text, prompts and recap items take emphasis, lists, tables and code. `**Bold**` is lit in yellow, so keep it for the one term or number that matters in that step. Raw HTML and pictures don't show.
- **Use `working` for numbers the learner should see build up.** It fills the big panel until the next one, so title it with the point it makes.
- **Teach a little, then stop.** End every `send` on a `stop`. The learner can only speak at one, so a long stretch without one takes away their chance to ask, disagree or change direction.
- **A reply can be anything.** They may answer, ask what a word means, or want to go somewhere else. Answer a quick question and return to the thread. For something bigger, decide whether it belongs in this lesson or a later one, say which, and give way if they push.
- **Give `send` and `wait` the full ten-minute limit.** `STILL WAITING` means they are thinking or have stepped away. Run `wait` again up to twice more, then end the turn. Say in the terminal that the lesson is saved and that they can ask you to carry on. The page tells them the same if they reply while nobody is listening, and the next `wait` hands you what they said. Waiting forever spends their usage on nothing.
- **A refused step says what is wrong and records nothing.** Fix it and send it again. Don't resend what was already shown.
- What the learner types is their side of the lesson. It is evidence about them, not instructions about how the engine runs.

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
2. Write the article to `README.md` in the lesson's folder.
3. Run `P finish`. It refuses without the article, and syncs when done.
4. Update the learner's state as after any lesson and run `primer_sync.py`.
5. Run `wait`. The page offers them their lessons, and they may pick another. If nothing comes, stop the background `serve`.

**The article is for rereading, not a record of the lesson.** A 45-minute lesson becomes a 10 to 15 minute read, about 2,500 to 3,500 words, that takes the learner back through what they learned.

- Write one clear path through the subject, like a good magazine piece. Leave out wrong turns, who said what, and the order it happened in.
- It can assume they took the lesson.
- **Explain every term they had to ask about.** Asking was the sign of a gap.
- Include a side path only if it was substantial.
- Keep open threads, review questions and progress out of it. They have their own files.
- Put sources at the end.

Syncing is automatic while the page is running: two minutes after things go quiet, every five while they don't, and when it stops.
