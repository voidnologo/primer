# frontend

The browser lesson page. `tools/primer_present.py` serves it and owns the event format.

**Learners never need this folder's tools.** `dist/` is committed and is what runs. Node is only for changing the page:

```bash
npm ci
npm run typecheck && npm run build     # writes dist/live.html and dist/review.html
```

CI rebuilds `dist/` and fails if it differs from what is committed.

| File | What it holds |
|---|---|
| `src/figures.tsx` | The figure library. One component per figure type, listed in `registry` |
| `src/lesson.ts` | Turns the event list into what is on screen. Live, resumed and saved lessons all use it |
| `src/main.tsx` | The two pages: `Live` (attached to a session) and `Review` (the saved lesson) |
| `src/style.css` | Colors, type and text roles |
| `fixtures/` | Lessons written by earlier versions. They must keep opening |

## Adding a figure

1. Add its fields to `FIGURES` in `tools/primer_present.py`, putting what gives the answer away in `held`. Describe it in `SCHEMA` there.
2. Add the component to `src/figures.tsx` and to `registry`. It must draw blank, take a prediction, show the prediction beside the answer, work from the keyboard, carry a text description, and not rely on color or motion alone.
3. Changing an existing figure's fields breaks saved lessons. Add an optional field instead.

Literata and Instrument Sans are bundled under the SIL Open Font License 1.1.
