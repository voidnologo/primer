// Field of view on a tile map. spec: { title, map: ["#.#", ...], start: [x, y], radius }
const { html, useState, useMemo, useRef } = Primer;
const mix = (name, pct) => `color-mix(in srgb, var(--${name}) ${pct}%, var(--bg))`;
const PAINT = { litFloor: 'var(--bg)', darkFloor: mix('ink', 34), litWall: 'var(--act)', darkWall: mix('ink', 78) };
const KEYS = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] };

function parse(spec) {
  const rows = spec.map, w = Math.max(...rows.map(r => r.length)), h = rows.length;
  const wall = (x, y) => (rows[y]?.[x] ?? '#') === '#';
  let floors = 0, first = null;
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) if (!wall(x, y)) { floors++; first ??= [x, y]; }
  const s = spec.start;
  return { w, h, wall, floors, start: s && !wall(s[0], s[1]) ? s : first ?? [0, 0] };
}

// Walk the Bresenham line; false as soon as a wall stands before the target.
function clear(wall, x, y, tx, ty) {
  const dx = Math.abs(tx - x), dy = -Math.abs(ty - y), sx = x < tx ? 1 : -1, sy = y < ty ? 1 : -1;
  const ox = x, oy = y;
  let err = dx + dy;
  while (x !== tx || y !== ty) {
    if ((x !== ox || y !== oy) && wall(x, y)) return false;
    const e = 2 * err;
    if (e >= dy) { err += dy; x += sx; }
    if (e <= dx) { err += dx; y += sy; }
  }
  return true;
}

function look({ w, h, wall }, [px, py], radius) {
  const seen = new Set(), rays = [];
  let floor = 0, walls = 0;
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    if (Math.hypot(x - px, y - py) > radius || !clear(wall, px, py, x, y)) continue;
    seen.add(y * w + x);
    wall(x, y) ? walls++ : floor++;
  }
  // A ray ends where sight ends: on a wall, or on a floor tile whose next tile outward is unseen.
  for (const k of seen) {
    const x = k % w, y = (k - x) / w, d = Math.hypot(x - px, y - py);
    if (!d) continue;
    const nx = Math.round(x + (x - px) / d), ny = Math.round(y + (y - py) / d);
    if (wall(x, y) || !seen.has(ny * w + nx)) rays.push([x, y]);
  }
  return { seen, rays, floor, walls };
}

