# plan.md (updated)

## 1) Objectives
- Deliver a **link-only, no-login**, chat-aesthetic posting platform branded **“my love”**.
- Ensure **zero 2‑way encryption** (plaintext storage/serving; no auth; no decryption keys).
- Provide a **minimalistic chat-log aesthetic** while functioning as a blog feed:
  - Chronological order (oldest → newest), newest at the **bottom**.
  - Right side = current browser/device’s posts; left side = other devices.
- Include bilingual support:
  - Every text post includes **original + EN↔RU translation** (auto-detect) inside the same bubble with a **25% opacity black divider**.
- Support rich posts:
  - Text, image, video, and audio posts.
  - Audio posts include **word-level timestamp transcription** synced to playback + translation.
- Visual spec adherence:
  - Soft neon gradient background.
  - Tiny black sparkle rain overlay.
  - Lowercase styling, black text, translucent white chat bubbles.
- PWA behaviors:
  - Installable to iOS home screen (standalone mode), custom splash.
  - Push notifications for new posts (iOS 16.4+).
- **Stability objective (current focus):** eliminate the recurring iOS PWA **bottom white bar** that appears after the virtual keyboard closes.
- **Engineering objective (new):** unblock reliable automated UI testing by providing a **runtime “lite mode”** that disables GPU/paint-heavy effects in headless browsers (Playwright), without affecting real users.

**Status update**
- **Phase 1 (Core POC): COMPLETE** — translation + Whisper (word timestamps) + dictation validated.
- **Phase 2 (V1 App Development): COMPLETE** — full stack implemented and deployed.
- **Phase 3 (Polish + Stability): IN PROGRESS**
  - ✅ iOS composer keyboard drifting: **FIXED (user confirmed)**.
  - 🔴 **P0 iOS PWA white bar on keyboard close:** **fix implemented in preview, awaiting iPhone production verification**.
  - ✅ **Playwright headless crash blocker:** mitigated via **runtime lite mode** (verified by screenshot capture in Playwright).
- **Push banner formatting:** refined for strict 2-line aesthetic.
  - 🟡 Previously user-verified as “fixed”; latest adjustment applied in preview and awaits production iPhone verification.
- **Phase 4 (Day/Night Palette System): COMPLETE in preview** — two saved palettes + automatic time-of-day switching.
  - 🟡 Awaiting **user verification on iPhone in production** (requires redeploy + iOS cache hard reset).
- **Phase 5 (User refinements / asset decisions): COMPLETE in preview**

---

## 2) Implementation Steps

### Phase 1 — Core POC (Isolation: must pass before app build)
**Goal:** validate external integrations + required response formats.

✅ **COMPLETED**
1. Translation test (EN↔RU) via Emergent LLM.
2. Whisper STT dictation test: audio → plain text.
3. Whisper STT audio-post test: audio → **word timestamps** `words[{word,start,end}]`.
4. Confirmed Whisper config:
   - `response_format="verbose_json"`
   - `timestamp_granularities=["word"]`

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
   - No auth.
   - No E2EE.
   - Accepts client-generated `device_id` (localStorage) for UI alignment.
   - Endpoints:
     - `GET /api/` health
     - `GET /api/posts` (oldest → newest)
     - `POST /api/posts` create post (text/image/video/audio) + translation
     - `POST /api/translate` EN↔RU auto-detect translation
     - `POST /api/transcribe` Whisper word timestamps + translation
     - `POST /api/dictate` Whisper plain transcription

2. **Frontend (React PWA)**
   - Background gradient + sparkle rain.
   - Chat bubbles show original + translation.
   - Composer supports attachment + dictation + audio record + send.

**User stories (Phase 2) — DONE**
1. View chronological feed; newest at bottom.
2. Post English text → shows Russian translation.
3. Post Russian text → shows English translation.
4. Attach image/video → preview → publish.
5. Record audio → preview → publish; playback shows word-synced transcript + translation.
6. Dictate speech → populates composer.
7. Posts align right for current device, left for others.

---

### Phase 3 — Polish + Stability
**Goal:** stabilize iOS PWA behaviors and finalize the Day look.

#### 3.1 iOS composer keyboard drift
✅ **COMPLETED / USER-VERIFIED**
- Composer sticks to keyboard reliably in iOS PWA standalone.

#### 3.2 P0 — iOS PWA bottom white bar after keyboard close (Round 14)
**Symptom (new diagnostic info from user):**
- White bar persists **until the user manually scrolls**, then it disappears.
- It returns on the next keyboard open → close cycle.

**Conclusion:**
- This strongly indicates a **LAYOUT / viewport unit cache issue**, not a paint/compositing issue.

