# Building a custom figure

Read this when none of the built-in kinds would teach the point well. Try them first, `boxes` included: they are instant, tested, and look like the rest of the page. Look in `P library` too, for one kept from an earlier lesson.

Build one when the idea is best learned by **trying something**: moving a part and watching what follows. A picture that only looks nicer isn't worth the wait.

## How it goes

1. Decide what the learner should notice, in one sentence. If you can't, don't build it.
2. **Keep teaching.** Start a background helper with the contract below, the lesson's folder, the sentence from step 1, the data, and an id. Tell the learner something is being drawn, and carry on to your next stop.
3. The helper writes `figures/<id>.js` in the lesson's folder and runs `P try <id> --data '<json>'` until it says `it draws`. The open page draws it out of sight, so nobody needs Node or a browser tool.
4. Your `wait` returns `FIGURE READY '<id>'`, even while the learner is still thinking. Check its facts yourself: read the code's arithmetic, not only the picture. Then send it, and run `wait` again:

```json
{"type":"figure","id":"gears","title":"A small gear turns faster than the one driving it",
 "draw":{"kind":"custom","says":"Two meshed gears, 24 and 12 teeth. The small one turns twice for each turn of the large one",
         "data":{"teeth":[24,12]},"table":[["Teeth","Turns"],[24,1],[12,2]]}}
```

`says` is what you, the log and a learner whose figure failed will see. `table` becomes the CSV. If it isn't ready by the time the lesson has moved past it, let it go.

## The contract

One plain JavaScript file. No imports, no JSX, no build step.

```js
const { html, useState, ink } = Primer

Primer.figure(function ({ data, still, open }) {
  const [turn, setTurn] = useState(0)
  return html`<svg viewBox="0 0 700 420" role="img" aria-label="Two gears">
    <circle cx="240" cy="200" r="120" fill=${ink.block} />
    ${!still && html`<g role="button" tabIndex="0" aria-label="Turn" onClick=${() => setTurn(turn + 1)}>
      <rect x="528" y="360" width="172" height="46" rx="16" fill=${ink.yours} />
      <text x="614" y="389" text-anchor="middle" font-size="18" fill=${ink.table}>Turn</text>
    </g>`}
  </svg>`
})
```

- **`Primer` holds** `html` (tagged templates, htm syntax), the React hooks `useState`, `useMemo`, `useEffect`, `useRef`, and the page's colors as `ink` (read them while drawing: they change when the learner switches between the dark and light looks): `table` (background), `room`, `raised`, `block`, `line`, `words`, `quiet`, `light` (what matters now), `yours`, `theirs`, `spent`.
- **One `<svg>` with a `viewBox` 700 wide,** and at most about 600 tall. Text at least 15 units.
- **Everything it says comes from `data`,** so the figure can be used again with other numbers.
- **`still` is true when it is being saved as a picture.** Draw the state worth keeping and leave out controls. A still can hold only `svg g rect circle ellipse line path polygon polyline text tspan title desc`, with every color and size written on the shape. No CSS classes, gradients, clip paths or images.
- **`open` is false while the answer is hidden.** Show "?" where the answer would be. Ignore it if nothing is hidden.
- **Anything that can be dragged or clicked works from the keyboard too:** `role="button"`, `tabIndex="0"`, an `aria-label`, and Enter or arrow keys.
- **No timers left running and no loops that might not end.** A figure that stops answering for ten seconds is closed.

It runs in a sealed frame at an address of its own. It can't reach the network, storage, the page or the lesson, so don't try to load anything.

## Keeping one

If the learner marked it helpful, or it clearly did its job, offer to keep it:

```bash
P keep gears --name gear-ratio --about "Two meshed gears and how fast each turns"
P use gear-ratio --as gears-2       # in a later lesson
```

It goes in the learner's private repository, under `figures/`. Drop the rest; they stay with their lesson.

## Giving one to everybody

At the end of a lesson, if a figure was kept, would help people learning other things, and holds nothing of the learner's, ask once: **"Do you want to contribute this back to the project?"** Never raise it mid-lesson, and take a no as final.

1. Run `P offer gear-ratio`. It prints every word that would be public and points out anything that looks personal. **Show the learner all of it, and the picture.** Names, workplaces, campaigns and anything from their profile come out first. Edit the copy in their `figures/` folder and run it again.
2. Ask for a yes to publishing exactly that, under their GitHub name.
3. In a temporary folder, not the installed skill:

```bash
gh repo clone voidnologo/primer . -- --depth 1       # or `gh repo fork voidnologo/primer --clone` without push access
git switch -c gallery/gear-ratio
mkdir -p gallery/gear-ratio && cp "$DATA_DIR"/figures/gear-ratio/{figure.js,about.json,example.svg} gallery/gear-ratio/
git add gallery/gear-ratio && git commit -m "Add gear-ratio to the figure gallery" && git push -u origin HEAD
gh pr create --title "Gallery: gear-ratio" --body "Two meshed gears and how fast each turns."
```

4. Give them the link. Once it is merged and released, `P library` offers it to everyone.
