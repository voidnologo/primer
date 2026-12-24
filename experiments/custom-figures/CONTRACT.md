# Writing a custom Primer figure

One plain JavaScript file. No imports, no JSX, no build step, no network, no timers left running.
Call `Primer.figure({ view })` once. `view(props)` is a React function component; write markup with
`Primer.html` tagged templates (htm syntax): html`<svg viewBox="0 0 800 500">...</svg>`, components as html`<${Name} x=${1} />`.
Hooks: Primer.useState, useMemo, useEffect, useRef. Props: spec (plain data), blank, guess, locked, setGuess(value).

- Draw in one SVG with a viewBox 800 wide. The frame sizes itself to your content.
- Colors only from CSS variables: --bg --ink --mut --line --act --act-ink --root --other --mine.
- Everything draggable must also work with the arrow keys, and have an aria-label and visible focus.
- All content comes from spec. Nothing hard-coded that spec could carry.
- Text at least 15 units.