**Root cause (Round 14):**
- In iOS PWA standalone with `interactive-widget=resizes-content`, `100dvh` shrinks when the keyboard opens.
- When the keyboard closes, iOS is **slow to recompute `100dvh`** back to the full viewport height.
- Until a user scroll triggers a new layout pass, containers sized with `100dvh` can remain **too short**, leaving the bottom safe-area region unpainted and showing iOS’s default **white**.

✅ **Fix implemented in preview (Round 14):**
1. **Stop using `100dvh` for critical full-screen containers.**
   - Switched:
     - `html`, `body`, `#root`
     - `.app-shell`, `.app-page`
   - From `min-height: 100dvh` to:
     - `min-height: 100vh; min-height: 100lvh;` (fallback + modern)
   - Rationale: `lvh` = **largest viewport height**, stable across keyboard open/close.
2. Removed the now-misguided repaint hack:
   - Deleted `.bg-repaint` CSS rule in `index.css`.
   - Removed `scheduleBgRepaint()` and its invocation from `App.js`.
3. Added thorough comments documenting why `lvh` is required on iOS PWA.

**Engineering status:**
- ✅ Code changes complete in preview
- ✅ ESLint passed
- ✅ Bundling checks passed
- 🟡 Awaiting **production deploy + real iPhone retest**

**Fallback plan (if `lvh` is insufficient):**
- Add a permanent fixed-position **safe-area strip**:
  - `position: fixed; left:0; right:0; bottom:0; height: env(safe-area-inset-bottom)`
  - `background: var(--bg-3-light)`
  - `transform: translateZ(0)` to force stable compositor layer

#### 3.3 Push notification banner formatting — active refinement
🟡 **In verification**
- Latest payload changes target a strict 2-line aesthetic (see Phase 5.5).
- Must be validated on real iOS push banners (production).

#### 3.4 Automated testing stability — Playwright crash mitigation (NEW)
**Problem:**
- Playwright E2E was crashing with `Target crashed` during page load due to a combination of:
  - canvas animations (sparkle rain, cursor trail)
  - `backdrop-filter: blur(...)`
  - `filter: blur(...)` glow
  - multi-layer stacked radial gradients and large fixed composited layers

✅ **Solution implemented: runtime “lite mode”**
- Triggered by:
  - URL param `?lite=1` (also `lite=true|yes`), OR
  - user agent match: `HeadlessChrome` / `Playwright` / `Puppeteer`

**Bootstrapping requirement (important):**
- `html.lite-mode` class is set **synchronously** in an inline `<script>` in `public/index.html` **before React mounts**, so the first paint is already lightweight.

**Lite-mode behavior:**
- **App.js gates** (do not mount):
  - `<BackgroundGradient />`
  - `<SparkleRainCanvas />`
  - `<CursorTrail />`
- **App.js disables** in lite mode (effect early-return):
  - service worker registration
  - push subscription / badge clearing
  - `visibilitychange` listener that triggers the above
- **CSS under `html.lite-mode`** (index.css):
  - disable `backdrop-filter` on bubbles, composer, tooltips, audio preview
  - disable `.bubble--glow` blur + animation
  - replace stacked-radial backgrounds (`body::before`, `.bg-stage__floor`, `.app-title::before`) with **only** `var(--bg-gradient)`
  - remove compositing hints (`transform: translateZ(0)`, `will-change`) from large fixed layers
  - defence-in-depth: hide sparkle/cursor elements if ever mounted

**Verification:**
- ✅ Playwright now loads `/?lite=1` successfully; screenshot captured; DOM assertions passed (title rendered, empty-state visible, composer visible; sparkle/bg-stage absent).
- ✅ Detector logic sanity-checked: real UA + no param → FULL; headless UA or param → LITE.

---

### Phase 4 — Day/Night Palette System
**Goal:** support two saved palettes (Day + Night) and auto-switch by time of day with minimal scope.

✅ **COMPLETE in preview**

#### 4.1 Requirements (implemented)
1. **Two palettes saved as design tokens**
   - **DAY**: pink/yellow/green
     - `#FF66AC`, `#FFD66B` (bg), `#5FD2A0`
     - Icon stops: `#FF66AC`, `#FFE049`, `#3FE2A5`
   - **NIGHT**: pink/purple/blue (revived prior palette)
     - `#FF66AC`, `#A47BFF`, `#58AEFF`

2. **Switching (automatic)**
   - Local time cutoffs:
     - **07:00 → Day**
     - **19:00 → Night**
   - Re-evaluates every 60s and on tab `visibilitychange`.

3. **Scope of theme change (implemented)**
   - Background gradient (all layers: body, title strip, floor, blobs).
   - Composer icons palette via CSS variables.
   - **Note:** Splash does *not* follow day/night (see Phase 5); splash is intentionally hardcoded.
   - App icon sets generated for both palettes (see limitation below).

