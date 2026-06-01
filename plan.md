# plan.md (updated)

## 1) Objectives
- Deliver a **link-only, no-login**, chat-aesthetic posting platform titled **“dayna 🖤 rachel”**.
- Ensure **no end-to-end / 2‑way encryption features**:
  - No messaging, no comments, no private keys/secrets.
  - Simple **post + view** behavior (Instagram-like), with URL-only access.
- Provide a **minimalistic chat-log aesthetic** while functioning as a blog feed:
  - Chronological order (oldest → newest), newest appears at the **bottom**.
  - Right side = current browser/device’s posts; left side = other devices.
- Include bilingual support:
  - Every text post includes **original + EN↔RU translation** (auto-detect) inside the same bubble with a **25% opacity black divider**.
- Support rich posts:
  - Text, image, video, and audio posts.
  - Audio posts include **word-level timestamp transcription** synced to playback + translation.
- Visual spec adherence:
  - Soft neon rainbow gradient background.
  - Tiny black sparkle rain overlay.
  - Custom black cursor + sparkle trail (desktop only).
  - Verdana font, **40pt title**, **21pt bubble text**, all text black.
  - Bubble background translucent white @ **50% opacity**.
  - Newest contiguous run of posts glows with neon gradient halo.

**Status update**
- **Phase 1 (Core POC): COMPLETE** — translation + Whisper (word timestamps) + dictation validated.
- **Phase 2 (V1 App Development): COMPLETE** — full stack implemented; **testing_agent_v3: 100% pass (23/23)**.
- **Phase 3 (Polish + Stability): READY** — optional improvements only.

---

## 2) Implementation Steps

### Phase 1 — Core POC (Isolation: must pass before app build)
**Goal:** validate external integrations + required response formats.

✅ **COMPLETED**
1. **Create `/app/tests/test_core.py`**
   - Translation test: auto-detect input language and translate to the other language (EN↔RU) via Emergent LLM.
   - Whisper STT dictation test: audio → plain text.
   - Whisper STT audio-post test: audio → **word timestamps** `words[{word,start,end}]`.
   - Validations:
     - non-empty translations
     - timestamps monotonic increasing
     - multilingual coverage (EN + RU)

2. **POC outcome / key implementation note**
   - Whisper **word timestamps confirmed** using:
     - `response_format="verbose_json"`
     - `timestamp_granularities=["word"]`
   - (Combining `word` + `segment` granularities was unreliable; fixed by using **word-only**.)

**User stories (Phase 1) — DONE**
1. Translate EN → RU.
2. Translate RU → EN.
3. Transcribe EN audio.
4. Transcribe RU audio.
5. Obtain word-level timestamps suitable for playback sync.

---

### Phase 2 — V1 App Development (MVP)
**Goal:** build the full app around the proven POC flows.

✅ **COMPLETED**

1. **Backend (FastAPI + MongoDB + emergentintegrations)**
   - Core behavior:
     - No auth.
     - No E2EE.
     - Accepts a client-generated `device_id` (localStorage) for UI alignment.
   - Models:
     - `Post` with `device_id`, `type`, `text`, `translation`, `media[]`, `audio{data_url,mime,duration,text,translation,words[],translation_words[]}`, `created_at`.
   - Endpoints implemented:
     - `GET /api/` health
     - `GET /api/posts` (oldest → newest)
     - `POST /api/posts` create post (text/image/video/audio); auto-translate text
     - `POST /api/translate` EN↔RU auto-detect translation
     - `POST /api/transcribe` Whisper **word timestamps** + sentence translation + word-aligned translation
     - `POST /api/dictate` Whisper plain transcription for dictation
   - Attachments:
     - Stored as data URLs (base64) for v1 simplicity.

2. **Frontend (React)**
   - Single-page UI:
     - Title: “dayna 🖤 rachel” lowercase, Verdana, 40pt, black.
     - Background: soft neon rainbow gradient.
     - Effects: black sparkle rain canvas overlay; custom black cursor + sparkle trail (desktop only).
   - Feed:
     - Chat bubbles with translucent white @ 50% opacity, Verdana 21pt black text.
     - Each text bubble shows original + divider + translation.
     - Newest contiguous run glow halo matches background gradient.
   - Composer:
     - Fixed bottom bar translucent white @ 50%.
     - Buttons: 📎 attach, 🎤 dictation, 🎵 audio record, text input, 🖤 send.
     - Utility buttons are black with neon rainbow gradient icons.
     - Attachment previews appear above input before send.
     - Audio recording includes preview + discard before send.
   - Audio posts:
     - Inline player with neon waveform, duration.
     - On play, word-by-word transcript appears synced + translation line beneath.

