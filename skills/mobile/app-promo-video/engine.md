# Creatives engine (Remotion)

Scaffold this when the project has no engine yet. Keep it outside app code
(e.g. `marketing/creatives/`, git-ignore `node_modules/`, `out/`, `.env`).

```bash
npm init -y && npm i remotion @remotion/cli @remotion/google-fonts react react-dom
npm i -D typescript @types/react
npx tsc --noEmit -p .
```

## Videos are data

One generic composition (`AdVideo.tsx`) lays out any spec per ratio; each video is a spec file.
Frames at 30 fps.

```ts
type Shot = {
  from: number;                 // frame the shot starts
  src?: string;                 // 'video/x.mp4' (public/), or
  still?: string;               // 'img/x.png'
  start?: number;               // frame offset inside the clip
  rate?: number;                // playbackRate, speeds up slow scrolls
  zoom?: {at: number; to: number; focus: number};
  taps?: {at: number; x: number; y: number}[];   // ripple, x/y = 0..1 of the screen
};

type AdSpec = {
  frames: number; font: string;
  hookEnd: number;                               // hook fades out around here
  hook: (layout) => React.ReactNode;             // sticker pop, headline, …
  shots: Shot[];                                 // shown inside a phone frame
  vo: {file: string; align: Alignment; at: number; hot?: string[]; breaks?: number[]}[];
  confetti?: number[];
  sounds?: {file: string; at: number; volume?: number}[];
  cta: {at: number; tagline: string; badge?: string};
  music?: string | null;                         // null = no music bed
};
```

- `align` is the json from `scripts/tts.py`; captions are built from it word by word.
  `hot` words (token incl. punctuation) get the accent colour.
- `breaks` = word indices where a new caption chunk starts. Re-time the chunk's words from its
  first word and start its Sequence at `vo.at + floor(chunkSec * fps)` (`round` leaves a blank
  frame between chunks).
- Register specs in `Root.tsx` as `<id>-{9x16,16x9,1x1}`; props `skin` (background theme) and
  `safe` (overlay platform unsafe zones).

## Components worth having

- `PhoneFrame` — clip inside a device frame, spring in after the hook, zoom support.
- `StickerPop` — images spring in one by one (≈5-frame stagger), slight rotation, gentle bob;
  card style = rounded corners + hard offset shadow.
- `Caption` — word-timed, ≤2 lines, accent on `hot` words.
- `ScoreBadge`, `Pill`, `Confetti`, `CtaCard` (logo + tagline + optional static store badge).
- `Background` driven by a skin: solid colour + halftone dots (`radial-gradient`, ~34 px) +
  faint drifting brand glyphs.

## Layout per ratio

- 9:16: big phone, captions above it, hook fills the top two thirds.
- 16:9: phone on the right, text on the left; give the hook its own text position.
- 1:1: smaller phone, captions above.
