# Proposal 0005 — A learner frontend, a presentation protocol, and animated figures

> **Status:** proposed, awaiting scope decision. Written 2026-12-18.
>
> **Evidence base:** a review of fourteen animation and agent-UI libraries against this repo's constraints (license, maintenance activity, coupling, install weight), checked against GitHub metadata on 2026-12-18; the MCP Apps client matrix on modelcontextprotocol.io and Anthropic's MCP Apps docs; and Proposal 0004's portability audit, which this proposal builds on rather than repeats.
>
> **Motivation (maintainer).** Working purely in the CLI limits how information can be presented. It is too low-level for most users and is hurting adoption. A dedicated UI with animation and display capabilities would make the project far more approachable. The README already concedes the problem in one sentence: "Running it takes Claude Code, so that part is technical. What you point it at is not." This proposal is about removing that sentence.
>
> **Item IDs.** `P` = presentation protocol, `F` = figure animation, `U` = the frontend itself, `H` = hosts (how the frontend reaches the agent), `L` = library choices. Each item names the goal it serves and the non-negotiable it could threaten, per the `GOALS.md` anti-drift checklist.
>
> **Dependency.** Proposal 0004 Wave V (figure geometry repair, and V3 channel parity in particular) lands first. Animating a figure whose labels sit inside its boxes makes the defect move; it does not fix it.

---

## The shape of the answer

Primer already separates *what a figure claims* (the spec, authored by the model) from *how it is drawn* (templates in `primer_view.py`). D-0023 made that choice for correctness: model-authored geometry and model-authored JavaScript fail in measurable ways. This proposal extends the same separation one level up, to the whole lesson:

- **The model decides what happens next in the lesson.** Say this, show that figure, ask for a prediction, reveal the step, record the recap.
- **The frontend decides what that looks like.** Layout, motion, typography, the reveal animation.
- **A small, documented protocol sits between them.** It is the seam that keeps the frontend vendor-agnostic and keeps the model out of UI code.

Nothing in this proposal lets the model write a component, an animation or a line of JavaScript. If an item appears to, it is wrong.

---

## Wave P — The presentation protocol

### P1 — Lesson beats become typed events, not prose

Today a lesson is a stream of markdown in a terminal, with figures as ASCII and a `file://` link for the rich page. A frontend that only receives prose can do little better than a chat window with nicer fonts.

**Change:** define a small set of presentation events, emitted by the agent as tool calls:

| Event | Carries | Rendered as |
|---|---|---|
| `say` | markdown | narrative panel |
| `show_figure` | a figure spec (the existing six forms, same schema `primer_view.py templates` prints) | figure stage |
| `ask` | prompt, kind (`predict`, `explain`, `recall`, `choose`), optional figure + blanked step | question card; the learner's answer returns as the next user turn |
| `reveal` | figure id, step | animates the blanked step in (F2) |
| `recap` | takeaways the learner stated, corrections | recap card, then the artifact link |
| `progress` | topic, marker change with confidence, review items added | topic map / progress strip |

The schema lives in the public core as a JSON Schema file next to `primer_view.py`, and is validated with the same gates (hostile-input tests in the first commit, per the review-loop lesson in `pending-tasks.md`).

**Why tool calls rather than parsing markdown:** a tool call has a schema the host validates before the frontend ever sees it. Parsing prose for figures is how the terminal and page channels drifted apart in V3.

*Serves:* Goal 3 (low-friction onboarding) and honesty about what the system shows, since every event is validated. *Threatens:* Self-contained, if the CLI path stops working. See P2.

### P2 — The CLI is one renderer of the protocol, not a separate code path

**Change:** the terminal renders the same events: `say` as text, `show_figure` through the existing ASCII channel, `ask` as a prompt, `reveal` as the unblanked ASCII figure. The skill emits events whether or not a frontend is attached.

This keeps `GOALS.md`'s Self-contained non-negotiable structural rather than promised. A frontend that disappears costs a renderer. The lessons, the learner model and the data repo are untouched.

