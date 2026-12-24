# Proposal 0005 — A learner frontend, a presentation protocol, and animated figures

> **Status:** accepted with revisions, 2026-12-23. Written 2026-12-18. **Read *Revision 1* first: where it and the original text disagree, the revision wins.** The first slice is built (D-0034).
>
> **Evidence base:** a review of fourteen animation and agent-UI libraries against this repo's constraints (license, maintenance activity, coupling, install weight), checked against GitHub metadata on 2026-12-18; the MCP Apps client matrix on modelcontextprotocol.io and Anthropic's MCP Apps docs; and Proposal 0004's portability audit, which this proposal builds on rather than repeats.
>
> **Motivation (maintainer).** Working purely in the CLI limits how information can be presented. It is too low-level for most users and is hurting adoption. A dedicated UI with animation and display capabilities would make the project far more approachable. The README already concedes the problem in one sentence: "Running it takes Claude Code, so that part is technical. What you point it at is not." This proposal is about removing that sentence.
>
> **Item IDs.** `P` = presentation protocol, `F` = figure animation, `U` = the frontend itself, `H` = hosts (how the frontend reaches the agent), `L` = library choices. Each item names the goal it serves and the non-negotiable it could threaten, per the `GOALS.md` anti-drift checklist.
>
> **Dependency.** Proposal 0004 Wave V items V1–V3 (figure geometry repair, and V3 channel parity in particular) land first. Animating a figure whose labels sit inside its boxes makes the defect move; it does not fix it. V4 is *not* a prerequisite: F4 below absorbs it. V5 (the Mermaid channel) is independent of this proposal either way.

---

## Revision 1 — 2026-12-23

Made after a working prototype was driven from a live session, and after the maintainer decided scope: attach to the learner's existing session, let React draw everything and retire the current drawings, and target a local browser on Linux and macOS.

**The maintainer's two conditions, which every later wave must keep:**

1. A finished lesson is saved and reads back statically, with no session and no server.
2. Every lesson can be picked up again after the learner walks away in the middle of it.

| Item | Original | Now |
|---|---|---|
| P1 events | Reveal text stays out of event arguments | Also the figure values that give the answer away (`held`), stripped by the bridge until the reveal |
| P2 invocation | Bash, SDK tools or MCP tools per host | Bash commands only: `tools/primer_present.py` |
| P3 checkpoint | Beats recorded in `.STATE.md` | Beats recorded in an append-only `<slug>.lesson.jsonl` beside it, kept after the lesson. `.STATE.md` keeps the plan and diagnosis |
| P4 terminal rendering | Every event renders in the terminal too | The terminal path is unchanged. New figures get text versions as the current ones move over |
| F1–F4 drawing | Steps and motion added to `primer_view.py` | Built in the React library. `primer_view.py` keeps checking, terminal figures and existing pages until its forms have moved |
| U1 bundle | One bundle, two hosts | One source, two pages: `live` and `review` (the saved lesson) |
| H1 local app | A server running the Agent SDK | Dropped. It needs an API key for each learner (D-0034) |
| H2 Claude Desktop | Second host | Shelved |
| Dependency on 0004 | V1–V3 first | V3 only (a false claim in the terminal). V1 and V2 repair drawings that are being retired |

**Figures the learner base needs**, beyond the six systems forms: music (fretboard, tab with playback, rhythm grid), tabletop games (dice odds, turn flow, zone map, annotated sheet), 3D printing (model viewer, layer slider, overhang view), and for any subject a graph with sliders, a data chart, and a labelled drawing assembled from a fixed set of shapes. No figure is drawn by model-written code.

**Text roles.** The tutor marks what words mean and the page decides how that looks: key term, words tied to a figure part by its color, worked sum, question. Roles are added sparingly; if everything is styled nothing stands out.

**Order from here:**

