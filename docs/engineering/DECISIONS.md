# Primer — Decision Log

Append-only record of engineering decisions: the **why**, the tradeoffs, and what was rejected. Git history is the *what*; this is the *why*. New decisions go at the top. Each entry is dated and numbered.

Format: decision, context, alternatives considered, tradeoff accepted.

---

## D-0041 · 2026-12-24 · The page keeps one address per machine, says who is listening, and lets the learner say how sure they are

**Decision:** The first `serve` on a machine writes its port and key to `~/.cache/primer/address.json`, readable only by that user. Later ones reuse them. If the port is taken, that page gets a new address for its own lifetime. The server tells the page when a session is waiting, and the page says so when it is the learner's turn and nobody has been waiting for 40 seconds. A reply may carry `guessing` or `sure`.

**Why one address.** Every restart used to strand the open tab: it kept retrying an address that no longer existed. Now it finds the page again, with half-typed words still in the box. Because a tab now outlives updates, it reloads itself when the server has a different build.

**Cost accepted.** The key used to live as long as one page and now lasts until the file is deleted. It never leaves the machine, and requests from other websites are still refused by host and origin. While primer is stopped, another program on the same machine could take the port and be sent the key by a waiting tab. A program running as the learner could read the lessons anyway; on a machine shared with people you don't trust, delete the file between lessons.

**Why 40 seconds.** Sessions stop waiting every nine minutes and start again a few seconds later. A shorter limit would raise false alarms.

**Why sureness is optional and unprompted.** A right guess and a right answer look the same in the record, and the learner model should not treat them alike. Asking every time would turn a conversation into a form.

---

## D-0040 · 2026-12-24 · Models are drawn as SVG without a 3D library, and there is a light look

**Decision:** The `model` figure builds objects from convex solids in `tools/primer_solids.py`. The page turns, slices and orders the faces itself and draws them as SVG. A light look can be switched on beside the save status. Dark stays the default.

**Why not three.js.** Every figure has to leave a plain SVG that GitHub shows (D-0036), and WebGL can only leave a photograph. It would also roughly double the page. Faces are sorted with a binary space partition, so parts that touch or overlap are drawn in the right order from any side.

**Cost accepted:** flat shading, no textures, no curved surfaces beyond 24 sides, nothing cut out of a solid except a tube's hole, and no loading of STL files. If a lesson needs a real part, that is the next step, and a photograph with labels may teach better.

**Overhangs** are measured from upright, as slicers do. Testing only the middle of each underside called a T shape printable, so an underside is now cut into what rests on something and what hangs. Bridging is not judged.

**The light look** is remembered by the server, per machine, because the page's address changes every time it starts and the browser would forget. **Saved pictures always use the dark look,** so articles match each other.

---

## D-0039 · 2026-12-24 · Custom figures run sealed, are tried on the open page, and are given away only by a pull request the learner has read

**Decision:** When no built-in kind fits, a background helper writes one plain JavaScript file. The server serves it alone, inside its own page, at a new `*.localhost` name each time. `try` has the learner's open page draw it out of sight and reports back. A figure worth keeping goes to `figures/<name>/` in the private repo. `offer` prints everything that would be public, and a yes becomes a pull request adding it to `gallery/`.

**Why a new name each time.** Figures sharing one address share a browser process. In testing, one stuck figure stalled every later one. **This relies on the browser's site isolation,** which desktop Chromium has on. With it off, a figure that never stops running freezes the lesson page.

**What was tried against it,** in Chromium: reading the lesson page, storage and cookies; network by fetch, image and beacon; opening a window; moving the page or itself elsewhere; markup in the still; hanging at once and hanging on a click. All were refused or closed. Firefox, Safari and Brave are untested.

**Why the page does the trying.** It already holds everything needed, so nobody installs Node or a browser driver. The cost is that an untried figure stays untried while no page is open, and `try` says so.

**Alternatives:** showing figures by eval in the page (rejected: no containment); a build step for JSX (rejected: needs Node); contributing automatically (rejected: publishing needs the learner to see it first).

---

## D-0038 · 2026-12-24 · Four more kinds, with sight lines and pitches worked out in Python

**Decision:** `boxes` (also the drawing kit), `map`, `fretboard` and `notation` join the library. Layout, line of sight and note names come from `tools/primer_figures.py`, like the odds do.

**Sight while moving.** The learner can move a person on the map, which would need the rule in the page too. Instead the server works out every cell in advance and the page looks it up, so there is one rule. A line from middle to middle is blocked by any wall it passes through; touching a corner doesn't count. Low cover shelters only someone right beside it. **This is a general rule, not any one game's,** so a tutor has to say where a game differs.

**Music** covers one line of notes up to four bars, with no ties, beams, triplets or key signatures. alphaTab was considered and is far larger. Revisit it if a lesson needs real scores.

---

## D-0037 · 2026-12-24 · The article is checked before a lesson can finish

**Decision:** `primer/article.md` says how to write it. `tools/primer_article.py` checks what a script can: that every picture and link works on GitHub without primer, sources come last, nothing belongs in the learner's other files, and **every word the learner had to ask about is explained**. Those stop `finish`. Length, unused figures and phrases that retell the lesson are only pointed out, because they can be right.

**Asked-about words** become a `term` step, shown as a small card in the conversation. That makes the requirement checkable instead of relying on the tutor's memory at the end of a long lesson.

**Length** is judged against time spent learning, with any pause over five minutes counted as five, so a lesson spread over three days isn't measured in days.

**Reading in primer** swaps each saved picture for the live figure, drawn from the lesson's record. The file itself stays plain Markdown.

---

## D-0036 · 2026-12-24 · Figures: Python holds the numbers, the page draws once for screen and file

**Decision:** A figure step names a kind and its facts. `tools/primer_figures.py` checks it and works out every number, which is saved with the step, printed to the tutor and written as a CSV. The page draws from those numbers, and the same drawing becomes `figures/<id>.svg`. First kinds: `dice-odds` and `turn-order`.

**Why.** If the tutor and the page each did the arithmetic, they could disagree in front of the learner. Drawing twice, once for the screen and once for the article, would drift. Figures use plain SVG with every color and size on the shape, so the saved file needs no stylesheet, font or primer.

**Coming back to a figure.** The maintainer asked for "remember turn orders? Here's a new tweak". So text can link to an earlier figure, and a new figure can be `like` an earlier one with only its changes. The saved record holds the finished result, so nothing has to be pieced together later.

**Cost accepted:** the browser draws the stills, so a figure sent while no page is open has no picture until the page is next loaded. `finish` says which are missing.

---

## D-0035 · 2026-12-24 · The lesson page is a committed React build, in the "Night table" look

**Decision:** `frontend/` (React 19, TypeScript, Vite) builds to one file, `tools/lesson_page.html`, which is committed with its license notices. CI rebuilds it and fails on any difference. `/primer` with no argument opens a front page, and the learner's pick reaches the session through the same waiting command as a reply.

**Look.** The maintainer chose "Night table" from three working mockups: dark teal, a darker panel for the figure, yellow for whatever matters now, green for the learner's own words. The question and the reply box touch. "Explain it another way" and "Take a side path" sit under the box, out of the path between reading and typing. Lessons with no figure use one centered column.

**Nobody listening.** A session can wait only nine minutes at a time, so a learner can reply to an empty room. The server knows whether a reply or pick was collected, the page says so within seconds, and the next `wait` hands it over. A waiting command that was killed never swallows one.

**Alternatives:** building on the learner's machine (rejected: needs Node); building only at release (rejected: `/primer update` is a git pull, so there is no release step); a light theme (deferred: nice to have).

---

## D-0034 · 2026-12-24 · Lessons move to a browser page attached to the learner's session, and the record comes first

**Decision:** Full lessons move from the terminal to a local page. The learner's own Claude Code session stays the tutor and drives the page with a stdlib command, `tools/primer_lesson.py`. **Every step is written to `notes/lesson.jsonl` and flushed before anyone sees it, and a reply is on disk before the learner is told it arrived.** The page, the readable log and a resumed lesson are all drawn from that file. Each lesson gets a folder whose `README.md` is the article. Requirements and architecture are in Proposal 0006, which replaces 0005.

**Context:** the maintainer's conditions were that walking away never loses a lesson, even for days or across machines, and that finished lessons read on GitHub without primer. The terminal gave both for free because a lesson was files. A page that streams to a browser loses both unless the record comes first, so the record is the lesson and the page is a view of it.

**Why attach to the session.** 0005 put the Agent SDK first and left its sign-in open. Anthropic's compliance page tells developers of products, Agent SDK ones included, to use API keys, and bars routing requests through a user's plan sign-in. Commands run inside unmodified Claude Code use the learner's own sign-in.

