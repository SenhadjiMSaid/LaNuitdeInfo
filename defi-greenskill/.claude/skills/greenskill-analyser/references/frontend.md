# Frontend & web

Load for browser code (React/Vue/Angular/Svelte/vanilla DOM) or when the user mentions page weight, rendering, bundle size.

## DOM updates in loops
**Problem.** `el.innerHTML += …` inside a loop re-serialises and re-parses the element's whole content each iteration (quadratic) and can trigger layout repeatedly; reading layout (`offsetHeight`, `getBoundingClientRect`) between writes causes layout thrashing.
**Recognise.** `gs-js-innerhtml-in-loop`, `gs-js-dom-query-in-loop` (and `gs-ts-*`).
**Fix.** Build the markup once (`items.map(...).join("")`) or a `DocumentFragment`, then insert once; batch reads before writes; use event delegation instead of one listener per element.
**Risk.** Keep escaping/sanitisation identical (XSS). Existing element references inside replaced HTML are lost.

## Re-rendering (React/Vue)
Unstable props (inline objects/functions) and state stored too high cause whole sub-trees to re-render. Fix with `React.memo`/`useMemo`/`useCallback` *where profiling shows* wasted renders (React DevTools Profiler), derived state instead of duplicated state, list virtualisation for long lists. `useEffect` that fetches on every render (missing/unstable dependencies) is a network bug: check dependency arrays.
- **Effect without dependency array** (`gs-js-/gs-ts-effect-without-deps`): `useEffect(() => { fetch(...).then(setX) })` runs after *every* render, and `setX` causes another render → repeated requests or an infinite loop. Fix: `[]` (mount only) or the real inputs (`[id]`), plus an abort/ignore flag in the cleanup. Objects/functions created during render as dependencies have the same effect (new identity each render): memoise them or depend on primitives.
- **Measure:** count requests at a mock (`http_requests`) for a fixed scripted interaction, and render counts with the React Profiler.

## Redundant API calls
Same request fired by several components, on every keystroke (debounce), or re-fetched on every navigation: dedupe with a query cache (TanStack Query, SWR, Apollo), debounce input, cache with revalidation.

## Asset and bundle weight
Unsized/unoptimised images (serve AVIF/WebP at display size, `loading="lazy"` below the fold), unused JS (code-split routes, tree-shake, drop heavy dependencies for native APIs), web fonts (subset, `font-display: swap`, limit families), autoplaying video. Measure transferred bytes per page type (DevTools/Lighthouse), and say whether figures are transferred (compressed) or decoded bytes.

## Polling and timers
`setInterval` polling keeps the CPU and radio awake; pause when `document.hidden`, prefer push (SSE/WebSocket), clear timers on unmount (see network.md#polling).

## Measure
Lighthouse / Chrome DevTools Performance & Network panels, web-vitals (LCP, INP, CLS) for lab vs field; count requests and bytes. GreenSkill's `measure.py` can drive a headless browser script (e.g. Playwright) as the workload and record CPU/memory of the browser process tree.
