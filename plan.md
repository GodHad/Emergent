# plan.md (updated)

## 1) Objectives
- Deliver a **link-only, no-login**, chat-aesthetic posting platform branded **“my love”**.
- Ensure **zero 2‑way encryption**:
  - Store and serve posts as **plaintext JSON**.
  - **No auth** / no keys / no decryption required by viewers.
- Provide a minimal chat-log aesthetic while functioning as a private blog feed:
  - Chronological order (oldest → newest), newest at the **bottom**.
  - Right side = current browser/device’s posts; left side = other devices.
- Include bilingual support:
  - Every post shows **original + EN↔RU translation** in the same bubble with a **25% opacity black divider**.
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
- **Stability objective (current focus):** eliminate recurring iOS PWA **bottom bar** artifacts (green/white) that appear in the **home-indicator / safe-area-inset-bottom** zone and push/visually separate the composer.
- **Engineering objective:** maintain reliable automated UI testing via **runtime “lite mode”** that disables GPU/paint-heavy effects in headless browsers (Playwright), without affecting real users.

**Status update**
- **Phase 1 (Core POC): COMPLETE** — translation + Whisper (word timestamps) validated.
- **Phase 2 (V1 App Development): COMPLETE** — full stack implemented and deployed.
- **Phase 3 (Polish + Stability): IN PROGRESS**
  - ✅ iOS composer keyboard drifting: **FIXED (user confirmed earlier)**.
  - ✅ iOS PWA bottom bar RCA completed; **new fix implemented in preview** (see 3.2) to prevent iOS chrome white from leaking into safe-area zone.
  - 🟡 Awaiting **production deploy + iPhone verification** (still required because iOS PWA caching is aggressive).
  - ✅ Playwright headless crash blocker: mitigated via **runtime lite mode**.
- **Phase 4 (Day/Night Palette System): COMPLETE in preview** — two saved palettes + automatic time-of-day switching.
  - 🟡 Awaiting iPhone production verification.
- **Phase 5 (User refinements / asset decisions): COMPLETE in preview**.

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

#### 3.2 P0 — iOS PWA bottom bar in safe-area-inset-bottom zone (new RCA + fix)
**User symptom (latest):**
- “Green bar” disappeared, but a **white bar** appeared at the very bottom.
- Composer appears to **hover** above the bottom due to the bar.

**Correct diagnosis (new):**
- Not a cache artifact. This was iOS PWA standalone chrome (default **white**) showing through the **safe-area-inset-bottom** region whenever the fixed gradient layer (`.bg-stage`) is clipped/under-painted by iOS WebKit.

**Why the bug seemed to change colors across rounds:**
- A previous revision made `html/body` fully transparent to avoid a separate overscroll color-bleed bug.
- That transparency allowed iOS’s **white** chrome to leak through the safe-area region.
- The original “green bar” in older rounds was largely a **color mismatch** artifact:
  - body/html used `--bg-3` (deeper mint `#5FD2A0`)
  - while `.bg-stage` bottom radial peak uses `--bg-3-light` (lighter mint `#88E0B5`)
  - adjacent shades read as a hard “bar”. The bug was the mismatch, not the presence of a fallback color.

✅ **Fix implemented in preview (Option A: iOS Messages-style composer shelf):**
1. Add a full-bleed “shelf” under the composer:
   - `.composer-wrap::after` pseudo-element
   - Paints 22% white frosted-glass surface (`--composer-bg`) and extends **past the screen bottom**.
   - Geometry ensures it starts exactly at the **pill bottom** and covers the safe-area zone.
2. Restore safe-area fallback colors (pixel-matched):
   - Set `html` and `body` background-color to `var(--bg-3-light)` (NOT `--bg-3`).
   - `--bg-3-light` matches the bottom-center radial peak color in `.bg-stage__floor`.
   - Auto-swaps day (mint) ↔ night (light blue).
3. Lite-mode stability:
   - Disable backdrop-filter on the new pseudo-element in `html.lite-mode` to avoid headless renderer crashes.

**Files changed:**
- `/app/frontend/src/App.css`
  - Added `.composer-wrap::after` frosted shelf.
  - Updated comments clarifying the iOS safe-area behavior.
- `/app/frontend/src/index.css`
  - Restored `html` + `body` fallback background-color to `var(--bg-3-light)`.
  - Added lite-mode override for `.composer-wrap::after` blur.

**Verification performed (agent-side):**
- ✅ Playwright tests at iPhone 14 Pro viewport (390×844) in `?lite=1`.
- ✅ Verified day + night palettes.
- ✅ Simulated iPhone home indicator inset by setting `--composer-bottom-pad: 34px`.
- ✅ Confirmed `.bg-stage` still overshoots and covers top/bottom in full stack (no top overscroll regression).

