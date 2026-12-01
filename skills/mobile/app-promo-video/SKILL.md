---
name: app-promo-video
description: Use when making promo or ad videos for a mobile app feature - TikTok, Facebook/Reels, YouTube Shorts, Google Ads App campaign creatives, still ad images, captions and hashtags for posting. Triggers on "làm video quảng bá", "video giới thiệu tính năng", "creative quảng cáo", "video tiktok", "ad creative", "promo video", "hook 3s đầu", Remotion, ElevenLabs voice-over, emulator screen recording for marketing.
---

# App promo video

## Overview

Real app footage recorded on an emulator, framed in a phone on a branded background, with a
3-second hook, ElevenLabs voice-over and word-timed captions, assembled as data in a Remotion
engine and rendered to −14 LUFS. Every frame must be something the app really does.

`<skill>` below = this skill's folder.

## 0. Project context first

Look for an existing creatives engine before building one: `remotion.config.ts` /
`marketing/` in the repo or on a creatives branch, plus project notes (memory, CLAUDE.md) on
earlier batches — chosen background, voices, music/badge rules, capture coordinates.
Reuse what exists. With no engine, scaffold one from `engine.md`.

## 1. Brief — one question at a time, each with a recommendation

First check what is actually new: `git log --oneline main -- <feature dir>` and the release
notes. If the feature shipped long ago, ask whether the owner means a newer change.
Ask only what changes the output; default the rest from the table or from project notes.

| Decision | Ask / default |
|---|---|
| Platform | TikTok/Facebook → 9:16 only, 20–25 s. Google Ads App → 9:16 + 16:9 + 1:1, 15–20 s, plus stills 1200×628, 1080×1080, 1080×1920 |
| Language | Ask; recommend the language of the main paying market. Each extra language needs its own spec, voice and usually its own campaign |
| Angle | One feature = one video = one hero. Several angles → let the ad platform pick the winner |
| Voice-over | ElevenLabs API called by me, key in an env var from the login shell (never pasted in chat). Free plan = drafts only; a paid plan is required for commercial use |
| Music | Organic social: default none — copyright worries. Paid ads: generated music on a paid plan |
| End card | Logo + tagline. Store badge only where the platform expects it, and static (store badge guidelines forbid animating it) |
| Background | Use the project's last chosen skin. New project: show 3–4 skins as one stills sheet |

Then show a concept table (hook in first 3 s · body · end line) per video and get "ok" before
recording.

## 2. Honesty rules

- Words, lessons, items shown must exist in the app's real content. Inspect content first and
  rewrite the script when an idea isn't backed by real content.
- Scores/results come from the real logic. For speech scoring, a capture-only build that replays
  a PCM file instead of the mic (never committed) gives real scores on an emulator. Check the
  clip's transcript with an offline recogniser first: ASR language models silently "fix" mild
  mispronunciations.
- No fake UI or notifications. Cut anything showing real users' data (leaderboards, names).
- Don't claim "free" if parts are paid.

## 3. Capture on the emulator

```bash
emulator -avd <MyAvd> -no-audio -no-snapshot-save -memory 4096 -cores 4 -port 5580 &
export ANDROID_SERIAL=emulator-5580
adb shell cmd locale set-app-locales <pkg> --locales en-US
adb shell svc power stayon true; adb shell settings put system screen_off_timeout 1800000
adb emu screenrecord start --time-limit 60 rec/shot.webm   # host-side, steady 24 fps, max 180 s
# ...scripted adb input taps/swipes...
adb emu screenrecord stop
ffmpeg -i rec/shot.webm -r 30 -c:v libx264 -crf 18 -pix_fmt yuv420p -an public/video/shot.mp4
```

- Install the capture APK built from the current main branch; a creatives branch holds only the
  engine and may be far behind.
- Use a dedicated AVD + port. Before trusting a take, check
  `adb shell dumpsys activity activities | grep mResumedActivity` — other sessions launch apps
  on shared emulators. Kill only your own emulator at the end.
- Pass `-memory 4096` on the command line; `hw.ramSize` alone may leave 2 GB and swapping makes
  on-device ML take minutes.
- In-guest `adb shell screenrecord` drops to ~5 fps under load — don't use it.
- Long takes: chain ≤170 s segments and keep the one with the reveal.
- `uiautomator dump` hangs on animated screens: screenshot (`adb exec-out screencap -p`,
  `sips -Z 1000`), compute the scale to real pixels, tap by coordinates.
- Clean home screen for widget shots: `pm clear com.google.android.apps.nexuslauncher`, then pin
  widgets with `input draganddrop`.