function view({ spec }) {
  const world = useMemo(() => parse(spec), [spec]);
  const { w, h, wall } = world, radius = spec.radius ?? 8;
  const [pos, setPos] = useState(world.start);
  const [showRays, setShowRays] = useState(true);
  const [focus, setFocus] = useState('');
  const here = useRef(pos), dragging = useRef(false), svg = useRef(null), hero = useRef(null);
  const sight = useMemo(() => look(world, pos, radius), [world, pos, radius]);

  const s = Math.min(800 / w, 48), left = (800 - w * s) / 2, mapH = h * s;
  const cx = x => left + (x + .5) * s, cy = y => (y + .5) * s;

  const go = (x, y) => {
    if (wall(x, y)) return false;
    here.current = [x, y]; setPos([x, y]); return true;
  };
  const tileAt = e => {
    const p = new DOMPoint(e.clientX, e.clientY).matrixTransform(svg.current.getScreenCTM().inverse());
    return [Math.floor((p.x - left) / s), Math.floor(p.y / s)];
  };
  const down = e => {
    const [x, y] = tileAt(e);
    if (wall(x, y)) return;
    e.preventDefault();
    go(x, y);
    dragging.current = true;
    e.currentTarget.setPointerCapture(e.pointerId);
    hero.current.focus({ preventScroll: true });
  };
  // Dragging walks one tile at a time toward the pointer, so walls stop it and it slides along them.
  const move = e => {
    if (!dragging.current) return;
    const [tx, ty] = tileAt(e);
    for (let i = 0; i < w + h; i++) {
      const [x, y] = here.current, dx = tx - x, dy = ty - y;
      const stepX = () => dx !== 0 && go(x + Math.sign(dx), y), stepY = () => dy !== 0 && go(x, y + Math.sign(dy));
      if (!(Math.abs(dx) >= Math.abs(dy) ? stepX() || stepY() : stepY() || stepX())) break;
    }
  };
  const up = () => { dragging.current = false; };
  const key = e => {
    const d = KEYS[e.key];
    if (!d) return;
    e.preventDefault();
    go(here.current[0] + d[0], here.current[1] + d[1]);
  };
  const toggle = () => setShowRays(v => !v);

  const tiles = [];
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const lit = sight.seen.has(y * w + x);
    tiles.push(html`<rect key=${y * w + x} x=${left + x * s} y=${y * s} width=${s} height=${s}
      fill=${PAINT[(lit ? 'lit' : 'dark') + (wall(x, y) ? 'Wall' : 'Floor')]}
      stroke=${lit ? 'var(--line)' : mix('ink', 45)} stroke-width="1" style=${{ cursor: wall(x, y) ? 'default' : 'pointer' }} />`);
  }
  const legend = [['litFloor', 'floor in sight'], ['darkFloor', 'floor out of sight'], ['litWall', 'wall in sight'], ['darkWall', 'wall out of sight']];
  const [px, py] = pos, total = sight.floor + sight.walls;

  return html`<svg ref=${svg} viewBox=${`0 0 800 ${mapH + 92}`} width="100%" style=${{ display: 'block', userSelect: 'none' }}
      role="group" aria-label=${spec.title || 'Field of view map'}>
    <g onPointerDown=${down} onPointerMove=${move} onPointerUp=${up} onPointerCancel=${up} style=${{ touchAction: 'none' }}>
      ${tiles}
      ${showRays && html`<g data-rays stroke="var(--act)" stroke-width="1" opacity=".38" pointer-events="none">
        ${sight.rays.map(([x, y]) => html`<line key=${y * w + x} x1=${cx(px)} y1=${cy(py)} x2=${cx(x)} y2=${cy(y)} />`)}
      </g>`}
      <g ref=${hero} data-hero tabindex="0" role="application" style=${{ outline: 'none', cursor: 'grab' }}
        aria-label=${`Character at column ${px}, row ${py}. Arrow keys move it.`}
        onKeyDown=${key} onFocus=${() => setFocus('hero')} onBlur=${() => setFocus('')}>
        ${focus === 'hero' && html`<circle cx=${cx(px)} cy=${cy(py)} r=${s * .56} fill="none" stroke="var(--ink)" stroke-width="3" />`}
        <circle cx=${cx(px)} cy=${cy(py)} r=${s * .44} fill="var(--root)" stroke="var(--bg)" stroke-width="2" />
        <text x=${cx(px)} y=${cy(py)} dy=".32em" text-anchor="middle" font-size=${Math.max(15, s * .58)} font-weight="700" fill="var(--ink)">@</text>
      </g>
    </g>
    <text data-caption x="2" y=${mapH + 34} font-size="20" font-weight="600" fill="var(--ink)" aria-live="polite">
      ${`${total} tiles visible`}<tspan font-weight="400" fill="var(--mut)">${`: ${sight.floor} of ${world.floors} floor, ${sight.walls} wall (radius ${radius})`}</tspan>
    </text>
    <g data-toggle tabindex="0" role="switch" aria-checked=${showRays} aria-label="Show rays" style=${{ outline: 'none', cursor: 'pointer' }}
      onClick=${toggle} onKeyDown=${e => { if (e.key === ' ' || e.key === 'Enter') { e.preventDefault(); toggle(); } }}
      onFocus=${() => setFocus('toggle')} onBlur=${() => setFocus('')}>
      <rect x="682" y=${mapH + 10} width="116" height="36" rx="8" fill="var(--bg)"
        stroke=${focus === 'toggle' ? 'var(--ink)' : 'var(--line)'} stroke-width=${focus === 'toggle' ? 3 : 1.5} />
      <rect x="694" y=${mapH + 19} width="34" height="18" rx="9" fill=${showRays ? 'var(--act)' : 'var(--mut)'} />
      <circle cx=${showRays ? 719 : 703} cy=${mapH + 28} r="6" fill="var(--bg)" />
      <text x="738" y=${mapH + 34} font-size="17" fill="var(--ink)">Rays</text>
    </g>
    ${legend.map(([k, label], i) => html`<g key=${k}>
      <rect x=${2 + i * 200} y=${mapH + 62} width="18" height="18" fill=${PAINT[k]} stroke="var(--mut)" />
      <text x=${28 + i * 200} y=${mapH + 77} font-size="16" fill="var(--mut)">${label}</text>
    </g>`)}
  </svg>`;
}

Primer.figure({ view });
