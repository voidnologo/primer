# The lesson page

React and TypeScript, built into one file that `tools/primer_lesson.py` serves. The built file is committed, so nobody needs Node to take a lesson.

```bash
npm ci
npm run check      # types
npm run build      # writes ../tools/lesson_page.html, figure_runtime.js and the license notices
```

Commit the built files with the source. CI rebuilds them and fails if they differ. A running lesson picks up a new build when the page is reloaded.

| File | What it holds |
|---|---|
| `src/link.ts` | The connection to the server and the shapes it sends |
| `src/Front.tsx` | The front page and the article reader |
| `src/Lesson.tsx` | The lesson: figure panel, conversation, reply box |
| `src/figures/` | The figure library: one file per kind, drawn as plain SVG |
| `src/figures/Sealed.tsx` | The page's side of custom figures: the sealed frame, its messages, closing one that hangs |
| `src/frame/` | The other side: what runs inside the frame. Built as a second file |
| `src/Words.tsx` | Markdown from Claude. Raw HTML never runs |
| `src/style.css` | The look, "Night table", and its light version. Yellow marks what matters now, green is the learner's. Figure colors are in `src/figures/ink.tsx`; keep the two in step |

## Checking it

`python3 frontend/checks/run.py` drives the real server and page in a browser, with a script as the tutor. It needs `pip install playwright && playwright install chromium`, or `PRIMER_BROWSER=/path/to/a/browser`. Name checks to run only those, such as `run.py helps connection`. `PRIMER_SHOTS` chooses where the pictures go.

## Adding a figure

1. In `tools/primer_figures.py`, add its fields to `KINDS`, its checks to `problems`, its numbers to `table` and its one-line description to `said`.
2. Draw it in `src/figures/`, taking numbers from `fig.table`. Use the colors in `ink.tsx`, reading them while drawing and never when the file loads, and write every size and color on the shape, because the same drawing is saved as a file with no stylesheet.
3. Leave out controls when `still` is true, and show "?" for hidden parts until `open`.
4. Add it to `library` in `src/figures/index.tsx`, and to the table in `primer/browser.md`.

The page holds no state worth losing. It draws the lesson from the record, and every reply is on disk before it shows as sent.
