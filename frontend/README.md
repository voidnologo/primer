# The lesson page

React and TypeScript, built into one file that `tools/primer_lesson.py` serves. The built file is committed, so nobody needs Node to take a lesson.

```bash
npm ci
npm run check      # types
npm run build      # writes ../tools/lesson_page.html and its license notices
```

Commit the built files with the source. CI rebuilds them and fails if they differ. A running lesson picks up a new build when the page is reloaded.

| File | What it holds |
|---|---|
| `src/link.ts` | The connection to the server and the shapes it sends |
| `src/Front.tsx` | The front page and the article reader |
| `src/Lesson.tsx` | The lesson: figure panel, conversation, reply box |
| `src/Words.tsx` | Markdown from Claude. Raw HTML never runs |
| `src/style.css` | The look, "Night table". Yellow marks what matters now, green is the learner's |

The page holds no state worth losing. It draws the lesson from the record, and every reply is on disk before it shows as sent.