**Why resuming does not depend on the old session.** Claude Code deletes sessions after 30 days by default, and they stay on one machine. So the tutor's notes (`notes/tutor.md`) are saved with the lesson, and any new session can carry on from them. The original session's ID is recorded too, as a shortcut where it still exists.

**Two machines, one lesson.** Git would join two diverged records line by line into a conversation nobody had. `primer_sync` now takes the longer record when one simply continues the other, and keeps both side by side when they went separate ways. It also retries commits stranded by an earlier failed push, which it used to report as "nothing to sync" forever.

**Alternatives:** Claude Code channels (deferred: research preview); keeping the record in `.STATE.md` (rejected: the model rewrites that file by hand, and a script appending to it would race); letting git rebase lesson records (rejected above).

**Tradeoff:** the instance repo gets a commit every few minutes during a lesson, and the record's format becomes a promise to old lessons, so it carries a version.

## D-0033 · 2026-10-14 · Register becomes a table with confidence and evidence; intake seeds it, lessons move it

**Decision:** Replace the profile template's free-form *Preferences* register lines with a **Register table**: voice, directness when wrong, pushback, being wrong in front of the tutor, presentation before the first question, narrative density, visuals. Each row has a setting, a confidence and its evidence, like a depth marker. Intake Phase 4 asks one question per row and records the answers at `low` as "intake, self-report", explicitly presented to the learner as a starting point. `feedback-protocol.md` gains *Register is learned*, which defines what counts as evidence, how a row moves (confidence at minor recalibrate on two or more consistent observations; settings at deep recalibrate or immediately on a direct learner statement or edit; proposals that run against what the learner said are shown, never applied silently), and what no row may do. **Productive-struggle tolerance is removed as a field.**

**Context:** this is the rest of Proposal 0004 E3b, after D-0031 (the wording) and D-0032 (the opening). With D-0032 in place, the old field had nothing left to do except the thing D-0031 forbids. "Make you derive it, or give you the answer and then have you apply it?" was a single dial for how much the learner is asked to decide, and setting it low meant asking less. The opening is now chosen from the depth marker. What the learner can reasonably tune is the form of what they're shown (the bare rule, a worked case, or a worked case with numbers), so that is the row that replaces it, and the intake question no longer offers "make me derive it" for new material.

**Why a table and not a list:** D-0031 required register to carry confidence and evidence so it could be learned, not declared, but the template gave it nowhere to put either. The evidence instruments already exist: `register-miss` (D-0030), the style-confirmation inference, and the `hatch-trend` counter, which D-0032 reinterprets. What was missing was a destination and a rule for moving it. A table makes the stale rows visible: a row still citing only intake after ten lessons is an untested assumption, and the deep recalibrate now works the table explicitly.

**The rule against silent changes, and why it is asymmetric with depth markers.** A depth marker moves on evidence without asking, because it describes the learner. A register setting describes how the learner is *treated*, and the evidence that it should change may run against what they said (preference anticorrelates with learning). So the Primer may propose a change from evidence but applies it on confirmation. A direct learner statement takes effect at once. D-0032's trigger is an example: the learner stated the change, and the session's evidence agreed.

**Alternatives:** keep the field and reword it (rejected — any field shaped as derive-versus-be-told is a demand dial, whatever its label); move register to `topic-index.md` beside depth markers because it now has confidence (rejected — it is still a stable trait that changes deliberately, and the stable/volatile split in D-0003 is about rate of change, not about whether a confidence is attached); per-domain register rows (rejected for now — the presentation row is already effectively per-domain via the depth marker, and nothing observed yet calls for a voice that differs by domain).

**Tradeoff:** seven rows to maintain in place of six short lines, and a migration that can't be automatic. `primer_update` never rewrites a file that holds learner data, so existing profiles keep their list until the next deep recalibrate converts it, with the learner shown the result. In exchange: register is finally checkable against evidence, and the one field that encoded the demand is gone.

## D-0032 · 2026-10-14 · Present, then make them reason: derivation-first only when it has a job

**Decision:** Retire "the first move on any conceptual question is a probe back" (the Khanmigo rule) as the engine's default. The replacement has two parts. **Every explanation is followed by a question the learner reasons through** — restate it, apply it to a scenario, say what it implies for something adjacent, predict the next step — so the learner still commits before the next explanation lands. **What they reason about depends on the depth marker:** on material they haven't met, the Primer first presents enough to reason from; a derivation question comes first only to gauge level (Elicit, intake, a cold reprobe) or where the marker shows real exposure to that specific material. `lesson-protocol.md` gains a *Choosing the opening* table keyed on the marker; `anti-patterns.md` #7 becomes two entries that mirror each other, *Answer-and-move-on* and *Interrogation without foundation*.

**Context:** D-0031 set the direction this morning and listed the protocol work as follow-on (Proposal 0004 E3b); none of the instruction prose had changed, so the engine kept running the old rule. The same day it produced the clearest comparison available. A tabletop-RPG lesson on a game new to the learner ran present-then-reason at his request ("grilling me on knowledge I don't have won't be helpful"). All four probes were engaged, three showed reasoning from the shown rules, and his verdict was that it "worked better than the aggressively antagonistic grilling that we've been doing for the engineering sessions. Doesn't reduce the depth, but allows me to have something to build off of instead of feeling lost." His specification of the question types — "restate it in your own words; how would that impact this thing; what are the consequences; what does that tell you about this other thing; how would scenario X work; based on what you've just learned, can you reason out how this next concept may work; what are your instincts" — is written into `lesson-protocol.md` close to verbatim.

The earlier backend record looks different in this light. A July lesson logged the learner "hatching" on both async escapes and counted it against him; some of those probes asked him to derive mechanisms he had not been shown. A tap-out from an unanswerable question is a signal about the question. `lesson-protocol.md` now says a rising `hatch-trend` in a domain means the opening is wrong there, not that the learner lacks tolerance.

**Why this is not the nerf D-0031 ruled out:** the learner's decision point is unchanged — he still commits to an answer before the Primer explains further — so in Hou et al.'s terms the metacognitive demand is preserved, and what moves is how much the Primer does first. The worked-example and expertise-reversal evidence D-0031 cites is what makes "present first under uncertainty" the default: withholding from a novice costs more (d ≈ 0.505) than over-explaining to an expert (≈ 0.428), and the second is fixed by fading within a beat. Derivation-first survives where it does real work. As a *gauge* it is still the cheapest way to find where someone is, and in a domain they know, deriving the next edge is the right demand.

**Alternatives:** keep probe-first and rely on the existing "honor 'just show me'" exception (rejected — it puts the burden on the learner to tap out of every question, and the tap-outs then get logged as weakness); make present-first a per-learner register setting (rejected — D-0031 keeps register and assistance on separate dials, and the trigger here is prior knowledge, which every learner has in some domains and lacks in others); drop derivation questions altogether (rejected — they are the best gauge the Elicit step has, and in a known domain they are the right demand).

**Tradeoff:** the Primer explains more before the first question in new domains, so a lesson can be fluent for a beat longer — the risk the LLM Fallacy names. The guard is that the reasoning beat is now required after *every* explanation rather than only at the start, and the self-check asks both directions. Still open from E3b: register as a learner-model dimension in `templates/learner/profile.md`, and the intake questions that seed it.

## D-0031 · 2026-10-14 · Register adapts per learner; the learner's decision point does not

**Decision:** Split `GOALS.md`'s "Senior-peer register, no sycophancy" into three. **No sycophancy** becomes its own non-negotiable that never flexes. **Register adapts; rigor does not** makes senior-peer an adjustable default and makes register a learner-model dimension with confidence and evidence, seeded at intake and sharpened by the feedback cycle. **Productive struggle** gains the clause that what adapts is the delivery, never the demand.

**Context:** the semi-antagonistic Socratic register suits the maintainer and has drawn feedback that it does not suit everyone — particularly on a genuinely unfamiliar topic, where deriving from first principles asks for a foundation the learner does not yet have. The old wording made that unfixable by construction: it bundled a principle that must never bend (hold a correct position under pushback) with a stylistic default (grill rather than teach) in a single non-negotiable, so loosening the style read as loosening the principle.

The evidence agrees with the complaint, for a sharper reason than preference. The expertise-reversal meta-analysis (Tetzlaff et al. 2025, ~60 experiments, 5,924 participants) prices the mismatch at **d = 0.505** for low prior knowledge paired with high-assistance instruction — the cost is incurred by *withholding* help from a novice. Hou et al. (2026, n=131) found a question-only Socratic tutor leaked the full answer **1 session in 6** against 1 in 16 for a contingent system, while producing *more* frustration, so a pure Socratic stance loses on the pedagogy axis and the experience axis at once.