4. **Known iOS PWA limitation (documented)**
   - iOS captures the Home Screen icon at **“Add to Home Screen” time** and does **not** refresh it dynamically.
   - Night icons are generated as alternate assets for future builds / Android / reinstall.

#### 4.2 Implementation (what was changed)
1. **Theme tokens**
   - Added `:root[data-theme="day"]` and `:root[data-theme="night"]` palette blocks.
   - Tokenized radial/background layers to use:
     - `--bg-1/2/3`, `--bg-1-light/2-light/3-light`, `--bg-gradient`, `--glow-gradient`.

2. **Time-of-day theme controller**
   - `/app/frontend/src/lib/theme.js`
     - `useTimeOfDayTheme()` hook
     - `getThemeForDate()` helper

3. **No theme-flash on load**
   - `public/index.html` includes a synchronous inline script that sets `data-theme` before React renders.

4. **Theme-aware SVG icon gradients (composer surfaces)**
   - `src/lib/icons.js` uses CSS variables for SVG stop colors:
     - `--c-icon-1/2/3` via the `style` prop.

5. **Parameterized icon source + generated icon sets**
   - `public/icon-source.html` supports `?theme=day|night`.
   - `tests/generate_icons.py` generates:
     - Day: `icon-192.png`, `icon-512.png`, `icon-1024.png`, `apple-touch-icon.png`
     - Night: `icon-192-night.png`, `icon-512-night.png`, `icon-1024-night.png`, `apple-touch-icon-night.png`

#### 4.3 Testing / verification
✅ Preview verification (completed)
- Bundling checks clean (esbuild) and theme tokens present in served bundle.
- Verified gradients and icon palettes using generated previews.

🟡 Production verification (pending user)
- After redeploy, user must hard reset iOS PWA cache:
  - Delete app → Safari Advanced → Website Data → delete site → reinstall.
- Verify:
  - Between 07:00–18:59 shows **Day** palette.
  - At/after 19:00 shows **Night** palette.

---

### Phase 5 — User refinements (assets + audio coherence + push)
**Goal:** apply user-directed artistic decisions that override/extend prior theming rules.

✅ **COMPLETE in preview**

#### 5.1 Home icon strategy
- **Home icon remains Day palette** (pink→yellow→green diagonal).
- Manifest continues to point at Day icons.
- Night icon files remain available as alternates, but not used by default.

#### 5.2 Splash screen (“original splash” restored + title + bigger heart)
- Splash remains:
  - **Black background** (CSS `.splash { background: #000; }`).
  - **Geometric heart** shape (matches home icon silhouette).
  - Heart fill is **hardcoded linear diagonal** gradient:
    - `#ff7fb8` → `#b695ff` → `#7fbdff`.
  - Title text added at top:
    - **“danya & rachel”**.
  - Heart resized and repositioned to fill the space under the title:
    - `.splash__heart` width: `clamp(220px, 78vw, 380px)`
    - anchored at `top: 18%` so it’s larger but **not lower** than before.
- Splash is intentionally **NOT theme-aware** so it reads the same at every launch.
- iOS one-time safe-area paint scroll nudge remains intact.

#### 5.3 Audio bubble surface locked to V4 gradient (playback + waveform)
- User selected **V4** audio gradient:
  - **pink → peach → yellow → mint** (4 stops, horizontal)
  - `#FF85C0` → `#FFC4A8` → `#FFE49B` → `#88E0B5`
- **Waveform** (`components/Waveform.js`) uses V4.
- **Play / Pause icons** are V4-locked via `V4AudioStops` in `lib/icons.js`.
- Locking applies to:
  - Audio post player play/pause buttons.
  - Composer audio preview play/pause button.
- These elements are intentionally **NOT theme-aware** so audio playback surfaces remain consistent across day/night.

#### 5.4 Composer “Audio post” record button (AudioWaveIcon) uses B3 layout, theme-aware
- Updated **AudioWaveIcon** gradient layout to **B3 pink-loop**:
  - 6-stop pattern with a loop-back at 60%:
    - `c1 → c2 → c3 → c1 → c2 → c3`
- Implemented as `B3PinkLoopStops()` in `src/lib/icons.js`.
- Uses CSS variables `--c-icon-1/2/3` so it **auto-swaps** by theme:
  - Day: pink → yellow → mint → pink → yellow → mint
  - Night: pink → purple → blue → pink → purple → blue
- Other composer icons unchanged:
  - PaperclipIcon: VerticalThirdsStops (theme-aware)
  - MicIcon: SwagStops mint-replacement (theme-aware)
  - CloseIcon: SwagStops (theme-aware)

#### 5.5 iOS push notification: strict 2-line banner attempt (Round 5)
- Goal: user-visible 2-line banner content:
  - **Bold line:** `from my love`
  - **Regular line:** `1 new message` / `N new messages`
- Backend change (`/app/backend/server.py`, `send_push_to_others`):
  - `title`: `"🖤"` → `"from my love"`
  - `body`: unchanged