1. ~~Connection, journal, resume, saved page, lesson screen, first three figures~~ (built)
2. Teach one real bass lesson and one real RPG lesson through it, and fix what that shows
3. Graph with sliders and the labelled drawing
4. Move the six existing forms over, keeping old lessons readable, then retire the Python drawings
5. 3D viewer, then tab with playback
6. Topic map and review panel (U3, U4)

---

## The shape of the answer

Primer already separates *what a figure claims* (the spec, authored by the model) from *how it is drawn* (templates in `primer_view.py`). D-0023 made that choice for correctness: model-authored geometry and model-authored JavaScript fail in measurable ways. This proposal extends the same separation one level up, to the whole lesson:

- **The model decides what happens next in the lesson.** Say this, show that figure, ask for a prediction, reveal the blanked part, record the recap.
- **The frontend decides what that looks like.** Layout, motion, typography, the reveal animation.
- **A small, documented protocol sits between them.** It is the seam that keeps the frontend vendor-agnostic and keeps the model out of UI code.

Nothing in this proposal lets the model write a component, an animation or a line of JavaScript. If an item appears to, it is wrong.

---

## Wave P — The presentation protocol

### P1 — Lesson beats become typed events that refer to content, not carry it

Today a lesson is a stream of markdown in a terminal, with figures as ASCII and a `file://` link for the rich page. A frontend that only receives prose can do little better than a chat window with nicer fonts.

**Change:** define a small set of presentation events. The important design rule is that **events carry references, not content the learner must not see yet.** Figure specs already have one home during a lesson: the `.STATE.md` sidecar (`lesson-protocol.md` figure beat, step 1; D-0021). Events point into it by id.