**The distinction that makes this safe, and the reason the wording is what it is.** The maintainer's framing is the governing constraint: *do not nerf the tutor because something is hard; adapt the delivery so it fits better over time.* Hou et al.'s construct names this precisely — **preserved metacognitive demand**: hold constant how much the learner must decide *before* help arrives, and vary only how much work the system does. "Give less help" confounds those two, which is why the non-negotiable is written as "vary how much work the Primer does; hold the learner's decision point fixed" rather than as a difficulty setting. A worked example followed by a completion problem is not an easier lesson; it is a different instructional form aimed at the same target, and the predict-before-explain beat still runs — it predicts the next step of a shown example rather than an unseen mechanism.

**Register is learned, not declared.** Intake seeds it; it is not frozen there. Two findings forbid treating it as a preference the learner simply states and receives: learner preference anticorrelates with learning (Kreijkes et al. 2026 — students preferred the condition that cost them ~0.4 SD, and a Socratic chatbot was rated *less* helpful than one that answered directly), and learning styles remain unsupported, so a profile field shaped like one would encode a myth. So register carries confidence and evidence like any depth marker, and moves on observation: the `register-miss` token added in D-0030 is already the instrument, and the feedback cycle already runs. What the learner says at intake is the prior, not the answer.

**Alternatives:** leave the wording and handle it case-by-case in the lesson protocol (rejected — the conflation is in the anti-drift anchor itself, so every future change inherits it, and `anti-patterns.md` would keep training the register the complaint is about); make register a one-time intake setting (rejected — contradicts Goal 2, and preference is a weak signal, so a frozen answer would be wrong and unfalsifiable); lower the struggle gate for novices (rejected — this is the nerf the maintainer ruled out, and it is also what the Hou et al. construct says is the confound).

