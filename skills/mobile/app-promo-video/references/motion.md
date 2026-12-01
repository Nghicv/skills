# Motion, rhythm and sound — rules and recipes

Condensed and adapted for 9:16 phone videos from
[video-shotcraft](https://github.com/Vincentwei1021/video-shotcraft) (© 2026 Wei Yihao, Apache-2.0):
its review-tested aesthetic rules and shot cards. Numbers are frames at 30 fps. The original cards
target 16:9 web promos; when a recipe needs more detail, read the card
(`references/shots/<group>/<name>.md`) and its demo TSX in that repo.

## Rules (check every render against them)

Rhythm
- **Hold what matters.** After a key element lands (headline, score, the answer, logo), hold it
  still ≥1 s before cutting. A batch animation ends with ≥0.5 s of stillness. First drafts are
  almost always too fast: slow them one notch by default. Opening hero move ≥3 s on promos; app
  interactions play at real human speed so the viewer could follow along.
- **Speed comes from acceleration, not uniform speed.** No linear motion; eases and uneven
  stagger. Batch entrances get faster as they go (dealing cards), then rest.
- **Camera-level hits ≤3 per video.** Whole-frame punch/shake/flash counts as one; everything
  else moves only the element. Never pulse the whole frame on every beat.
- **One technique stars once.** A fly-in, flip or stack used as the hero move appears once per
  video. Every shot must add new information; cut repeats.

Look
- **One hero in the opening.** A single subject with a full arc (appear → push in → hover →
  settle) beats several things moving at once.
- **Steady camera.** No handheld shake on product footage.
- **Glints/sheens: at most one, on the hero, clipped to its rounded corners.** Never on every card.
- **Fly-ins land in a real slot** of the layout, never float above it.
- **Readable text has a minimum pixel height** measured on the rendered frame (font size × every
  parent scale), not in code: captions ≥56 px, secondary ≥36 px at 1080 wide. Text is either
  meant to be read (big, contrasted, scrim if needed) or texture (blurred/dimmed). Delete
  anything in between. The CTA line is the last thing that should be small.
- Upscaled UI text blurs because it was rasterised small: render overlays at their final size
  (CSS `zoom` or real font size), don't `transform: scale` small text up.

Sound
- **Foley over decoration.** What moves on screen gets its own real-world sound (tap → soft
  click, card → paper slide, typing → keys), trimmed to the action's length. No game-pack
  bloops/pluck "UI" tones unless the scene shows a system notification.
- **SFX as a frame table.** One declarative list `{at, file, volume, // action}`. Repeated hits:
  alternate two samples, step volume down (e.g. 0.40 → 0.25), tighten the interval with the
  animation. Re-pin the whole table whenever shot timing changes.
- **Sound goes in after picture lock.**
- **Rendered audio lags ~1.3 frames** (AAC encoder priming, 2048 samples at 48 kHz) plus each
  file's own attack delay. For frame-exact hits use `from = peakFrame − fileAttack − outputOffset`.
  Measure once per render pipeline (`freesound.py analyze` gives a file's peak time).

Copy
- Rewrite captions against the final cut; no silent stretch longer than ~3 s except the end card.
- Lines name the feature and the concrete benefit, no abstract metaphors.

## Recipes for phone videos

Text
- **blur-slide** — default title reveal. Per word one progress `p` (quint-out, 22 f, 4 f
  stagger) drives `opacity = p`, `translateY = (1−p)·0.38em`, `blur = (1−p)·18px`. Subtitle starts
  before the title finishes (overlap ≈ 25 f) so it reads as one sentence. Split words, not letters.
- **marker-underline** — after the title settles +4–8 f, an SVG marker stroke draws left→right in
  8–12 f (ease-out), widest mid-stroke, slight upward tilt, rough edge (`feTurbulence` ≈1.8 px).
- **pill-slot-cycle** — "Practise ⟨speaking / listening / IPA⟩": fixed sentence anchored left
  (never flex-centred, it reflows), pill swaps every 21 f: 8 f move + 13 f read. In: y 120→0 +
  blur 14→0 ease-out; out: y 0→−130 ease-in. Only the final word gets an overshoot.
- **karaoke-fill** (shadowing, word-timed captions) — per word two stacked copies; the top one
  revealed by a mask gradient with progress `p` from the TTS timestamps, active word in accent,
  fades to ink 10 f after. 8 px rounded underline under the active word (4 px vanishes on phones).
- **error-retype** (common mistakes) — type wrong word at 2 f/char → cursor blinks twice (4 f
  half-period) = hesitation → delete 1.5 f/char → retype the right one at 1.5 f/char, no pause.
  Speeds must differ visibly. Frame-stepped `substring`, no easing; monospaced slots; hold ≥50 f.

Camera / rhythm
- **crash-zoom-punch** — on a phone feature: 6–8 f pull-back 3%, then 6 f ease-in zoom (1 → 2.4)
  converging on the target; land either with a 3–6% overshoot settle (light) or a 14 px
  exponential shake, τ≈1.8 f (heavy). Motion blur only during the push.
- **jump-cut punch-in** — same framing, hard cuts 1.0 → 1.6 → 2.6, each held ≥35 f, 2 f
  brightness 0.92 tick on each cut (without it, it reads as dropped frames). Steps <1.5× read as a glitch.
- **freeze-annotate** — playing footage freezes instantly (no ease): 3 f white shutter flash,
  marker circle around the target in 10 f, arrow 6+3 f, one bold note ≥56 px. Unfreeze with
  smootherstep over ~22 f; ink fades in 8 f.
- **trailer bumper hook** — three 9 f shots with clearly different framings, each with a linear
  1 → 1.04 push (static stills read as slides), then 6 f pure black, then the title.

App interactions
- **chip select** (quiz answers, settings) — options rise with 3 f stagger; cursor/tap arrives
  first; 1 frame grey press flash; 5 f invert to dark with ✓ growing; press bounce
  `1 + sin(π·t)·0.04` over 9 f; other options fade to 18% but never move.
- **segmented toggle** (UK ⇄ US) — big control springs in (damping 14, stiffness 120); thumb
  slides in exactly 8 f ease-out-cubic; same frame new icon pops (damping 10, stiffness 220),
  old icon collapses 6 f.
- **voice waveform** (recording) — 64 bars, seeded value noise (mulberry32 + smoothstep, never
  `Math.random`), bar i samples time `f − (N−1−i)·1.6` so history scrolls left; silence clamps
  to a 6 px dotted line; submit = button 1 → 0.82 → 1 in 3 f, waveform collapses 12 f ease-in.
- **draw-trace circle** — highlight a UI element: SVG with `pathLength={1}`, dashoffset 1 → 0 over
  40 f in-out-cubic, plus a small pen tip riding the front. Without the tip it's just a growing border.
- **card flip** (flashcards, word → IPA) — perspective 1600, 4 f lean back −10°, 16 f flip to 194°,
  spring back to 180° (damping 15); lift 60 px on a sine envelope; one light band crosses the edge,
  peaking at 90°.
- **before / after slider** (score before vs after practice) — handle flicks fast (12 f) then
  scans slowly (48 f), ≥3:1 ratio; after-layer `clip-path` follows the handle exactly. "Before"
  must be real, not made ugly.
- **list stack press** — counter lights up 4–6 f before the first card; cards rise from the bottom,
  each landing presses the stack 6 px and springs back in 8 f; counter rolls one step per card.
- **phone on ripple background** — 4 concentric circles breathing `scale 1 ± 0.06`, adjacent
  layers 1.7 rad out of phase (water, not a zoom); phone rises 90 px in 26 f; two feature chips
  spring-pop beside it and float.

Emphasis / CTA
- **combo counter** (quiz streaks) — each hit freezes 2 f; counter pulses bigger each time
  (1.3 / 1.45 / 1.6, font 140 / 166 / 196) and decays `exp(−t/2.4)`. Equal pulses don't read as escalating.
- **app icon attention bounce** (end card) — icon ≥360 px tall; 4 rising jumps (0.35 → 1.2 × icon
  height), airtime 14 / 18 / 22 / 26 f, 2 f squash on landing growing to 1.2 × 0.8; camera pushes
  8% on the last jump while the background blurs. No animated store badges (guidelines).
- **contact-shadow lift** — a lifted card leaves its shadow on the table: separate shadow element
  (contact α 0.32 → 0.14, blur 3 → 25 px; ambient α 0.09 → 0.22, blur 14 → 54 px). Visible lift
  ≥12 px or skip it. Landing: 2 f squash to 0.99, 5 f spring back.

Transitions
- **flash cut** — white flash 5 f either side of a hard cut; only to hide a cut, never as decoration.
- **whip pan** — hold ≥20 f; 70% of the distance in 30% of the time, then a ~48 f ease-out tail;
  one continuous velocity curve (no re-acceleration), directional blur only while fast.
- **hidden cut** — a soft out-of-focus foreground sweeps across in 14 f; cut on the frame it fully
  covers. Show an action before (tap) and its result after.