- Note: iOS may still show its own system header (app name) above these lines.
  - This is iOS-mandatory chrome and not controllable from web push.

#### 5.6 Preview artifacts for user review (generated)
- Composer audio-wave B3 day+night preview:
  - `/_preview/audiowave_b3_both.png`

---

## 3) Next Actions
1. **User verification in production (iPhone) — Round 14 white-bar fix**
   - Redeploy production.
   - Perform iOS hard reset (delete app + clear website data + reinstall).
   - Re-test specifically:
     - Open keyboard → close keyboard.
     - Confirm **NO white bar** at the bottom.
     - Confirm you do **not** need to scroll to “fix” it.

2. **Automated verification in preview (Playwright) — now unblocked**
   - Use `?lite=1` in Playwright runs.
   - Add/maintain a minimal E2E smoke suite:
     - app loads
     - composer visible
     - send text post (mock or live)
     - verify bubble appears
   - (Optional) add a second run without `?lite=1` for non-headless/manual visual checks only.

3. **User verification in production (iPhone) — Day/Night + assets**
   - Confirm:
     - Day palette during 07:00–18:59.
     - Night palette at/after 19:00.
     - Splash: black background + title “danya & rachel” + larger heart + diagonal pink/purple/blue.
     - Composer 3rd button (audio-wave) uses B3 layout and swaps day/night correctly.
     - Audio bubble waveform + play/pause remain V4 and look coherent.

4. **Push notification validation (real device)**
   - Trigger a new post from another device.
   - Confirm banner content:
     - bold: “from my love”
     - body: “N new messages”
   - If iOS still shows 3 visible content rows, collect screenshot and we’ll iterate.

5. **If white bar persists after Round 14**
   - Implement fallback: permanent `safe-area-strip` fixed element (GPU-layered) to guarantee bottom paint.

---

## 4) Success Criteria
✅ Achieved in preview
- Day/Night palettes exist and switch automatically by time.
- Background layers and composer icon set are theme-aware.
- Home icon uses Day palette.
- Splash: black background + title + larger heart + hardcoded diagonal pink/purple/blue gradient.
- Audio playback surface is coherent (V4 waveform + play/pause).
- Composer audio record button (AudioWaveIcon) uses B3 pink-loop and swaps day/night.
- Build clean (esbuild 0 errors). Backend healthy.
- **Round 14 white-bar fix implemented:** containers now use `100lvh` instead of `100dvh` and repaint hack removed.
- ✅ **Automated test stability:** Playwright can load the app in **lite mode** without crashing.

🟡 Pending user verification
- Confirm **iOS PWA white bar is eliminated** after keyboard close (no manual scroll needed).
- Confirm behavior on iPhone production build after redeploy + cache hard reset.
- Confirm push notification banner renders as intended on iOS.

---

## 5) Recent Fixes
- **iOS composer keyboard drifting**: fixed; user confirmed stable.
- **Round 14 — iOS PWA white bar (layout cache) fix:**
  - Switched critical containers from `min-height: 100dvh` → `min-height: 100lvh` (with `100vh` fallback):
    - `html`, `body`, `#root` in `index.css`
    - `.app-shell`, `.app-page` in `App.css`
  - Removed `.bg-repaint` CSS and the `scheduleBgRepaint()` JS mechanism (wrong root cause).
  - Added documentation comments explaining why `lvh` is required on iOS PWA.
- **Playwright crash mitigation via runtime lite mode (NEW):**
  - Trigger: `?lite=1` OR UA match `HeadlessChrome|Playwright|Puppeteer`.
  - `html.lite-mode` set **synchronously** in `public/index.html` before React mounts.
  - App.js skips mounting heavy visuals: BackgroundGradient, SparkleRainCanvas, CursorTrail.
  - App.js skips SW + push/badge effects in lite mode.
  - index.css disables backdrop-filter, glow blur, and simplifies background paints in lite mode.
  - Verified Playwright loads `/?lite=1` and can capture screenshots + evaluate DOM.
- **Day/Night palette system**: completed in preview.
  - Tokenized CSS gradients across `index.css` and `App.css`.
  - Added `useTimeOfDayTheme()` and an early theme script in `index.html`.
  - Re-themed SVG icon gradients via CSS variables.
  - Parameterized icon-source and generated Day + Night PNG sets.
- **Splash updates (Round 5)**:
  - Added title “danya & rachel”.
  - Enlarged heart to fill title-to-credits space without pushing it lower.
- **Audio UI updates (Round 5)**:
  - Composer audio-wave icon switched to B3 pink-loop (theme-aware).
  - Audio playback waveform + play/pause remain V4-locked.
- **Push notification banner (Round 5)**:
  - Backend payload title changed to `from my love` to target a strict 2-line content look.