3. **End-to-end testing (testing_agent_v3)**
   - ✅ COMPLETE: **23/23 tests passed**
   - Verified:
     - Backend endpoints
     - Translation EN↔RU
     - Post creation flows
     - Left/right alignment by device_id
     - Glow logic for newest contiguous run
     - Attachments and previews
     - Audio transcription payloads (words + translation_words)
     - Presence of sparkle rain + cursor trail

**User stories (Phase 2) — DONE**
1. View chronological feed; newest at bottom.
2. Post English text → shows Russian translation.
3. Post Russian text → shows English translation.
4. Attach image/video → preview → publish in bubble.
5. Record audio → preview → publish; playback shows word-synced transcript + translation.
6. Dictate speech → populates composer text.
7. Posts align right for current device, left for others.

---

### Phase 3 — Polish + Stability
**Goal:** final refinements; ship-ready hardening.

🟡 **READY (OPTIONAL / MINIMAL CHANGES LEFT)**
1. **Design exactness pass (optional)**
   - Fine-tune spacing/padding for small phones.
   - Ensure composer layout never collides with platform overlays/badges.

2. **UX improvements (optional)**
   - Add more explicit loading states:
     - while translating
     - while transcribing audio
     - while sending posts
   - Better error messaging for:
     - oversize attachments
     - microphone permission denial
     - transcription/translation upstream failures

3. **Performance + limits (optional)**
   - Enforce server-side size limits for base64 media.
   - Keep particle effects within performance budget.

4. **Regression test (optional)**
   - Re-run testing_agent_v3 after any polish changes.

**User stories (Phase 3) — OPTIONAL**
1. Effects remain smooth while scrolling/posting.
2. Glow logic remains correct after refresh and cross-device posts.
3. Audio transcript stays aligned on pause/seek/replay.
4. Clear feedback for size limits and recording permissions.
5. Usable/readable on mobile widths.

---

## 3) Next Actions
1. **Ship as-is** (Phase 2 complete; tests green).
2. If desired, implement Phase 3 optional polish:
   - Improved send/transcribe loading indicators.
   - Mobile composer spacing tweaks.
   - Enforced attachment size limits on backend.
3. Re-run testing_agent_v3 only if Phase 3 changes are made.

---

## 5) Recent Fixes
- **Lowercase tab title fix (COMPLETED)**: `/app/frontend/public/index.html` had lowercase `<title>danya &amp; rachel</title>`, `<meta name="apple-mobile-web-app-title" content="danya & rachel">`, and `<meta name="description">` correctly set, but the live Webpack Dev Server was still serving stale capitalized HTML. Resolved by running `supervisorctl restart frontend`. Verified via `curl` on both localhost:3000 and the public preview URL — all three tags now serve lowercase "danya". Visual screenshot also confirms tab title and on-screen header read "danya 🖤 rachel" in full lowercase.

- **PWA sticky header + Emergent badge spacing (COMPLETED)**: In `@media (display-mode: standalone)` inside `App.css`, the `.app-title` is now `position: sticky; top: 0` with a translucent white-to-transparent gradient backdrop and `backdrop-filter: blur(14px)`. `padding-top` reserves ~64px + safe-area for the centered Emergent badge above. Regular browser mode is unaffected (title remains `static`, badge stays top-right). Verified via Playwright screenshot at 390×844 viewport with injected CSS to simulate standalone.

