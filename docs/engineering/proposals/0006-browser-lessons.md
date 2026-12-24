# Proposal 0006 — Lessons in the browser

> **Status:** accepted 2026-12-24. Replaces Proposal 0005. Requirements and architecture were agreed with the maintainer in conversation before any of this was built.

Lessons move from the terminal to a local browser page, with Claude Code still doing the teaching. A small local server sits between the two and saves every step before the page shows it.

## Requirements

**Lessons**

- **L1.** Full lessons happen only in the browser. The learner's own Claude Code session is the tutor.
- **L2.** The figure stays beside the conversation, and the whole conversation scrolls back.
- **L3.** Primer teaches in short stretches and stops often. At a stop the learner can answer, ask or change direction.
- **L4.** Quick questions return to the lesson. For anything bigger, Claude adds it to this lesson or saves it for another, and the learner can overrule that.
- **L5.** Fonts, weights, sizes and colors make ideas clearer, and each style always means the same thing.
- **L6.** Any subject works.
- **L7.** The learner can add photos, and Claude can mark them up.

**Quick lessons**

- **Q1.** A short, focused lesson (about 15 minutes, one idea) can still happen in the terminal.
- **Q2.** It is text only. Figures never need a text version.
- **Q3.** It leaves a one-page note, not an article, and still counts toward progress and review. If it grows too big, Claude offers the browser.

**Figures**

- **F1.** A library of ready-made figures and building blocks covers most needs and replaces the current graphics.
- **F2.** Most figures are still pictures. Interactive ones are for ideas best learned by trying.
- **F3.** Claude can build a custom figure when it would clearly teach better. Waiting for a good one is fine.
- **F4.** Claude plans figures ahead and builds in the background while the learner reads.
- **F5.** The learner can grade any figure but never has to.
- **F6.** Custom figures that help are kept in the learner's private library. The rest are dropped.
- **F7.** Every figure that carries teaching has a still version for the article.
- **F8.** When a lesson ends with a figure or tool that would help others, Claude asks whether to offer it to the project. On a yes it opens a pull request to the public engine. The learner first sees exactly what would be published, and nothing personal goes with it.

**The article and the log**

- **W1.** Every finished lesson leaves an article that reads like a magazine piece. A 45-minute lesson becomes a 10 to 15 minute read.
- **W2.** It is one clear path through what was learned, without wrong turns or back-and-forth.
- **W3.** It assumes the reader took the lesson.
- **W4.** It explains any term the learner had to ask about.
- **W5.** It includes a side path only if that was substantial.
- **W6.** Figures sit inline, including graphs and maps.
- **W7.** It reads in full on GitHub without primer, as plain Markdown and ordinary picture files.
- **W8.** A detailed log is kept separately and is never the main result.
- **W9.** Old lessons stay as they are, or can be taken again.
- **W10.** Open threads, review questions and progress go in their own files. Sources stay at the end.

**Saving and coming back**

- **S1.** Every lesson is saved as it happens.
- **S2.** From any new session, the learner picks an unfinished lesson from a list and carries on, after a short recap. This is the normal way back.
- **S3.** Reopening the original session stays possible and easy to find.
- **S4.** Several lessons can be unfinished at once.
- **S5.** A lesson started on one machine can be finished on another. Syncing within minutes is enough.
- **S6.** The learner's materials and Claude's own notes both live in the private repository.

**Starting and look**

- **P1.** `/primer` starts the server and gives a link to a landing page: unfinished lessons, past articles, reviews due, and a place to start something new.
- **P2.** Primer has its own identity and is consistent throughout.
- **P3.** Everything runs locally, in a Chromium browser first, on Linux and macOS. Windows is out of scope.
- **P4.** Each learner uses their own Claude sign-in through Claude Code.
- **Nice to have:** light and dark, and 3D models that can be turned.

## Architecture

```
Claude Code session  --steps-->  local server  --steps-->  browser page
   (the tutor)       <-replies-  (saves first) <-replies-   (React figures)
        |                             |                          |
 background helper            private repo --> GitHub       sealed frame
 (builds figures)                                        (custom figures)
```

**A lesson is a series of stops.** Claude sends a short stretch, then runs one waiting command. It returns when the learner replies, when a custom figure is ready, or after nine minutes.

**What is saved**

```
lessons/rpg/2027-01-05-coriolis-combat/
  README.md            the article
  figures/             a still SVG of each figure, and a CSV of any numbers
  notes/log.md         the detailed log
  notes/lesson.jsonl   the record
  notes/tutor.md       Claude's own notes
```

**Figures come by three routes,** and Claude uses the first that teaches well: the library, a drawing kit of shapes and labels for one-off stills, or a custom figure.

**Custom figures** are one plain JavaScript file using building blocks already in the page, so learners never install Node. A background helper writes them. They run in a sandboxed frame served from a second local address, with no access to the page, the network or storage. The page removes a frame that stops answering.

### What was tested first

| Question | Result |
|---|---|
| Can a session teach while a figure is built? | Yes. A helper built an interactive sight-line map in 80 seconds while the session sat blocked. Its result reached the session only when the wait ended, so the wait must also end when a figure is ready |
| Can custom figures be contained? | In Chromium, yes. Reading the page, the network and storage were all refused. An endless loop froze the page until the frame had its own address, and so its own process. Firefox and Safari are untested |
| Does a session survive an hour's wait? | Not tested yet. The design does not depend on it |

## Build order

1. **[built]** **Lesson record and server.** *Done when* a lesson killed mid-question comes back whole, on either machine.
2. **[built, not yet used for a real lesson]** **The page.** Landing page and lesson screen. *Done when* a lesson of text and stops can be taught start to finish.
3. **[built]** **Core figures.** Map with zones, cover and sight lines, turn order, odds, drawing kit. *Done when* all four read correctly on GitHub.
4. **[built, not yet used for a real lesson]** **The article** and its checks.
5. **[next]** **Coriolis, for real,** across two machines. *Done when* it holds up and what went wrong is fixed.
6. **[built, no helper has written one in a real lesson yet]** **Custom figures,** the private library, and offering good ones back (F8).
7. **[figures built; removal waits for step 5]** **Music and architecture figures.** Then the Python graphics and full terminal lessons are removed.
8. **[built]** **Nice to have.** Models that turn, and a light look.