**Engineering status:**
- ✅ Code complete in preview.
- 🟡 Awaiting **production deploy + real iPhone verification**.

**Fallback plan (if any bottom artifact persists on real devices):**
- Add an explicit fixed `safe-area-strip` element:
  - `position: fixed; left:0; right:0; bottom:0; height: env(safe-area-inset-bottom)`
  - `background: var(--bg-3-light)`
  - `transform: translateZ(0)`

#### 3.3 Push notification banner formatting — active refinement
🟡 **In verification**
- Latest payload changes target a strict 2-line aesthetic (see Phase 5.5).
- Must be validated on real iOS push banners (production).

#### 3.4 Automated testing stability — Playwright crash mitigation
✅ **Implemented: runtime “lite mode”**
- Triggered by:
  - URL param `?lite=1` (also `lite=true|yes`), OR
  - user agent match: `HeadlessChrome` / `Playwright` / `Puppeteer`
- Bootstraps `html.lite-mode` **before React mounts** via inline script in `public/index.html`.
- App.js gates/avoids mounting heavy canvases and (optionally) heavy backgrounds.
- CSS disables backdrop-filter and expensive paints in lite mode.

---

### Phase 4 — Day/Night Palette System
**Goal:** support two saved palettes (Day + Night) and auto-switch by time of day with minimal scope.

✅ **COMPLETE in preview**

#### 4.1 Requirements (implemented)
1. **Two palettes saved as design tokens**
   - **DAY**: pink/yellow/green
   - **NIGHT**: pink/purple/blue
2. **Switching (automatic)**
   - Local time cutoffs:
     - **07:00 → Day**
     - **21:00 → Night**
   - Re-evaluates every 60s and on tab `visibilitychange`.
3. Theme scope:
   - Background gradient layers
   - Composer icon palette via CSS variables
   - Splash intentionally not theme-aware

🟡 Production verification pending:
- Requires redeploy + iOS PWA cache reset.

---

### Phase 5 — User refinements (assets + audio coherence + push)
✅ **COMPLETE in preview**

#### 5.1 Home icon strategy
- Home icon remains Day palette.

#### 5.2 Splash screen (“original splash” restored + title + bigger heart)
- Black background + title + larger heart + fixed diagonal gradient.

#### 5.3 Audio bubble surface locked to V4 gradient
- Playback surfaces consistent across themes.

#### 5.4 Composer “Audio post” record button uses B3 layout, theme-aware
- Uses CSS vars `--c-icon-1/2/3` to swap by theme.

#### 5.5 iOS push notification: strict 2-line banner attempt
- Backend push payload tuned.

---

## 3) Next Actions
1. **Deploy preview → production** (user’s iPhone tests production).
2. **Mandatory iOS verification steps (because iOS PWA caches aggressively):**
   - Delete the PWA from home screen
   - Safari → Advanced → Website Data → delete the site
   - Reinstall PWA
3. **Retest on iPhone (production) — focus checks:**
   - Keyboard closed: composer sits naturally at bottom with no bar artifacts.
   - Keyboard open/close cycles: no persistent white/green strip in the home-indicator zone.
   - No “composer hovering way up” visual.
4. **Push notification validation (real iOS device):**
   - Trigger a new post from another device.
   - Confirm banner content matches the 2-line aesthetic goal.
5. **If any bar persists:**
   - Implement the fallback `safe-area-strip` element for absolute guarantee.

---

## 4) Success Criteria
✅ Achieved in preview
- Full app works: posting + translations + whisper word timestamps.
- Day/Night palettes exist and switch automatically.
- PWA install + splash behaviors intact.
- Lite mode allows Playwright to load and screenshot without crashing.
- **iOS safe-area bottom bar fix implemented:**
  - Composer shelf (`.composer-wrap::after`) extends to bottom.
  - html/body fallback backgrounds set to `--bg-3-light` (theme-aware, pixel-matched).

🟡 Pending user verification (production iPhone)
- Confirm the bottom white/green bar is gone in standalone PWA.
- Confirm no regressions with keyboard open/close.
- Confirm push notification banners on iOS look acceptable.

---

## 5) Recent Fixes
- **Lite-mode** (`?lite=1`) to unblock Playwright (headless crash mitigation).
- **iOS keyboard drift:** stabilized with visualViewport logic + re-anchor kicks.
- **Background layer structural fix:** `.app-frame` contains fixed layers to avoid clipping in scroll container.
- **P0 iOS bottom bar fix (new RCA):**
  - Added `.composer-wrap::after` frosted shelf extending past bottom.
  - Restored `html/body` background-color to `var(--bg-3-light)` to prevent iOS chrome white leaks and eliminate color mismatch artifacts.
  - Added lite-mode blur override for the new shelf.