**Test obligation:** every event type has a terminal rendering with a test, and a lesson transcript run through both renderers states the same claims (the channel-agreement test from 0004 V3, generalized to the whole lesson).

*Serves:* Self-contained, and the portability directive from 0004. *Threatens:* nothing.

---

## Wave F — Figures that build, not figures that appear

### F1 — Each figure template gains an ordered build sequence

The six forms already have a natural reading order: a `sequence` figure is a series of messages; a `state` figure is states then transitions; a `curve` is axes, then the series, then the annotation. Today all of it lands at once.

**Change:** each template declares its build steps from the spec it already receives. The model does not author steps. A `sequence` spec with five messages has five steps because it has five messages. The frontend plays them in order, with forward/back controls, and the learner can scrub.

This is the one idea worth taking from motion-canvas (see L3): an explanation as a series of steps, each timed to the narration. Primer gets it without the dependency because the templates already know the structure.

*Serves:* the maintainer's presentation request, and the multimedia evidence in 0003 (text plus diagram, shown in step with the explanation). *Threatens:* nothing, provided F3 holds.

### F2 — The prediction beat gets its own animation

The faded-diagram pattern (0003 V1, `diagramming.md`) is the highest-value visual in primer: blank the causal step, ask for a prediction, reveal. In the terminal the reveal is a second ASCII block. On the page it is a fade.

**Change:** the blanked step renders as a visibly empty slot that holds the learner's eye while they answer, and `reveal` animates the real step into it, with the learner's prediction shown beside it for comparison. Right or wrong, the learner sees their answer next to the true one, which is the immediate corrective feedback 0004 E4 says a retrieval beat must have.

*Serves:* productive struggle and E4. *Threatens:* nothing.

### F3 — Motion carries meaning or it does not ship

The seductive-detail finding (0003) applies to motion as much as to images: animation that carries no invariant costs attention. Rules, stated in `visuals.md` once this lands:

- Motion shows order, causation or change. It never decorates.
- UI transitions stay short (150–300 ms); figure steps are learner-paced, never on a timer.
- `prefers-reduced-motion` replaces every animation with an instant state change. The figure must read identically without motion.
- Never color-only, already a rule, extends to never motion-only.

*Serves:* the seductive-detail evidence. *Threatens:* nothing.

### F4 — The explorable plot (0004 V4) moves here

0004 V4 proposed a declared plot for explorables so a slider moves a marker along a curve instead of changing two numerals. In a frontend this is a natural component: a `curve` figure with a draggable point bound to the explorable's declared input. Fold V4 into this wave rather than building it twice.

---

## Wave U — The frontend

### U1 — One web bundle, two hosts

**Change:** build the frontend as a single static web bundle (React, built ahead of time, shipped in the core under `frontend/dist/`) that renders the P1 events. It makes no external requests, in keeping with the view page's rule in `visuals.md`. Fonts, icons and code are all bundled.

The bundle does not know which host it runs in. H1 and H2 are adapters, in the same spirit as 0004 D2's `--deliver local|artifact|serve`.

*Serves:* Goal 3. *Threatens:* Self-contained, only if the bundle becomes required. It is an optional install, and the CLI path stays complete (P2).

### U2 — First slice

Build the smallest version that changes how primer feels, then grow it with real use:

1. **Lesson screen.** Narrative panel, figure stage with step controls (F1), question card for `ask`, the reveal (F2). This is where the adoption problem is.
2. **Topic map.** Read-only, from `topic-index.md` via `primer_state.py`. Depth markers with confidence, drawn so low confidence looks visibly uncertain (`GOALS.md`: no certain-looking guesses). Clicking a topic starts a lesson.
3. **Review panel.** Items due from `review-queue.md`, graded in the UI with immediate corrective feedback (E4).

Out of the first slice: profile editing, intake in the UI, settings, account features. Intake stays in the CLI until the lesson screen has been used for real.

### U3 — State reads go through the existing scripts

The frontend never parses `learner/*.md` itself. It calls `primer_state.py` (adding `--json` output where a command lacks it) so markdown stays the source of truth (D-0020) and there is one parser, not two.