- Real-time games (objects keep moving): pause → screenshot → plan the tap → resume + tap after
  the countdown (`bash <skill>/scripts/play.sh`), then drop paused spans with
  `python3 <skill>/scripts/cutpauses.py` (detects the paused overlay by brightness). Turn-based
  games need no pause.
- Grab the final result screen as a full-res still; clips often stop before it.
- Record scrolling once at a comfortable speed; speed it up later with a playback rate.

## 4. Audio

- `python3 <skill>/scripts/tts.py <voice_id> public/audio/<name> "<line>"` → mp3 + character
  timestamps json. At most 3 calls in parallel (ElevenLabs returns 429); retry the missing ones
  sequentially.
- Pick voices from `GET /v1/voices`; check plan and quota with `GET /v1/user/subscription`.
- Product sounds (word audio etc.): use the app's own clips so the ad matches the product.
- Sound effects: real-world foley for on-screen actions (tap, card slide, typing), CC0 only:
  `python3 <skill>/scripts/freesound.py search "paper slide" --max-duration 1 --limit 5`, then
  `get fs:<id> --out-dir public/audio/sfx` (writes `audio-manifest.json` + credits). No
  game-style bloops. Pin each SFX to a frame in a table — `references/motion.md` § Sound.
- **Never play audio** on the speaker. Check with `ffprobe` and `ebur128` only, and tell the
  owner the sound is unheard.

## 5. Assemble — review stills before any full render

1. Write the spec (shots, VO start frames, highlighted words, taps, sounds, CTA) — `engine.md`.
   Pick motion from `references/motion.md` (rules + recipes with tested numbers): one hero move
   per video, holds ≥1 s on key info, ≤3 whole-frame hits.
2. Hook (frames 0–~90): real objects popping in — widgets cropped from a recorded frame, or the
   app's own artwork from its resources — plus a question or tension line in VO.
3. Time tap ripples and cuts from the footage, not by eye: `bash <skill>/scripts/changes.sh`
   prints when a region's brightness jumps (card flips, score reveal).
4. Captions: max 2 lines; split long VO lines into short TikTok-style chunks.
5. `npx remotion still src/index.ts <id> out/review/f$N.png --frame=$N --scale=0.25` at 6–7 key
   frames → `ffmpeg $(for f in ...; do echo -i f$f.png; done) -filter_complex hstack=7 all.png`
   → look → fix (caption over phone, hook too big, element cut by zoom) → only then render.
6. `bash <skill>/scripts/render.sh <id> out/x.mp4 '<props-json>'` (render + loudnorm −14 LUFS,
   −1 dBTP).
7. Contact sheet of the result: `bash <skill>/scripts/sheet.sh out/x.mp4 out/sheet.png`.
   For YouTube placements also check Shorts unsafe zones (bottom 20–25 %, right rail).

Run `df -h /` before batch renders; a full disk kills renders midway.

## 6. Deliver

- Copy finals to a new folder per batch (`~/Desktop/<app>-<platform>-<feature>/`) and reply
  with a table: file · length · what's in it.
- State plainly: checked by frames only, not listened to.
- **Commit engine/spec changes before finishing** — scratchpad worktrees get deleted, and
  uncommitted batches are lost with them.
- Offer platform copy: TikTok short caption + 5–8 hashtags; Facebook longer with ✅ bullets and
  "Search <app> 👉"; local-language hashtags only when targeting that market.
- The owner uploads. Don't touch ad accounts without approval; when adding assets to a running
  campaign, attach them to one ad group and keep another as control.

## Common mistakes

| Mistake | Fix |
|---|---|
| Script uses words/features not in the app | Inspect real content before writing VO |
| Full render to discover layout bugs | Stills sheet at key frames first |
| Captions 3–4 lines covering the phone | Chunk captions, ≤2 lines |
| Zoom crops the question/prompt | Prefer unzoomed; zoom only with a focus that keeps the prompt |
| Background glyph that reads as a digit (ʒ ≈ 3) | Check decorative glyphs in a still |
| Recording another session's app | Dedicated AVD/port, check the resumed activity |
| Uncommitted work in scratchpad | Commit before reporting done |
| Text readable in code, tiny on a phone | Measure rendered pixels: captions ≥56 px, secondary ≥36 px |
| Answer/score cut away the moment it appears | Hold key info ≥1 s; first drafts are too fast |
| Sheen/glow on every card, whole frame pulsing | One sheen on the hero; ≤3 whole-frame hits |