- **Geometric heart selected (option #3 — COMPLETED)**: User chose heart shape #3 (geometric, sharper bottom point) over the other 5 options shown in `/app/frontend/public/heart-options.html`. Updated `icon-source.html` and `SplashScreen.js` to use this path. Regenerated all 4 PWA icon sizes. AI vision confirms: "The bottom point of the heart is SHARP and DEFINED (geometric/angular)... significantly different from an iOS-style heart."

- **Sticky title backdrop made vivid (COMPLETED)**: Previously the sticky title in PWA mode had a white linear gradient + blur that washed out the gradient colors. Replaced with `background: transparent` + `backdrop-filter: blur(18px) saturate(160%)` so the radial pink/purple/blue background shines through clearly behind the title, even slightly more saturated than the surrounding area.

- **Splash screen redesigned (COMPLETED)**: Removed the "danya & rachel" title text from the splash. Heart now positioned just above vertical middle (~47% center), credits text pinned near the very bottom (~96% bottom). Heart matches the home-screen icon's geometric silhouette. CSS layout uses flex-column with `padding-top: 38vh` to position the heart and `margin-top: auto` on credits to push them to the bottom. Respects iOS safe-area insets.

- **iOS PWA "white box at bottom" fix (COMPLETED, then ITERATED)**: User reported a white strip at the bottom on the deployed PWA that they had to scroll to dismiss.

  Initial fix attempted in `index.css` + `App.css`:
  - `html, body, #root` now use `min-height: 100dvh` instead of `height: 100%`.
  - `html` background set to a vivid pastel purple matching the gradient.
  - Removed `background-attachment: fixed` from body.
  - Added `overscroll-behavior: none` to body.
  - `.composer-wrap` background set to `transparent`.
  - `.bg-stage` explicitly uses `height: 100dvh`.

  User still reported a bar at the bottom (purple, then white again after saturation fix). Final iteration:
  - Removed `filter: saturate(1.6)` from `.bg-stage` — on iOS Safari + PWA standalone, CSS `filter` on a fixed element with `viewport-fit=cover` can fail to paint into the safe-area-inset-bottom region, exposing the body behind it.
  - Boosted the saturation by baking deeper colour values directly into the CSS variables (`--bg-1: #ff66ac`, `--bg-2: #a47bff`, `--bg-3: #58aeff`) and the radial blob backgrounds. Visually matches the previous `saturate(1.6)` look without the WebKit rendering bug.
  - Extended `.bg-stage` past every edge (`top: -40px`, `bottom: -120px`, `height: calc(100dvh + 160px)`) so the gradient overshoots the visible viewport — no chance for a strip to appear at the edges.
  - `html` background also uses the gradient (not solid color) so any iOS PWA viewport-calculation quirk still shows the right colours.
  - Reduced composer pill backdrop from `rgba(255,255,255,0.5)` to `rgba(255,255,255,0.22)` so it doesn't read as a "white bar" at the bottom — the gradient now shines through it.

- **Splash heart positioning fixed (COMPLETED)**: Previous version used `padding-top: calc(38vh + env(safe-area-inset-top))` on the splash container, which on real iOS PWA pushed the heart below middle by adding the ~47px status-bar inset. Replaced with absolute positioning (`position: absolute; top: 38%; left: 50%; transform: translateX(-50%)`) so the heart sits at ~47% center regardless of safe-area-top. Credits also moved to absolute positioning at `bottom: calc(env(safe-area-inset-bottom) + 4vh)` to pin them near the bottom edge.

- **Radial-composed pastel-neon background (COMPLETED)**: `.bg-stage__floor` upgraded from a single linear gradient to a stack of three radial gradients (pink top-left, purple top-right, blue bottom-center) sitting on top of the existing diagonal base. Combined with the existing animated blob layer, the page now has a vivid radial-composed pastel neon background even when motion is paused.

- **One-shot admin wipe endpoint (TEMPORARY — REMOVE AFTER FIRST PROD USE)**: `GET /api/admin/wipe/danya-loves-rachel-clean-slate-2026-xyz789` deletes all posts. Used to give the production database a clean slate. The secret-token path makes it effectively unguessable. Should be removed from `server.py` after the user confirms the prod wipe has happened.

---

## 4) Success Criteria
✅ **Achieved**
- Phase 1: POC proves EN↔RU translation and Whisper STT with usable word timestamps.
- Phase 2: Users can post/view text, image, video, and audio posts; translations always shown; alignment and glow rules correct; sparkle/cursor effects present.
- End-to-end tests: **100% pass (23/23)**.

🟡 **Optional**
- Phase 3: Additional polish and hardening, followed by regression testing.