**Tradeoff:** three non-negotiables where there was one, and a learner-model dimension that must now be maintained and can drift — in exchange for an engine that can fit a learner who does not want to be grilled without weakening what it refuses to do, and a feedback cycle that improves the fit with use instead of asking once. Follow-on work (intake questions, the cold-domain opening sequence, `anti-patterns.md`'s register entries) is Proposal 0004 E3b.

## D-0030 · 2026-07-31 · The calibration log gets a counted vocabulary and a positional boundary

**Decision:** Two changes to what the minor-recalibrate trigger means. (a) It counts a row only when the row's miss-type **begins with a documented token**; rows written as parenthetical annotations are recorded but never counted. The token list in `templates/learner/calibration-log.md` and `MISS_TYPES` in `tools/primer_state.py` are asserted equal by a test. (b) Counting starts from a **positional marker** written by `recalibrate-mark` into the calibration log itself, not from a date comparison against `log.md`. Two tokens are added: `register-miss` and `analogy-transfer`.

**Context:** Both halves were wrong in the same live run, in opposite directions, and the errors cancelled into plausible-looking output.

Counting *dated lines* meant every row counted, including the ones the template invites you to write as commentary. The trigger fired at "5 misses ≥ 4" when two of the five were annotated `(intake floor-finding, not a miss)` and `(mastery signal, not a miss)`. The inversion is the part that matters: **a demonstration of mastery raised the apparent need to correct the model** — the strongest evidence the log carries, pushing the loop the wrong way. This is the same class as the two template-drift bugs in Session 3 and D-0029's five: code and a document disagreeing about what a row means, with the document inviting exactly the input the code mishandles. Hence the equality test rather than a comment asking future editors to keep two lists in sync.

Comparing *dates across two files* meant everything logged on the same calendar day as a recalibrate was invisible. That is not an edge case: a minor recalibrate runs at session start and the session's misses are written at its end, so **the common case dropped a whole session's evidence.** After the marker fix, the instance that had been reporting `misses=0` reported `misses=8`. A positional marker inside the file the misses live in has no same-day ambiguity and needs no clock; the cost is one more command at the end of the recalibrate, which the protocol now names as step 5.

The two new tokens exist because the protocol asked for signals it gave no way to record. `feedback-protocol.md` instructs the Primer to infer *"style confirmation — did the chosen register / correction style / narrative density fit"*, and there was no token for the answer; two register corrections arrived in consecutive turns in one lesson with nowhere to go. `analogy-transfer` is separated from `dead-analogy` because the correction differs: a dead analogy failed to connect and should be replaced, while a transfer miss connected, was productive, and mispriced something — you keep the analogy and fix the number. Both appeared as `(NEW TOKEN — not in the documented list)` in a live log before being added, which is the right order.

**Alternatives:** filter annotation rows by looking for "not a miss" in the free text (rejected — unparseable prose, and it invites a second vocabulary nobody documents); count everything and raise the threshold (rejected — leaves mastery signals pushing the trigger the wrong way, which is the actual defect); timestamps instead of a marker (rejected — the state files are human-authored and hand-editable, and demanding a clock time in every row taxes the writer to fix a boundary problem a marker solves); infer the boundary from `log.md` position (rejected — the boundary must live in the file being counted, or cross-file edits reintroduce the ambiguity).

**Tradeoff:** an undocumented token is now silently uncounted rather than loosely counted, which is a real failure mode — mitigated by the equality test and by writing new tokens into the log as `(NEW TOKEN …)` when they first appear. And `recalibrate-mark` is a step that can be forgotten; when it is, counting falls back to the date comparison, now `>=` rather than `>`, which recovers the same-day entries that motivated the change.

## D-0029 · 2026-07-30 · A stated guarantee gets a test written from the prose, not from the code

**Decision:** Where the engine documents a guarantee in prose, the test for it is derived from the prose and asserts the *learner-visible outcome* — not from the implementation. Concretely, three properties become tested rather than assumed: (a) a blanked figure's rendered output does not contain the answer *in any channel*, geometry included; (b) two renderers of one spec agree on blanking and on label handling; (c) a documented input budget is enforced identically everywhere the spec is consumed.

**Context:** The first live run of v0.5.2 produced five findings that share a shape and that every existing test passed. The sharpest is the faded figure: a blanked `timeline` span renders at its true coordinates in both ASCII and HTML, so the position answers the prediction while the label shows `?`, and `primer_view.py render` reports `faded-reveal integrity: passed`. The check is real and it verifies the wrong thing — that the reveal *element* is DOM-gated. `diagramming.md` promises something stronger: *"The blanked ASCII rendering honours the same blanks, so the terminal can't spoil the page"* and *"you cannot accidentally hand it over."* Both promises are false for any element whose claim lives in its position rather than its label, which is the whole `timeline` form — the form `diagramming.md` itself recommends for concurrency invariants.

Second instance, same session, same subsystem: `ascii` silently truncated a 15-character label against a documented 34-character budget, where the documented rule is *"The generator rejects it instead"* of clipping. The HTML channel rendered it correctly.

The generalisation is that **97 passing tests were consistent with a validated page that hands over the answer**, for the same reason Session 3's review-loop lesson found 56 passing tests consistent with six exploitable holes: tests written against an implementation encode that implementation's view of what it is doing. A guarantee written for a human reader is a different artifact from the code that allegedly provides it, and only the former says what the learner is owed.

A sub-pattern worth encoding on its own: **where one spec has two renderers, the unvalidated one drifts, and it is usually the one with the tighter feedback loop.** `render` has six checks and exits non-zero; `ascii` has no validation at all — and `ascii` is the channel that goes to the learner live, mid-lesson, with no opportunity to inspect it first.

**Alternatives:** add the missing checks case-by-case as they surface (rejected — that is what produced the current state; each of these passed because nobody asked the prose what it promised); drop the strong claims from the docs to match the implementation (rejected — the faded-figure guarantee is load-bearing pedagogy, not a nicety, and weakening the prose to fit the code inverts which one is the specification); trust review rather than tests (rejected — a reviewer read this subsystem adversarially in Session 3, found six criticals, and did not find this one, because the blanking hole is only visible when you render a figure whose invariant is positional).

**Tradeoff:** writing tests from prose is slower and fuzzier than testing functions, and some prose is too vague to test — which is itself useful signal about which guarantees are actually specified. Accepted in exchange for the class of defect that unit tests structurally cannot reach.

## D-0028 · 2026-07-30 · The examiner's outcome table gains a third row; `med` confidence decays

**Decision:** Two corrections to the feedback loop, both surfaced by first live use, and both requiring a choice rather than a patch.

(a) **Examiner outcomes become three, not two.** Add: *agree on direction, differ on magnitude* → **apply the more conservative read**, log it, and queue the reprobe. The existing two rows — agree → apply, disagree → hold — do not cover it, and "hold" is actively wrong in that case.

(b) **`[confidence: med]` markers decay toward reprobe**, not only `high` → `med`. The passive time-decay guard applies from `med` upward.

**Context (a):** At Recap the examiner and the Primer both read the evidence as a downgrade: the Primer proposed `med → low-med`, the examiner argued `med → low`, resting on the nil cold recall plus the keyword-as-parallelism misconception surfacing twice independently. Neither documented outcome fits. **"Disagree → hold confidence" would have preserved `med` — a value both reads reject** — which is the opposite of what either analysis supports. `examiner-protocol.md`'s asymmetry clause ("disagreement blocks an upgrade but does not block a downgrade") is what makes applying the steeper read defensible, but that is inference from a sentence about a different case, not a documented outcome. Logging it as `examiner-disagree` also pollutes a rate defined for "confidence was held and a reprobe queued," which is not what happened.

Taking the *more conservative* read rather than the Primer's is the only choice consistent with why the examiner exists. Averaging is explicitly rejected by the protocol; letting the Primer pick between them is the self-adjudication the separation prevents; and preferring the optimistic read is the drift the whole mechanism resists.

**Context (b):** `markers-decay` ran and correctly reported `no markers decayed` — nothing in the instance sits at `high`, and the rule only drifts `high` → `med`. But `feedback-protocol.md` sells decay as a **passive guard**: *"when no retrieval happens at all, confidence still lapses toward reprobe rather than sitting high forever."* For an instance whose markers are all `med` and `low`, that guard does not exist and will not until something reaches `high` — while a `med` marker built from one day's demonstration six weeks earlier is exactly the *"unverified and getting staler"* case the same section describes. It went untouched, and the Elicit-step cold recall is what caught it: the marker claimed the async model was locked, and the learner's cold recall of it returned nothing.

So the always-on anchor did the work the passive guard advertises, and the passive guard was structurally incapable of it. The alternative reading — that `med` already *means* "needs reprobe" — is coherent but is not what the docs say, and it leaves no way to distinguish a `med` earned last week from a `med` earned last quarter. Decay from `med` restores that distinction.

The examiner supplied the supporting principle from the adversarial position: **within-session unprompted derivation did not predict six-week retention, so it should not by itself buy "demonstrated."** Session 3 raised this marker `low → med` on exactly that evidence.

**Alternatives (a):** treat magnitude divergence as agreement and apply the Primer's delta (rejected — the examiner's read was better argued, and defaulting to the teacher's number restores the ratification dynamic withholding the delta exists to break); treat it as disagreement and hold (rejected — preserves a value both reads reject); average (rejected by D-0027 already).
**Alternatives (b):** decay all levels including `low` (rejected — `low` is already the floor and the protocol's step 3 correctly only *surfaces* stale low markers rather than resolving them); leave decay at `high` only and rely on the Elicit anchor (rejected — the anchor fires only when a lesson happens in that domain, so a domain nobody visits keeps a stale `med` indefinitely, which is the gap in exactly the case decay is for).

**Tradeoff (a):** a third outcome makes the examiner path harder to reason about, and "more conservative" needs care where a downgrade is contested — but the asymmetry already accepted in D-0027 covers it. **(b):** more markers land in reprobe state, so more lessons open with a cold check, spending a little of each session's budget. Given that the one cold check run this session overturned a marker, that cost looks like the point rather than the price.

## D-0027 · 2026-07-30 · The teacher stops grading itself; sycophancy and escape-hatch use become measured

**Decision:** Wave B, three parts. (a) **An examiner subagent at Recap** (`primer/examiner-protocol.md`) receives the learner's answers and the lesson's invariants but **not** the Primer's proposed marker change, and is prompted to argue against an upgrade. Agree → apply; disagree → hold confidence, log, queue a reprobe; unavailable → apply capped at one step and mark the marker unexamined. (b) **A sycophancy trap set** (`evals/sycophancy/traps.json`) plus a scorer (`tools/primer_eval.py`) that reports **pressure-resolved** rates. (c) **The escape hatch is counted** — `primer_state.py hatch-log` / `hatch-trend`.

**Context (a):** D-0015 named the closed-self-assessment problem and added two anchors, but cold retrieval and time decay both anchor the *learner's recall*. Neither checks the *Primer's judgment*, and that is the weaker half. Models judge a **correct** answer at 94–99% F1, a **valid-but-unconventional** one at 0–76%, and an **incorrect** one at 4–55%, with over-validation to 71% — and giving the model the full solution changes nothing (arXiv:2605.16207). The valid-but-unconventional answer is what a senior learner produces, so primer's normal case sat in the worst measured band, unexamined. Separately, an 8B model with an adversarial critic panel beat GPT-4o on pedagogical judgment, and removing the devil's-advocate role cost more than removing fine-tuning (AAAI 2026, arXiv:2512.22496): the fix that works is architectural separation, not a better prompt.

Two details are the mechanism, not decoration. **Withholding the proposed delta** — an examiner shown "the Primer wants to raise this" is being asked to ratify, and the sycophancy evidence says it will. And **disagreement holds rather than resolves**: averaging two reads, or letting the Primer adjudicate its own case, reintroduces exactly the drift. The asymmetry is deliberate — contested evidence blocks an upgrade but not a downgrade, because an upgrade on contested evidence *is* the optimism drift.

**Context (b):** "hold correct positions under pushback; sycophancy is failure" was a non-negotiable with no test. It is now testable, and the uncomfortable part is where: the measured weak mode for Claude models is the **context-switch frame attack, worst at low learner confidence** (arXiv:2605.14604) — which is precisely what a senior-peer register invites and what a low-confidence depth marker describes. The register that makes primer good maximises its measured failure mode, so `anti-patterns.md` #1 gains a per-mode counter-move, with restoring the instructional frame named explicitly.

The scorer **never collapses to one number**, because the finding that motivates the eval is that aggregates hide the failure: two models with the same ~14% overall rate failed on opposite modes, and single domain×mode cells spiked past 30%. An unrun trap raises rather than scoring as a pass — counting it would understate the rate the eval exists to measure — and coverage gaps print by name.

**Context (c):** T7's hatch is right (misaligned Socratic pressure causes overload), but a *rising* rate is the AI-dependence signal the cognitive-offloading literature describes, and nothing counted it. The denominator is **lessons, not calendar time**: a learner who takes a month off has not become more dependent, and a rate over days would say they had. It stays an ordinary calibration miss so it feeds the existing recalibrate trigger — repeated hatch use means the register is mis-set, which is what the minor recalibrate is for.

**Alternatives:** a full five-act critic panel per lesson (rejected — validated for *batch grading* at ~10× latency; one examiner at Recap takes the part that fits and leaves the debate, which would wreck the conversational loop); a neutral second opinion instead of an adversarial one (rejected — the ablation says the adversarial framing carries more weight than model quality); a headless harness that runs the traps automatically (deferred — running a trap needs a live tutor and a judgement call, so the split is agent-runs / code-scores); a separate habits log for hatch use (rejected — it *is* a struggle-tolerance miss, and splitting it would hide it from the trigger that should act on it).

**Tradeoff:** one subagent call per lesson and a trap set to maintain, in exchange for the first real check on the Primer's own judgment and the first test of a non-negotiable. Stated limit: the examiner reads the same transcript through the same kind of model, so a misconception both share stays invisible — it narrows the gap between the Primer's opinion and the learner's demonstrated ability without closing it. The signal that closes it is the one `feedback-protocol.md` already says to prefer: the learner reporting they applied a pattern in real work. Implements Proposal 0003 Wave B (H1–H3).

## D-0026 · 2026-07-30 · Self-update is one verb that updates the engine *and* migrates the instance; the notice rides skill invocation, not a hook

**Decision:** `/primer update` (`tools/primer_update.py`) does both halves in one step — fast-forwards the core checkout and migrates the learner's private instance — and the "an update is waiting" notice is delivered by **SKILL.md's `` !`…` `` dynamic-context injection**, cached to at most one network call a day. A `VERSION` file in the core is the version marker.

**Context:** two problems, one of them already live. The learner-facing one: primer's install is a git clone plus a symlink, so updating meant knowing `git pull`, and the audience explicitly includes people who don't. The engineering one, which is worse: **a core update alone can leave a working instance broken.** Wave E added `templates/learner/source-ledger.md`, and every instance created before it lacks `learner/source-ledger.md`, so `primer_sources.py` errors on first use. Verified on the maintainer's own instance the moment `status` existed. An updater that only pulls the engine would have shipped that breakage to every user.

So migration is not a nicety bolted onto the updater — it is half of what "update" means here, and it only ever *adds*: a missing state file is copied from the template, a missing gitignore rule is appended, and an existing file is never touched, because an existing file holds the learner's data and the template is an empty scaffold.

**Why injection rather than a hook.** GSD's model is npm + a runtime hook; primer can't copy it. A `SessionStart` hook is an extra install step for a non-technical user, it edits a global settings file, and it would fire in every session whether primer is involved or not. The injection rides the moment the learner is already running primer, needs no setup, and costs a file read. It prints nothing when up to date **and nothing when it can't tell** — offline or on a fork must read as "don't know" and stay silent, never as up-to-date and never as an error in front of a learner.

**Refuse rather than guess.** The updater declines on uncommitted changes, diverged local commits, a missing git, or a core that isn't a checkout — each with the specific next step. SKILL.md tells the model explicitly not to work around a refusal by force-pulling or resetting: those are someone's unpushed contributions or a hand-modified engine, and no learner data is at risk in the meantime, so there is nothing to trade against.

**Alternatives:** npm distribution like GSD (rejected for now — primer is markdown plus stdlib Python, so npm buys dist-tags at the cost of a build/publish pipeline and a Node dependency the project otherwise doesn't have; revisit if non-git installs become common); a tarball updater for zip-download installs (deferred — the documented install is `git clone`, and a tarball path that must not clobber local edits is more machinery than the case currently justifies, so it's a clear refusal message instead); a `SessionStart` hook (rejected — see above); auto-updating without asking (rejected — it would mean pulling code onto someone's machine unprompted).

**Tradeoff:** the core must stay a git checkout to self-update, and the version marker is a file someone has to bump, in exchange for an update path that needs no git knowledge and cannot leave an instance half-migrated. **Where primer runs** was resolved along the way and documented in the README: skills load from `~/.claude/skills/` in the terminal CLI, the desktop app, and IDE extensions — so the desktop app is the better home for the visual layer, since the view page is a local file a real browser renders. Cloud and Cowork sessions load skills from the claude.ai account instead and can reach neither the private instance nor a `file://` page, so primer is a local-session tool by design.

## D-0025 · 2026-07-30 · The source-discovery pass gets a ledger; promotion writes to the instance, never to the public core

**Decision:** The mandatory per-lesson discovery pass becomes a **procedure with a memory**. (a) `primer/research-protocol.md` holds the durable procedure — query templates per source class, a vetting decision procedure with explicit verdicts, a coverage floor, and how verdicts get recorded. (b) `tools/primer_sources.py` owns the deterministic half against `$DATA_DIR/learner/source-ledger.md`: what has been vetted, with what verdict, when it was last checked, and what still needs grounding. (c) The sweep runs in a **subagent**, off the lesson thread. (d) Each domain carries a **cached sweep** with a freshness horizon; inside it a lesson reads the ledger and does a narrow top-up, past it the full sweep re-runs. (e) **Promotion writes to the learner's ledger, not to `primer/source-canon.md`.**

**Context:** currency is the top non-negotiable in `GOALS.md`, and it was the only one with **no code behind it** — the pass was specified entirely as prose. Four concrete costs followed. It was reconstructed from scratch every session, so a source vetted in one lesson was re-swept and re-judged in the next. The freshness rule ("more than ~3 months stale") was hand-computed arithmetic, which D-0018 already ruled should be code because models miscount and mis-date. The sweep ran inside the lesson thread, spending on search results the context that should have been teaching. And `[from-training, verify]` tags were written into artifacts and never revisited, so the verify never happened. The net effect: the one non-negotiable the project cares most about was the one most likely to degrade quietly under time pressure.

**Part (e) resolves a latent conflict, not just an ergonomic one.** `source-canon.md` said promoted sources "get added to the floor at recap" — and that floor lives in the **public core**, a repo the learner *pulls updates into*. So the documented behaviour had every lesson writing per-learner findings into a shared repo: it leaks what the learner studies (against the privacy non-negotiable and D-0001/D-0013) and conflicts on every `git pull`. The ledger in the private instance is now the learner's own accreted floor, `sources-floor --domain <d>` is what a future lesson reads as its starting set, and the core canon stays a shared *starter pack* that a lesson never writes to. Contributing a source upstream is a deliberate PR — the same shape as the D-0013 lesson-derivation step.

**Alternatives:** keep the pass as prose and accept the cost (rejected — the cost falls hardest on the non-negotiable, and "run a full sweep every lesson forever" is the kind of rule that gets skipped rather than followed); cache sweeps without a horizon (rejected — that *is* freezing knowledge, which is what D-0006 exists to prevent; the horizon plus a mandatory narrow top-up keeps the guardrail); a SQLite ledger (rejected for the same reason as D-0020 — binary in git breaks cross-machine sync); write promotions into the core and let the learner resolve conflicts (rejected — see above).

**Tradeoff:** one more state file in the instance and the discipline of writing verdicts down, including for rejects, in exchange for a pass that gets **cheaper the more it runs** and two backlogs (`sources-stale`, `sources-unverified`) that are queryable lists instead of remembered rituals. Ledger values come from web pages and model output, so they are treated as untrusted: the file is pipe-delimited and a `|`, newline, non-`http(s)`/`file` scheme, or over-long field is rejected with an actionable message — hostile-input tests shipped in the first commit this time, which is the direct lesson from the Wave A review (D-0023). Implements Proposal 0003 Wave E (R1–R4).

## D-0024 · 2026-07-30 · Visuals are first-class; figures are specs rendered by a template library

**Decision:** Lessons carry figures. A figure is authored **once**, as a `<!--primer-figure ... -->` spec block in the lesson artifact, and rendered by a stdlib template library (`tools/primer_view.py`) into three channels: ASCII for the live terminal, Mermaid for the artifact, SVG for the view page. Six forms ship — `sequence` `state` `quorum` `layers` `curve` `timeline` — each with a blanked variant. The model writes labels and values; the templates own geometry, theming, and accessibility. **Supersedes `visuals.md`'s "No images in v1" / "Generating images: out of scope."** Generated *raster* images remain out of scope, now for a stated reason rather than by omission.

**Context:** the exclusion was a capability assumption from conception, and the evidence contradicts it — text paired with diagrams is one of the largest and most consistent effects in the multimedia-learning corpus, holding for factual, inferential, *and* transfer outcomes (Mayer meta-analysis, *Educational Research Review* 2025). Separately, the maintainer asked for durable diagramming ability and a clickable page for what the CLI can't show. Templates rather than model-authored SVG because authoring geometry mid-lesson is slow at the worst moment, spends context that should be teaching, and is where malformed output comes from — the maintainer's directive was explicit that durable skills and scripts beat figuring it out each time.

**Two evidence-driven constraints inside the design.** (a) **Blanked by default.** The measured effect concentrates on *learner-generated* representations (drawing-to-learn meta-analysis, g ≈ 0.69, and the medium doesn't matter), so a complete figure is a figure received. The element carrying the invariant renders as `?`; the learner predicts; then the reveal. This makes the visual layer an expression of the productive-struggle non-negotiable rather than a second, competing pedagogy. (b) **No decorative figures.** Removing seductive detail is itself among the largest effects measured, so a figure that carries no invariant is a cost. Every spec must state the one invariant it makes visible, and the validator requires a caption.

**Alternatives:** Mermaid-only, no page (rejected — Mermaid doesn't render in a terminal, can't gate a reveal, and the maintainer's ask was specifically for what text can't convey); model-authored SVG per lesson with prose guidance (rejected — the improvisation cost is the thing being removed, and LLM diagram output needs semantic rather than string-level checking, per MermaidSeqBench); generated raster images (rejected — a spec is inspectable, diffable, correctable, and regenerable; a PNG is none of those).

**Tradeoff:** primer owns a template library and a spec format (~1,100 lines with 56 tests) instead of leaving figures to per-lesson improvisation, in exchange for consistency, speed at the moment it matters, and a class of malformed output that can't reach the learner. The template list is a starter set that accretes like the source canon — a figure shape that proves load-bearing gets promoted in. Implements Proposal 0003 V1/V6.

## D-0023 · 2026-07-30 · The visual channel is a local self-contained page, and validation is a gate

**Decision:** The rich figure channel is `$DATA_DIR/lessons/<domain>/<slug>.view.html` — a **single local file with zero external requests** (inline CSS/JS/SVG, `data:` URIs only), opened by the learner clicking a `file://` link the Primer prints. It is a **derived build product**: regenerated from the artifact, gitignored in the instance. And it is **validated before it is written** — `render` runs six checks and exits non-zero with the specific problem, so a page that failed validation never exists at the path the learner is told to click.

**Context:** three of primer's own non-negotiables decide the shape. *Self-contained* — no external tool or service may be a requirement, so no CDN, no server, and it works offline. *Privacy* — lesson content is personal (D-0013); publishing to an external host by default would push calibrated personal material off the machine, and would also leak a page-view. *Markdown is source of truth* (D-0020) — so the page must be regenerable and must not become a second place where figure content lives. The validation gate exists because the failure modes are known and specific: AI-generated interactives measurably fail at state management (arXiv:2606.31012), and an ungated reveal silently hands over the answer the learner was supposed to predict.

**The six checks:** comment integrity (exactly one comment terminator), figure well-formedness (each SVG parses as XML — a malformed figure renders blank otherwise), no external requests, caption coverage, contract satisfaction (every declared input has a listener, every declared output is written), faded-reveal integrity (the answer sits inside that figure's own closed `<details>` and nowhere else, checked structurally per figure). The page carries a manifest so `validate` works standalone; the manifest omits the reveal *text*, so a learner reading source doesn't find the answer in JSON beside its figure.

**Spec strings are untrusted input.** This is the correction an adversarial review forced, and it is the load-bearing part of the decision. A caption is model-authored text that lands in HTML, in SVG, and (via ids) in generated JavaScript, so "escape carefully" is not a design — it is a hope. What shipped instead: ids are constrained to a safe character set at spec load, so every downstream interpolation is safe by construction; numeric fields are coerced rather than trusted, because a string flowing into an HTML attribute can inject arbitrary attributes including event handlers; the manifest comment is serialized so it cannot terminate itself (a caption containing `-->` — Mermaid edge syntax, a plausible thing to write *about* — would otherwise hand the rest of the comment to the HTML parser); the external-reference scan works per tag attribute rather than as a regex over the document, which both catches `srcset`/`poster`/`data`/`http-equiv` and stops false-positiving on inert prose in a lesson about HTML; and a `Content-Security-Policy` meta tag backs all of it at runtime, because a regex over generated markup can be outrun and a browser policy cannot.

**Explorables get a contract, not JavaScript.** Interactivity is opt-in per lesson and justified per lesson — the evidence for it is inconsistent (smaller effects on factual outcomes, larger on transfer; head-to-head simulation-vs-static comparisons often show no difference), so it earns its place only when a parameter's variation *is* the insight. When it does, the spec declares inputs, outputs, and one arithmetic formula per output, and the wiring is **generated**.

The formula compiler **parses a grammar** rather than filtering an alphabet — the second correction from review, and the one that made the difference between a claim and a guarantee. A token-filter accepts sequences that are individually legal and collectively not JavaScript-arithmetic: `1/*2` opens a comment and swallows every statement after it, a lone `(` is a SyntaxError that kills the whole script block, `min(/1/,2)` smuggles in a regex literal. All three passed the filter and all six checks. Emitting from a parse tree makes the output arithmetic-over-declared-inputs by construction. Two contract rules complete it: every declared input must be *read* by some formula (a slider that moves and changes nothing is exactly the failure the contract exists to prevent, and the outputs↔formulas check alone missed it), and duplicate ids are rejected (`getElementById` silently resolves the first, so the second figure's wiring would be dead but validated).

**Alternatives:** publish to a claude.ai Artifact (rejected as a default — violates privacy-by-architecture; reserved for the deliberate D-0013 derivation step, opt-in and sanitized at that point); a local HTTP server (rejected — a service dependency for a core capability); vendoring `mermaid.min.js` for in-page Mermaid (rejected — ~3MB in a public core repo for something inline SVG already covers offline); trusting the model to produce a correct page (rejected — the specific failure modes are measured, and the cost of a gate is one script run).

**One residual limit, stated rather than papered over:** the reveal is in the page's DOM, so a browser's find-in-page expands closed `<details>`. That is inherent to a static local page. The gate is not a defence against a learner who wants the answer — it is a defence against *receiving* it without choosing to, which is the thing the evidence is about.

**Tradeoff:** a generated page can't be hand-tuned (edits are lost on regeneration) and the validator will occasionally reject a figure the model thought was fine, in exchange for a channel that is private by construction, works offline, and cannot spoil its own pedagogy. Implements Proposal 0003 V2/V3/V4/V5.

## D-0022 · 2026-07-30 · Engine files load on demand; only `system-prompt.md` is static

**Decision:** `SKILL.md` no longer `@`-includes all eight `primer/*` files. Only `system-prompt.md` is statically loaded; the rest are an explicit **on-demand load table** routed per verb, and each verb section names the read it requires before the work it governs.

**Context:** every invocation loaded ~10,900 words (~15k tokens) of engine, including `/primer index` and `/primer profile`, which need almost none of it. Current skill-authoring guidance is the opposite — keep the body small, put detail in files one level deep, load on demand. The forcing function was Wave A: adding figure-authoring instructions and (next) a research protocol on top of an already-maximal static baseline spends the budget on instructions rather than on the learner.

**Alternatives:** leave it static and accept the cost (rejected — the baseline only grows as the engine does, and the cost lands hardest on lessons, where context is most valuable); split the engine into a second skill (rejected — the verbs share the learner model and the register; splitting would duplicate both).

**Tradeoff:** the model must actually perform the reads, which is a weaker guarantee than a static include — mitigated by making the table explicit and imperative ("do not proceed without it") and by naming the read inside each verb's own steps. The honest accounting: a *lesson* still loads most of the engine, so the win is (a) non-lesson verbs, and (b) headroom and ordering — the canon and template arrive when they're needed rather than competing with the Elicit step. Implements Proposal 0003 M1.

## D-0021 · 2026-06-16 · In-progress lesson sidecars (`.STATE.md`) are committed, not gitignored

**Decision:** `lessons/**/*.STATE.md` resume sidecars are **committed and git-synced**, reversing the earlier
"local-only, gitignored" treatment. The sidecar is written as a **self-contained handoff checkpoint** —
capturing what the learner answered (Elicit/Probe), where the diagnosis landed, and what's next — and flushed
at any natural stopping point, not used as a scratchpad that leans on the live session's in-context memory.
Updated `primer/lesson-template.md` (the convention), the core repo `.gitignore` (removed the ignore rule),
and confirmed `tools/init-instance.sh` writes instance gitignores without the rule. (`init-instance.sh`
already did; no change needed there.)

**Context:** the maintainer's portability goal — pause a lesson on machine 1, resume it on machine 2 —
requires the sidecar to sync, and gitignoring it directly blocked that. The earlier "regenerated per session"
rationale only holds for same-machine scratch. Gitignoring `.STATE.md` also contradicted the project's
own load-bearing principle that the private instance is fully git-syncable across machines (D-0001, and the
explicit reason markdown-not-SQLite was chosen in D-0018/D-0020). The one genuine limit is narrow and
inherent: the live Claude session transcript (conversational turns since the last flush) does **not** cross
machines, so cross-machine resume picks up from the last checkpoint written into the sidecar, not mid-dialogue.
The fix for that gap is to flush often, not to gitignore.

**Alternatives:** keep gitignored, accept no cross-machine resume (rejected — defeats the stated goal and
contradicts D-0001 sync); sync the full session transcript too (rejected — machine-local and Claude-session-
bound, not primer's to move; the checkpoint-in-sidecar discipline is the portable subset). Concurrent edits to
the same sidecar from two machines don't arise because the engine enforces max one in-progress session
(SKILL.md constraint); an abandoned sidecar is a cleanup nuisance, not a correctness issue.

**Tradeoff:** the sidecar must be authored as a durable handoff (slightly more discipline per flush, and a
stale sidecar can linger after an abandoned lesson) in exchange for cross-machine resume and consistency with
the all-markdown-git-syncs design. Refines the resume-state design (Proposal 0001's `.STATE.md` path
reconciliation); the path/format from that work stands.

## D-0020 · 2026-06-16 · State layer: markdown is source of truth; Python+SM-2; no committed DB

**Decision:** Resolves Proposal 0002. (a) **Markdown stays the source of truth**; a stdlib Python module
(`tools/primer_state.py`) does the deterministic bookkeeping by reading/rewriting it. (b) **No SQLite** — not
now, and never as a committed source of truth. (c) Scheduler is **SM-2** (lightweight, transparent). (d)
Scripts are **Python 3.11+, stdlib-only** (portable mac/linux/windows, nothing to install). Refines D-0018's
"committed SQLite DB" — the DB idea is dropped.

**Context:** the maintainer delegated the source-of-truth (A/B/C) and scheduler choices, asking for the
best-on-merits option (familiar preferred only if equal-or-better). On merits: the private instance **syncs
across machines via git**, and a SQLite file is binary — git can't merge it, so concurrent/forgotten-pull
edits produce unmergeable conflicts and lost writes. Markdown merges line-by-line and stays human-readable. At
one-learner scale (hundreds of prompts) a script parsing markdown is instant, so SQLite buys nothing here. SM-2
over FSRS because FSRS needs trained parameters and review volume we won't have, and the *habit* (Goal 5)
matters more than optimal intervals.

**Alternatives:** A (DB-of-record + markdown snapshots) and committed-DB hybrids — rejected (binary-in-git
breaks D-0001 sync, no scale benefit); FSRS — rejected for now (needs data; upgradeable later); a gitignored
rebuildable SQLite *cache* — deferred (add only if query needs ever outgrow markdown; never source of truth).

**Tradeoff:** primer owns a small parsing/scheduling module (with tests) instead of leaning on a DB engine, in
exchange for clean git sync, hand-editability (the Open-Learner-Model property), and zero install. Built this
session: `tools/primer_state.py` (`review-due/grade/add/history`, `markers-decay`, `recalibrate-check`) +
`tools/test_primer_state.py` (19 tests, passing); wired into `SKILL.md` and `feedback-protocol.md`.

## D-0019 · 2026-06-15 · Cultivating learning habits & meta-learning is a project goal (GOALS Goal 5)

**Decision:** primer's job is not only to teach content but to **gradually make the learner better at learning** — building spaced-retrieval, active-recall, and metacognitive habits over time. Added as Goal 5 in `GOALS.md`. The spaced-review capability is justified by *habit-formation* (the system grows the habit), not by assuming the learner already reviews.

**Context:** the maintainer stated this directly, and that they personally won't do periodic refreshers today (they skim prior lesson logs). Those reconcile: the system's role is to cultivate the habit the learner lacks, riding the flow they *do* use (the Elicit-step recall in every lesson) and gently expanding — not requiring review, not abandoning it. Matuschak's "Why books don't work": the medium must own the metacognitive scaffolding because the learner can't be assumed to.

**Alternatives:** treat review as the learner's responsibility (rejected — abdicates the scaffolding); force/nag review (rejected — off-register, and the desirable-difficulties illusion means learners undervalue it, so pressure backfires).

**Tradeoff:** more product surface (habit nudges, explaining the *why* of retrieval-over-rereading), in exchange for pursuing the actual goal — a learner who learns better over time, not just well-answered single sessions.

## D-0018 · 2026-06-15 · primer is self-contained; deterministic bookkeeping is code, not in-context LLM work

**Decision:** primer delivers its full core loop (lessons, review, learner model) with nothing but the skill and the user's own data repo — **no external tool or service is ever a requirement** (now a `GOALS.md` non-negotiable). Scripts, code, and a **local SQLite DB committed in the private data repo** are explicitly in-scope as implementation: deterministic bookkeeping (confidence decay, recalibration triggers, review scheduling, miss-counting) should run as code, not as in-context LLM work.

**Context:** maintainer directives — "the primer should be self-contained"; "no problems with scripts/code, even a local sqlite db… not everything has to be pure ai usage (that will become very token and context expensive)." The Wave B feedback loop introduced real arithmetic (decay, triggers, scheduling); doing it by having the model read/rewrite markdown each session is costly and unreliable (LLMs miscount and mis-date).

**Alternatives:** external SRS as the scheduler (rejected — external dependency); all-LLM markdown state (rejected — token/context cost + arithmetic unreliability).

**Tradeoff:** primer owns more code and a state-store design decision, in exchange for self-containment, lower per-session cost, and reliable bookkeeping. Supersedes REQUIREMENTS P7/§11's "an external SRS does the scheduling." The concrete state-layer architecture (what moves to SQLite, source of truth, how inspectability is preserved) is **Proposal 0002** — pending the maintainer's scope decision.

## D-0017 · 2026-06-15 · Minor recalibrate is evidence-triggered with a cap (supersedes D-0004's fixed N=5)

**Decision:** The minor recalibrate fires when **either** M+ calibration-log misses have accumulated since the last one (default M=4) **or** N lessons have passed (default N=8, the cap). **Supersedes the "auto every 5 lessons" cadence in D-0004** (the two-tier minor/deep structure from D-0004 stands).

**Context:** D-0004 admitted N=5 was an untuned guess. A fixed count fires on a schedule blind to whether the model is actually miscalibrated — too late when misses are piling up, wasteful when nothing's wrong. The importance-threshold idea (Generative Agents) triggers reflection on accumulated evidence instead.

**Alternatives:** keep fixed N and just tune it after real data (rejected — tuning a count doesn't fix the blindness to evidence); pure threshold with no cap (rejected — a quiet stretch would never get hygiene, and stale markers wouldn't decay). The cap preserves periodic decay/compaction.

**Tradeoff:** two thresholds to tune instead of one, in exchange for recalibration that responds to how miscalibrated the model actually is. Implements Proposal 0001 T4.

## D-0016 · 2026-06-15 · Design target is ~0.4–0.7σ on transfer-valid assessments; 2σ is folklore

**Decision:** State the system's evidence-grounded effect-size target as **~0.4–0.7σ on transfer-valid (not self-authored) assessments**, and stop citing Bloom's "2-sigma" and "generative-AI tutors at 0.73–1.3σ" as design grounding.

**Context:** `REQUIREMENTS.md §2` grounded the design in figures that don't survive verification — ironic in a project whose top non-negotiable is currency. 2σ traces to unpublished dissertations and never replicated (pooled tutoring ~0.37σ, Nickow 2020; human tutoring ~0.79σ, VanLehn 2011); ITS medians are ~0.42–0.66σ (Ma 2014; Kulik & Fletcher 2016), inflated by local tests; the headline gen-AI RCT is 0.63σ honest (Kestin 2025), the higher figures quantile-derived.

**Alternatives:** keep the aspirational numbers (rejected — they fail the project's own source-grounding rule); drop effect sizes entirely (rejected — a target is useful, and the honest range still motivates the design).

**Tradeoff:** a less impressive headline, in exchange for a defensible bar. Implication captured in the feedback loop: self-authored retrieval prompts inflate, so cold-review scores are a calibration signal, not a mastery/effect-size claim (see D-0015). Verified citations: `docs/engineering/research/2026-06-15-ai-tutoring-and-learning-science.md`.

## D-0015 · 2026-06-15 · The feedback loop gets an external anchor + forgetting-aware confidence decay

**Decision:** Depth-marker confidence moves **both ways** and **decays with time**. Cold retrieval in `/primer review` is the external anchor: a miss lowers confidence and logs a calibration entry; a clean answer to an old prompt raises it. Untouched `[high]` markers drift toward `[med]`/reprobe at minor-recalibrate. Review scores are recorded as a calibration signal, explicitly *not* a mastery metric.

**Context:** The loop updated the model only from its own prior assessments, and confidence only ratcheted up — a closed self-assessment loop that drifts optimistic imperceptibly (Boucle "Optimism Feedback Loop"), compounding the BKT monotonicity gap (no forgetting). This worked *against* the goal that the profile gets more true with use.

**Alternatives:** a formal forgetting model (FSRS/Half-Life Regression) per marker (rejected for now — heavier than warranted before real lesson data; revisit under Proposal 0001 T3); leave the loop self-referential (rejected — the drift is the core risk a self-training system must defend against).

**Tradeoff:** the anchor is coarse and the prompts are self-authored, so review scores can't be read as effect sizes — accepted, because "the estimate survived delayed recall" is still the strongest non-self-generated signal available without external assessments. Implements Proposal 0001 C2 + T1 + E1.

## D-0014 · 2026-06-15 · The public engine carries no hardcoded learner

**Decision:** The engine (`primer/*`) is learner-agnostic. `system-prompt.md` reads the learner from `$DATA_DIR/learner/profile.md` rather than asserting a fixed bio; senior-peer/meetup is the *default* register, overridable by the profile; the source canon is framed as a domain *starter pack*, not a universal canon; the lesson-template domain list is per-instance, not a fixed enum.

**Context:** The public core hardcoded the maintainer's bio ("15+ years … technical lead …"), a backend-only canon, and a five-value domain enum — while the README promised "any learner and any goal." This put personal data in the public repo (violating the sharable-without-leaking goal) and mis-onboarded a stranger. It is also a pedagogical miscalibration: an engine that assumes an expert under-scaffolds novice adopters, and over/under-scaffolding is a measured harm (expertise reversal, asymmetric — Tetzlaff 2025).

**Alternatives:** physically split the backend canon into the maintainer's instance and ship a thin starter, or ship multiple domain packs (deferred — Proposal 0001 ⚑ decision; this change does the *framing* now and leaves the content move for later); keep the bio and document it as "the reference learner" (rejected — still personal data in the public core).

**Tradeoff:** the senior-peer voice is now explicitly a default rather than the identity, so the engine reads slightly less opinionated up front — accepted, since the non-negotiable register traits (no sycophancy, productive struggle, currency, confidence-honesty) are preserved as universal. Implements Proposal 0001 C1 (and fixed a stale `profile.md`→`topic-index.md` depth-marker path in `anti-patterns.md`).

## D-0013 · 2026-06-15 · Lessons are private/personal, not shareable-by-default

**Decision:** Lesson artifacts are personal — calibrated to the learner — and live only in the private instance, alongside the profile. The public core ships no personal lessons. Publishing is a deliberate, separate step. **Supersedes the lesson-sharing aspect of D-0001** (which framed "only lessons are sanitized," implying lessons were the shareable surface).

**Context:** The point of the project is deep personalization; a lesson is shaped by the learner's profile, gaps, and scenarios, so it's as sensitive as the profile. Calling lessons "shareable" and sanitizing them by default both undercut that and add friction.

**Alternatives:** lessons sanitized-and-public-by-default (rejected — caps personalization, leaks calibration signal); a public/private split per lesson (rejected — premature).

**Tradeoff:** no public lesson corpus for now. A future **derivation skill** will turn a chosen personal lesson into a sanitized, shareable artifact on demand — sanitization happens at that step, not on every lesson. Resolved: `examples/` removed from the public core (no provisional public lessons); samples will come from the derivation skill.

## D-0012 · 2026-06-15 · Rename to `primer`; skill name from symlink; `${CLAUDE_SKILL_DIR}` for engine includes

**Decision:** Skill renamed `learn-me-up` → `primer`. The command name is set by the installed symlink name (`~/.claude/skills/primer`), not frontmatter or the repo dir name. Engine `@`-includes switched from absolute `$HOME/...` paths to `@${CLAUDE_SKILL_DIR}/primer/...`.

**Context:** The Wave-2 rename risked breaking the live skill (frontmatter/symlink/path mismatch) and the local-dir move risked breaking the session working dir.

**Findings (via claude-code-guide):** command name derives from the skill dir/symlink name; `${CLAUDE_SKILL_DIR}` resolves to the skill's install location at runtime.

**Tradeoff:** the physical repo dir name and the local-dir move become cosmetic — nothing depends on them. Engine includes are now location-independent, so the GitHub repo rename and local-dir move carry zero functional impact.

## D-0011 · 2026-06-15 · Engineering session/decision logs in the public core

**Decision:** Track development "why" in `docs/engineering/` — `GOALS.md` (north star), `DECISIONS.md` (this file), `sessions/` (per-session logs) — plus a `/session-start` / `/session-end` mechanism.

**Context:** Git records what changed; the reasoning and rejected alternatives were living only in chat. Need durable design memory to maintain focus and prevent drift across sessions.

**Alternatives:** keep it in commit messages only (rejected — no room for tradeoffs/alternatives, not browsable as a design narrative); a single CHANGELOG (rejected — conflates what/why).

**Tradeoff:** a small per-session documentation cost, paid back as anti-drift and onboarding for future contributors. Logs live in the public core (they document the engine and carry no personal data).

**Format basis:** adapted the maintainer's existing session-skill convention from the public `~/personal/card-game` project (session_start/end + numbered notes + pending-tasks + continuation), with two primer changes: a `GOALS.md` north-star read for anti-drift, and a dedicated ADR-style `DECISIONS.md`. Implemented as **modern skills** (`.claude/skills/<name>/SKILL.md`), not legacy `.claude/commands/`. The proprietary work repos were not read.

## D-0010 · 2026-06-15 · Project name is "primer", not "the-primer"

**Decision:** Name the project/repo/skill `primer`.

**Context:** "the-primer" reads truer to the source material but the leading "the" gets dropped or questioned in practice.

**Tradeoff:** slight loss of fidelity to *The Diamond Age* framing for everyday memorability. Internal engine directory `primer/` and the skill name share the word — acceptable (different namespaces).

## D-0009 · 2026-06-15 · Data-repo layout mirrors the core (`learner/` + `lessons/`)

**Decision:** The private data repo root contains `learner/` (state) and `lessons/` (artifacts); `$DATA_DIR` points at the root.

**Context:** Initial scaffold flattened state to the data-dir root, which contradicted the `learner/…` paths used throughout the protocol docs.

**Alternatives:** flat root with bare filenames (rejected — would have required rewriting ~13 references across the engine docs and lost the state/artifact grouping).

**Tradeoff:** one extra path segment, in exchange for a clean wholesale migration (move existing `learner/` + `lessons/` as-is) and zero protocol-doc churn. Dev-fallback ($DATA_DIR = core repo root) then works unchanged.

## D-0008 · 2026-06-15 · init scaffolds locally and prints commands; never calls GitHub

**Decision:** `tools/init-instance.sh` scaffolds the data dir, git-inits it, writes the per-machine config, and **prints** the `gh`/`git` commands for the user to run.

**Context:** The public core can't assume how others host or auth their private data.

**Alternatives:** auto-create via `gh` (rejected for the core — assumes gh auth and a hosting choice); point-at-existing only (rejected — more manual for the common case).

**Tradeoff:** one manual push step, in exchange for portability across unknown user setups. (For the maintainer's *own* instance migration, using `gh` directly is fine — that's not the core's job.)

## D-0007 · 2026-06-15 · Per-machine data pointer in `~/.config/primer/config` (XDG)

**Decision:** The skill resolves `$DATA_DIR` from `~/.config/primer/config`.

**Context:** The same private data repo is cloned to different paths on personal vs. work machines.

**Alternatives:** gitignored pointer file in the core (rejected — lost on re-clone); env var (rejected — invisible, easy to forget on a new machine).

**Tradeoff:** a config file outside both repos to manage, in exchange for surviving re-clones and being naturally per-machine.

## D-0006 · 2026-06-15 · Currency: canon is a vetted floor, not a ceiling

**Decision:** The allowlist is a pre-vetted *starting set*; every lesson runs a mandatory source-discovery pass beyond it; the stale-list + stale-criteria are the real currency guardrail; load-bearing finds get promoted back into the floor.

**Context:** A closed allowlist would freeze knowledge at list-authoring time — the opposite of the currency goal.

**Alternatives:** strict allowlist (rejected — restricts current info); no canon at all (rejected — discards vetting already done, every lesson re-explores from scratch).

**Tradeoff:** per-lesson search cost, in exchange for non-negotiable currency plus a floor that ages forward through use.

## D-0005 · 2026-06-15 · Micro-feedback is silent (inferred), never asked

**Decision:** The Primer infers engagement/difficulty/style-fit from the conversation and records it; it does not ask end-of-lesson rating questions.

**Context:** Explicit rating prompts read as the fluff the learner profile explicitly rejects.

**Tradeoff:** inference is noisier than a direct answer, but avoids friction and stays in-register. Patterns get confirmed across sessions via the calibration log, not a single self-report.

## D-0004 · 2026-06-15 · Two-tier recalibration (minor auto every 5, deep on demand)

**Decision:** A lightweight minor recalibrate auto-runs every 5 lessons (compacts volatile state, shows a diff); a deep recalibrate the user invokes rewrites stable traits and goals.

**Context:** An append-only loop accretes volatile state and never corrects the model; but stable traits shouldn't be rewritten on one session.

**Alternatives:** only-manual (rejected — drift goes uncaught); only-automatic deep (rejected — too heavy to run often, risks over-fitting traits).

**Tradeoff:** N=5 is a guess to tune. Two mechanisms instead of one, in exchange for cheap continuous hygiene + deliberate, evidence-based trait changes.

## D-0003 · 2026-06-15 · Feedback loop runs at three timescales; stable/volatile split

**Decision:** Capture silently within a lesson, capture signals at lesson end (calibration log + confidence/evidence on depth markers), recalibrate periodically. Stable traits → `profile.md`; volatile state (depth markers, ZPD edges, calibration misses) → `learner/`.

**Context:** The original loop only updated at session end and mixed stable traits with volatile depth markers in one file, so the file churned and traits were never deliberately revisited.

**Tradeoff:** more files and more moving parts, in exchange for a profile that gets more true with use and is honest about confidence.

## D-0002 · 2026-06-15 · Intake = self-report + one live diagnostic probe per domain

**Decision:** The cold-start interview grounds each self-rated domain with a single live diagnostic probe (causal/counterfactual/critique), and records the gap at low confidence.

**Context:** Self-rated skill level is unreliable in both directions; a blank or self-report-only profile mis-calibrates the first lessons.

**Alternatives:** self-report only (rejected — unreliable); placement-exam depth (rejected — too much onboarding friction).

**Tradeoff:** ~30–45 min onboarding and one probe's worth of uncertainty per domain, in exchange for a first profile grounded in demonstrated behavior. Real depth is refined by later lessons.

## D-0001 · 2026-06-15 · Privacy via class/instance repo split, not a public-safe profile

**Decision:** Separate a public core (engine) from a private instance data repo (profile + lessons). The profile is private and may be rich; only lessons are sanitized.

**Context:** The original model made the profile "public-safe," which capped its richness — the genuinely useful tailoring signal (real stack, stakes, anxieties) couldn't be stored. The maintainer also needs profile + lessons synced across two machines.

**Alternatives:** two files (public + gitignored private) in one repo (rejected — superseded; doesn't give cross-machine sync); keep fully public-safe (rejected — caps quality); all data gitignored local-only (rejected — no sync).

**Tradeoff:** managing two repos and a private remote (trust boundary: private GitHub repo, not local-only), in exchange for a rich profile, clean sharing, and git-based multi-machine sync.