*Serves:* D-0020 and D-0018. *Threatens:* Privacy, only if the frontend sends state anywhere. It runs locally and the data never leaves the machine except through the model session the learner already uses.

---

## Wave H — How the frontend reaches the agent

### H1 — Local app first: a small server running the agent loop

**Change:** an optional local server (`tools/primer_serve.py`) that serves the bundle on localhost, runs the primer skill through the Claude Agent SDK with the P1 tools registered, and streams events to the page over a WebSocket or server-sent events. The learner runs one command, or the desktop app launches it, and a browser tab opens.

This is 0004 D3's recommended return channel (a localhost server, pure web standards) with the agent loop moved inside it. It is the host primer fully controls, so it is the one to build against first.

**Coupling, stated plainly:** the Agent SDK is a vendor SDK and needs an install, which breaks the stdlib-only rule. That is acceptable for an optional component and not acceptable for the core. The SDK sits behind one module. Swapping the model means replacing that module, because the protocol, the bundle and the data repo know nothing about it.

**Open question for the maintainer:** the SDK authenticates with an API key or a Claude subscription login depending on version and terms. Which one a non-technical user can realistically set up decides whether H1 actually removes the friction it is meant to remove. Check this before building, not after.

*Serves:* Goal 3. *Threatens:* Self-contained if it becomes required (it does not; P2), and the portability directive if the SDK leaks past its module.

### H2 — MCP App inside Claude Desktop: the larger adoption win

The users primer is losing are the ones who will never open a terminal. They already have Claude Desktop or claude.ai open. MCP Apps let an MCP server ship a UI that renders inside the chat.

**Change:** expose the P1 tools from a local MCP server, and serve the same bundle as its UI resource. The learner adds one connector and gets the lesson screen inline in a normal Claude chat.

**Status as of 2026-12-18:** the MCP Apps client list on modelcontextprotocol.io includes Claude and Claude Desktop, and Anthropic's MCP Apps guide uses Claude Desktop as the test target. 0004 recorded `ext-apps` #671 (UI resource fetched, no iframe) as open on 2026-10-14; a Windows report in that issue dated 2026-05-27 had no resolution in what was found. **Verify on all three desktop platforms before committing to H2.** Note also that hosts may tear down the connection if the app does not declare its CSP, so the bundle's no-external-requests rule helps here.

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
- **Making the frontend required.** The CLI stays a complete, tested renderer of the same lessons.
- **Showing the agent's internals to the learner.** No tool-call cards, traces or token counts in the learner UI. A debug view for the maintainer is fine, behind a flag.
- **Publishing lessons through the frontend.** The view stays local and private (`visuals.md`). Publishing remains the deliberate derivation step it already is.
- **A hosted primer service.** That is a different project with different privacy obligations.

---

## Suggested order

1. **0004 Wave V** (geometry repair, V3 parity first). Prerequisite.
2. **P1 + P2.** The protocol, its schema, and the terminal renderer. This is valuable on its own, since it makes the CLI and page channels agree by construction.
3. **F1 + F3** in `primer_view.py`'s templates. Steps are declared by the templates and work on the existing view page before any frontend exists.
4. **H1 + U1 + U2.1.** Local server and the lesson screen. First real use.
5. **F2, U2.2, U2.3.** Reveal animation, topic map, review panel.
6. **H2**, after verifying MCP Apps rendering on all three platforms and passing the Chat-tab lesson against the existing evals.
7. **L5** only if a real lesson needs it.

## A note on what this proposal is betting

The bet is that primer's adoption problem is presentation, not pedagogy. The tutoring works for people willing to sit in a terminal, and the frontend lets the same tutor reach people who are not. The risk is the obvious one: a polished UI makes it easy to drift toward delivering content smoothly, which is the LLM Fallacy `GOALS.md` names as the enemy. The guard is that every event in P1 maps to an existing beat in `lesson-protocol.md`, and the frontend gets no beat the protocol does not have. If the UI ever wants a beat the protocol lacks, that is a pedagogy proposal, and it goes through the anti-drift checklist like any other.