| Event | Arguments | Effect |
|---|---|---|
| `say` | markdown | narrative panel |
| `show_figure` | figure id | loads the spec from the sidecar, renders it **with every blanked element held out and the `reveal` and `invariant` text stripped** |
| `ask` | ask id, prompt, kind (`predict`, `explain`, `recall`, `choose`), optional figure id | question card; the learner's answer returns as the next user turn, tagged with the ask id |
| `reveal` | figure id, blank ids (default: all of the figure's blanks), the ask id it answers | animates the named blanks in, shows the reveal text, and shows the learner's answer to that ask beside it (F2) |
| `recap` | takeaways the learner stated, corrections | recap card, then the artifact link |
| `progress` | topic, marker change with confidence, review items added | topic map / progress strip |

This fixes three things at once:

- **No early answer.** The model never puts the reveal text into an event's arguments, so it never shows up in a transcript, a tool card or a log before `reveal`. That is the same rule as D-0023's faded-reveal integrity gate, applied to the event stream instead of the page.
- **One place figure content lives.** The model authors the spec once, into the sidecar, exactly as the figure beat already says. The sidecar's figure blocks become the artifact's at Recap, as they do today. There is no second copy to drift (D-0023: the page "must not become a second place where figure content lives").
- **Reveals target what was actually blanked.** Blanks are element ids or the fixed keys the templates define (`tail`, `progress`, `boundary`). `reveal` names them directly, so a figure with two blanks can reveal them one at a time, and a `curve` with `blank: ["tail"]` reveals without needing a build step called `tail`.

The event schema lives in the public core as a JSON Schema file next to `primer_view.py` and is validated with the same gates (hostile-input tests in the first commit, per the review-loop lesson in `pending-tasks.md`).

*Serves:* Goal 3 (low-friction onboarding), and honesty about what the system shows. *Threatens:* Self-contained, unless the CLI can emit these events with nothing installed. See P2.

### P2 — The events are a stdlib script; each host exposes it its own way

Plain Claude Code has no `say` or `show_figure` tool, and adding one would need an MCP server or other install, which the Self-contained non-negotiable forbids. So the events are not, at bottom, host tools.

**Change:** implement every event once, as a command of a new stdlib-only script, `tools/primer_present.py`:

```
primer_present.py show   <sidecar> --id fig2
primer_present.py ask    <sidecar> --ask a3 --kind predict --figure fig2 --prompt "..."
primer_present.py reveal <sidecar> --id fig2 --blank m3 --answers a3
```

Each host exposes the same functions in the way it can:

| Host | How the events are invoked |
|---|---|
| **CLI (stock install)** | the skill runs `primer_present.py` through Bash, the way it already runs `primer_view.py` and `primer_state.py`. Nothing to install. |
| **H1 local app** | the server registers the same functions as Agent SDK tools |
| **H2 MCP App** | the MCP server exposes the same functions as MCP tools |

Because the CLI invocation passes only ids, the Bash command line the learner sees does not contain the answer either.

**What each command does, whichever host calls it:**

1. **Writes the beat into the sidecar** (P3).
2. **Renders for the terminal**, on stdout (P4).
3. **If a frontend is attached, emits the event** to it as JSON. H1 and H2 receive it directly. A CLI session can optionally point at a running local frontend (`--frontend <url>` or a config key) to get the rich view beside the terminal. With nothing attached, this step is skipped.

A frontend that disappears costs step 3. The lessons, the learner model and the data repo are untouched.

*Serves:* Self-contained, structurally, and 0004's portability directive (the event layer has no vendor surface). *Threatens:* nothing.

### P3 — Every event is checkpointed in the sidecar, so `/primer resume` still works

D-0021 makes the `.STATE.md` sidecar the cross-machine resume checkpoint. If events streamed only to a browser, a server crash between an `ask` and its `reveal` would lose the prediction beat.

**Change:** `primer_present.py` records each beat in the sidecar before rendering anything:

- `show_figure`: the figure is marked shown (its spec is already there, authored at figure-beat step 1).
- `ask`: the pending ask (id, kind, prompt, figure) is written as an open item.
- the learner's answer: recorded against its ask id when the next turn arrives.
- `reveal`: the revealed blank ids are recorded and the ask is closed.

`/primer resume` reads the open items and restores the beat: the figure with the right blanks still held out, and the question still waiting. This is ordinary sidecar content, so it syncs with git like the rest of it.

*Serves:* D-0021, and the frontend's reliability. *Threatens:* nothing.

### P4 — The terminal renders every event, and is honest about the forms it cannot draw

`primer_view.py` has terminal renderers for four forms only: `sequence`, `layers`, `quorum` and `timeline`. `curve`, `state` and explorables have none, and `lesson-protocol.md` already hands them off with `render --upto` and a `file://` link.

**Change:** the terminal rendering of each event:

| Event | Forms with an ASCII renderer | `curve`, `state`, explorables |
|---|---|---|
| `say` | text | text |
| `show_figure` | blanked ASCII figure | `render <sidecar> --upto <id>`, the `file://` link, and the caption (never the invariant, which is gated with the reveal) |
| `ask` | prompt | prompt |
| `reveal` | unblanked ASCII figure plus the reveal text | re-render the page with the blanks filled, the link again, and the reveal text in the terminal |
| `recap`, `progress` | text | text |

An ASCII renderer for `state` is a reasonable follow-up (already listed in `pending-tasks.md` under Wave A follow-ups), and when it lands that form moves to the left column. Until then the hand-off is the behaviour, not a gap.

**Test obligation, scoped to what exists:** every event type has a terminal rendering with a test. For the four ASCII forms, the terminal and the frontend state the same claims, which generalizes the channel-agreement test from 0004 V3. For the hand-off forms, the test asserts the hand-off: the link is printed, `--upto` stops at the right figure, and nothing gated with the reveal appears before `reveal`.

*Serves:* honesty about what the system shows the learner. *Threatens:* nothing.

---

## Wave F — Figures that build, not figures that appear

### F1 — Each figure template gains an ordered build sequence

The six forms already have a natural reading order: a `sequence` figure is a series of messages; a `state` figure is states then transitions; a `curve` is axes, then the series, then the annotation. Today all of it lands at once.

**Change:** each template declares its build steps from the spec it already receives. The model does not author steps. A `sequence` spec with five messages has five steps because it has five messages. The frontend plays them in order with forward/back controls, and the learner can scrub.

**Build steps and blanks are separate things.** A step is a stage of drawing; a blank is an element held out until `reveal`. When a step contains a blanked element, the step draws an empty slot in its place and continues. Revealing a blank never depends on which step it sat in.

This is the one idea worth taking from motion-canvas (see L3): an explanation as a series of steps, each timed to the narration. Primer gets it without the dependency because the templates already know the structure.

*Serves:* the maintainer's presentation request, and the multimedia evidence in 0003 (text plus diagram, shown in step with the explanation). *Threatens:* nothing, provided F3 holds.

### F2 — The prediction beat gets its own animation

The faded-diagram pattern (0003 V1, `diagramming.md`) is the highest-value visual in primer: blank the causal step, ask for a prediction, reveal. In the terminal the reveal is a second rendering (P4). On the page it is a fade.

**Change:** a blanked element renders as a visibly empty slot that holds the learner's eye while they answer. `reveal` animates the real element into it and shows the learner's answer to the linked ask beside it. Right or wrong, the learner sees their answer next to the true one, which is the immediate corrective feedback 0004 E4 says a retrieval beat must have. The pairing works because `ask` has an id and `reveal` names it (P1).

*Serves:* productive struggle and E4. *Threatens:* nothing.

### F3 — Motion carries meaning or it does not ship

The seductive-detail finding (0003) applies to motion as much as to images: animation that carries no invariant costs attention. Rules, stated in `visuals.md` once this lands:

- Motion shows order, causation or change. It never decorates.
- UI transitions stay short (150–300 ms); figure steps are learner-paced, never on a timer.
- `prefers-reduced-motion` replaces every animation with an instant state change. The figure must read identically without motion.
- Never color-only, already a rule, extends to never motion-only.

*Serves:* the seductive-detail evidence. *Threatens:* nothing.

### F4 — The explorable plot (0004 V4) moves here

0004 V4 proposed a declared plot for explorables, so a slider moves a marker along a curve instead of changing two numerals. In a frontend this is a natural component: a `curve` figure with a draggable point bound to the explorable's declared input. It belongs here rather than in Wave V, so it is built once. That is why the Dependency note above lists V1–V3 and not V4.

The contract change V4 described (an optional declared plot: x input, y output, axis bounds; generated wiring; hostile-input tests per D-0023) still applies. Build it in `primer_view.py` so the local view page gets it too.

---

## Wave U — The frontend

### U1 — One web bundle, two hosts

**Change:** build the frontend as a single static web bundle (React, built ahead of time, shipped in the core under `frontend/dist/`) that renders the P1 events. It makes no external requests, in keeping with the view page's rule in `visuals.md`. Fonts, icons and code are all bundled.

The bundle does not know which host it runs in. H1 and H2 are adapters, in the same spirit as 0004 D2's `--deliver local|artifact|serve`.

*Serves:* Goal 3. *Threatens:* Self-contained, only if the bundle becomes required. It is an optional install, and the CLI path stays complete (P2, P4).

### U2 — First slice

Build the smallest version that changes how primer feels, then grow it with real use:

1. **Lesson screen.** Narrative panel, figure stage with step controls (F1), question card for `ask`, the reveal (F2). This is where the adoption problem is.
2. **Topic map.** Read-only, from `topic-index.md` (U3). Depth markers with confidence, drawn so low confidence looks visibly uncertain (`GOALS.md`: no certain-looking guesses). Clicking a topic starts a lesson.
3. **Review panel.** Items due from `review-queue.md`. **The panel collects the learner's answer; it does not grade it.** See U4.

Out of the first slice: profile editing, intake in the UI, settings, account features. Intake stays in the CLI until the lesson screen has been used for real.

### U3 — State reads go through read-only script commands

The frontend never parses `learner/*.md` itself, so markdown stays the source of truth (D-0020) with one parser, not two. But `primer_state.py` has no command that only *reads* the topic index today: `markers-decay` rewrites it, and none of the existing commands print JSON.

**Change:** add read-only commands to `primer_state.py`, each with `--json`:

| Command | Reads | Used by |
|---|---|---|
| `markers --json` (new) | `topic-index.md`: domain, depth, confidence, last evidence date | topic map |
| `review-due --json` (add flag) | `review-queue.md` | review panel |
| `hatch-trend --json` (add flag) | escape-hatch counts | maintainer debug view only |

Read-only means they never write a state file, and that gets a test: run each against a fixture instance and assert the files are byte-identical afterward.

**Who calls them depends on the host.** In H1 the local server runs them and serves the JSON to the page. In H2 the bundle runs in the host's iframe and cannot run Python, so the MCP server exposes each read as an MCP tool that wraps the same command. In both cases there is one implementation, in `primer_state.py`.

*Serves:* D-0020 and D-0018. *Threatens:* Privacy, only if the frontend sends state anywhere. It runs locally, and the data never leaves the machine except through the model session the learner already uses.

### U4 — Review grades go through the model and the bookkeeping, never around them

`SKILL.md`'s `/primer review` has the Primer grade the learner's recall, then wire each grade back into the model: on a miss, append a `retention-miss` entry to `calibration-log.md` and lower that domain's depth-marker confidence; on a clean answer to an old prompt, confirm or raise confidence; record the session once with `review-history`. `review-grade` itself only reschedules. A panel that called `review-grade` directly would requeue the item and skip the rest, leaving a confident marker the evidence no longer supports.

**Change, in two parts:**

1. **The panel sends the learner's answer to the model session as a turn.** The model grades it, against the same rules as the CLI, and calls the bookkeeping. The panel never decides the grade.
2. **Move the miss wiring into code.** Extend `review-grade` (or add a wrapping command) so that `again` also appends the `retention-miss` entry and applies the confidence drop, the way D-0018 moved other bookkeeping out of prose. Then the CLI and the panel cannot diverge, and a model that forgets a step under load cannot leave the learner model overconfident.

Part 2 lands before the review panel ships, and is worth doing for the CLI on its own merits.

*Serves:* honesty about confidence, and D-0018. *Threatens:* nothing.

---

## Wave H — How the frontend reaches the agent

### H1 — Local app first: a small server running the agent loop

**Change:** an optional local server (`tools/primer_serve.py`) that serves the bundle on localhost, runs the primer skill through the Claude Agent SDK with the `primer_present.py` functions registered as tools (P2), and streams events to the page over a WebSocket or server-sent events. The learner runs one command, or the desktop app launches it, and a browser tab opens.

This is 0004 D3's recommended return channel (a localhost server, pure web standards) with the agent loop moved inside it. It is the host primer fully controls, so it is the one to build against first.

**Coupling, stated plainly:** the Agent SDK is a vendor SDK and needs an install, which breaks the stdlib-only rule. That is acceptable for an optional component and not acceptable for the core. The SDK sits behind one module. Swapping the model means replacing that module, because the protocol, the event script, the bundle and the data repo know nothing about it.

**Open question for the maintainer:** the SDK authenticates with an API key or a Claude subscription login depending on version and terms. Which one a non-technical user can realistically set up decides whether H1 actually removes the friction it is meant to remove. Check this before building, not after.

*Serves:* Goal 3. *Threatens:* Self-contained if it becomes required (it does not; P2), and the portability directive if the SDK leaks past its module.

### H2 — MCP App inside Claude Desktop: the larger adoption win

The users primer is losing are the ones who will never open a terminal, and many of them already have Claude Desktop installed. MCP Apps let an MCP server ship a UI that renders inside the chat.

**Change:** a local MCP server that exposes the P2 event functions and the U3 reads as MCP tools, and serves the same bundle as its UI resource. The learner gets the lesson screen inline in a normal Claude Desktop chat.

**Reach, stated precisely:**

- **Claude Desktop: yes.** A local server runs on the learner's machine with access to their data repo.
- **claude.ai on the web: no.** The web client cannot reach a server on the learner's machine (0004 D1). Reaching it would need a remotely hosted server holding the learner's data, which is the hosted service this proposal rules out. Web-only users stay out of reach, and that is accepted.

**Install, stated honestly:** a local MCP server is not a one-click connector. In Claude Desktop it is added either as an entry in the desktop config file or as a packaged desktop extension. The extension is the route to aim for, since it is the one a non-technical user can follow. Either way the server needs Python and the primer core on disk, so `docs/agent-setup.md` gains an H2 path, and the paste-and-go setup flow (#24) is the natural place for it.

**Status as of 2026-12-18:** the MCP Apps client list on modelcontextprotocol.io includes Claude and Claude Desktop, and Anthropic's MCP Apps guide uses Claude Desktop as the test target. 0004 recorded `ext-apps` #671 (UI resource fetched, no iframe) as open on 2026-10-14; a Windows report in that issue dated 2026-05-27 had no resolution in what was found. **Verify on all three desktop platforms before committing to H2.** Hosts may also tear down the connection if the app does not declare its CSP; the bundle's no-external-requests rule helps here.

**The limit 0004 D5 named still applies:** primer's pedagogy lives in `SKILL.md` prose, and prose does not travel through tool definitions the way it does through a skill body. H2 needs the protocols delivered as MCP prompts or server instructions, and a lesson in the Chat tab must be tested against the same sycophancy eval and lesson checks as the CLI. If it teaches worse, it does not ship as the default.

**Why not start here:** MCP is the least vendor-coupled channel available (0004 D3), but the rendering half is still settling and primer controls none of the host. Build H1, prove the protocol and the bundle, then add H2 as a second adapter.

*Serves:* Goal 3, most directly of anything in this proposal. *Threatens:* the pedagogy, if the Chat-tab lesson is not held to the same evals.

---

## Wave L — Library choices

Fourteen libraries were reviewed. The ones below are the ones relevant to this proposal. Reference clones of the three adopted libraries live in `~/projects/tooling/` on the maintainer's machine. That is a convenience for development and not part of this repo.

### L1 — Adopt: motion (React) for UI transitions and figure steps

MIT, very actively maintained, the standard React animation library. It handles layout transitions between beats, enter and exit of question and recap cards, and spring-based step transitions in figures. It is bundled at build time, so it adds no runtime request.

### L2 — Adopt selectively: affectui components, copied in as source

MIT. Each component is one `.tsx` file with styles included and no animation-library dependency, installed by copying the source into the repo. That suits a project that wants to own its code. Candidates for U2: `text-reveal`, `thinking-loader` (while the agent works), `progress-tracker`, `number-ticker` (marker changes), `rating`, `message-actions`, `tips-panel`.

**Exclude the agent-trace components** (tool-call cards, agent trees, traces). Showing a learner the agent's tool calls is the low-level presentation this proposal exists to remove. Note that the project has a paid Pro tier; only the free MIT items are in scope, and each copied file keeps its license header. It is a young project (created 2026-10), so copy the source in rather than tracking upstream.

### L3 — Borrow the idea, not the dependency: motion-canvas

Its core idea, an explanation built as a series of steps timed to narration, is F1. The library itself is effectively dormant: last release v3.17.2 on 2024-12-14, last code commit 2025-02-16. Do not depend on it.

### L4 — Do not adopt: Remotion (and its agent skills)

Remotion is source-available, not open source. Its license requires a paid company license for for-profit organizations above three employees. Primer is a public core that other people install, and depending on Remotion would hand that obligation to every company that uses it. Its agent skills also teach the model to write Remotion components, which is exactly the model-authored UI code D-0023 rules out.

**One legitimate use outside the engine:** the maintainer, as an individual, may use it free to produce a demo video for the landing page or pitch deck. That helps adoption and adds nothing to the core.

### L5 — Defer: manim, as an optional pre-rendered clip channel

Manim is the strongest of the video tools for mathematical and physical explanation, and models write it well. It is also heavy (ffmpeg, cairo, pango, often LaTeX), slow to render (seconds to minutes per clip), and its output is a video, not an interactive figure. That breaks stdlib-only and fits poorly with a prediction beat.

If a real lesson shows a need the six forms cannot meet, the shape is the same as the figures: a small library of parameterized scene templates, the model supplies values, never scene code, and clips render in the background during the learner's thinking time (0004 Wave P, beat-independent prefetch only). Optional install, never required. Not before the frontend exists.

### L6 — Rejected for this use

lottie-web (After Effects export pipeline; upstream slowed, last push 2025-09), two.js and lume (overlap with SVG templates and three.js), TweenJS (unmaintained since 2023), shifty and ola (covered by motion), konva (a fine canvas scene graph, but primer's figures are SVG and should stay inspectable; reconsider only if the topic map needs dragging at scale).

---

## What this proposal does not recommend

- **Letting the model author UI, animation or scene code.** Every visual decision is a template or a component, written once and tested.
- **Putting gated content in event arguments.** Reveal text, invariants and blanked elements travel only with `reveal`.
- **Making the frontend required.** The CLI stays a complete, tested renderer of the same lessons, with nothing installed.
- **Letting the frontend grade or write learner state.** It reads through read-only commands and sends answers to the model; bookkeeping stays in `primer_state.py`.
- **Showing the agent's internals to the learner.** No tool-call cards, traces or token counts in the learner UI. A debug view for the maintainer is fine, behind a flag.
- **Publishing lessons through the frontend.** The view stays local and private (`visuals.md`). Publishing remains the deliberate derivation step it already is.
- **A hosted primer service,** including a remote MCP server to reach claude.ai on the web. That is a different project with different privacy obligations.

---

## Suggested order

1. **0004 Wave V1–V3** (geometry repair, V3 parity first). Prerequisite.
2. **U4 part 2.** Move the review-miss wiring into `primer_state.py`. Small, and worth it for the CLI alone.
3. **P1–P4.** The event schema, `primer_present.py`, sidecar checkpointing, and the terminal renderings. This is valuable on its own, since it makes the CLI and page channels agree by construction and makes figure beats resumable.
4. **F1 + F3**, and **F4** (the explorable plot), in `primer_view.py`'s templates. Steps are declared by the templates and work on the existing view page before any frontend exists.
5. **U3** read-only commands.
6. **H1 + U1 + U2.1.** Local server and the lesson screen. First real use.
7. **F2, U2.2, U2.3.** Reveal animation, topic map, review panel.
8. **H2**, after verifying MCP Apps rendering on all three platforms, packaging the server as a desktop extension, and passing the Chat-tab lesson against the existing evals.
9. **L5** only if a real lesson needs it.

## A note on what this proposal is betting

The bet is that primer's adoption problem is presentation, not pedagogy. The tutoring works for people willing to sit in a terminal, and the frontend lets the same tutor reach people who are not. The risk is the obvious one: a polished UI makes it easy to drift toward delivering content smoothly, which is the LLM Fallacy `GOALS.md` names as the enemy. The guard is that every event in P1 maps to an existing beat in `lesson-protocol.md`, and the frontend gets no beat the protocol does not have. If the UI ever wants a beat the protocol lacks, that is a pedagogy proposal, and it goes through the anti-drift checklist like any other.
