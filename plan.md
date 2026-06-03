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

**Status update**
- **Phase 1 (Core POC): COMPLETE** — translation + Whisper (word timestamps) + dictation validated.
- **Phase 2 (V1 App Development): COMPLETE** — full stack implemented and deployed.
- **Phase 3 (Polish + Stability): COMPLETE / USER-VERIFIED**
  - ✅ iOS composer keyboard drifting: **FIXED (user confirmed)**.
  - ✅ iOS push notification banner formatting: **FIXED (user confirmed)**.
- **Phase 4 (Day/Night Palette System): COMPLETE in preview** — two saved palettes + automatic time-of-day switching.
  - 🟡 Awaiting **user verification on iPhone in production** (requires redeploy + iOS cache hard reset).
- **Phase 5 (User refinements / asset decisions): COMPLETE in preview**
  - ✅ Home icon: Day palette locked (pink→yellow→green diagonal) per user.
  - ✅ Splash: restored “previous” black splash with **linear** pink→purple→blue heart (hardcoded, always the same).
  - ✅ Audio surface: waveform + play/pause locked to V4 audio gradient (pink→peach→yellow→mint).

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

✅ **COMPLETED / USER-VERIFIED**
1. **iOS composer keyboard drift**
   - Composer sticks to keyboard reliably in iOS PWA standalone.

2. **iOS push notification banner formatting**
   - Banner now appears correctly (2 lines) per user confirmation.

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
   - **Note:** Splash does *not* follow day/night anymore (see Phase 5); splash is intentionally hardcoded.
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
     - `--c-icon-1/2/3` via the `style` prop (required for SVG var() reliability).
   - Affected icons (theme-aware): paperclip, mic, audio-wave, close (and any other swag/thirds icons).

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

### Phase 5 — User refinements (assets + audio coherence)
**Goal:** apply user-directed artistic decisions that override/extend prior theming rules.

✅ **COMPLETE in preview**

#### 5.1 Home icon strategy
- **Home icon remains Day palette** (pink→yellow→green diagonal).
- Manifest continues to point at Day icons.
- Night icon files remain available as alternates, but not used by default.

#### 5.2 Splash screen (restored “previous splash”)
- Splash remains:
  - **Black background** (CSS `.splash { background: #000; }`).
  - **Geometric heart** shape (matches home icon silhouette).
  - Heart fill is **hardcoded linear diagonal** gradient:
    - `#ff7fb8` → `#b695ff` → `#7fbdff`.
- Splash is intentionally **NOT theme-aware** so it reads the same at every launch.
- iOS one-time safe-area paint scroll nudge remains intact.

#### 5.3 Audio surface locked to V4 gradient
- User selected **V4** audio gradient:
  - **pink → peach → yellow → mint** (4 stops, horizontal)
  - `#FF85C0` → `#FFC4A8` → `#FFE49B` → `#88E0B5`
- **Waveform** (`components/Waveform.js`) already uses V4.
- **Play / Pause icons** updated to match V4 via `V4AudioStops` helper in `lib/icons.js`.
- Locking applies to:
  - Audio post player play/pause buttons.
  - Composer audio preview play/pause button.
- These audio elements are intentionally **NOT theme-aware** so audio surfaces remain consistent across day/night.

#### 5.4 Preview artifacts for user review
- Comparison sheet of historical waveform gradients:
  - `/_preview/audio_variants.png`
- Verified outputs:
  - `/_preview/splash_restored.png`
  - `/_preview/audio_button_v4.png`

---

## 3) Next Actions
1. **User verification in production (iPhone)**
   - Redeploy production.
   - Perform iOS hard reset (delete app + clear website data + reinstall).
   - Confirm:
     - Day palette during 07:00–18:59.
     - Night palette at/after 19:00.
     - Composer icons follow day/night theme.
     - Splash matches restored black + pink/purple/blue look.
     - Audio bubble waveform + play/pause are the V4 gradient and look coherent.

2. (Optional) Decide whether any additional audio elements should be V4-locked
   - If there are other audio-related icons (e.g., an “audio” attachment glyph) that should match V4, list them and apply the same stop set.

---

## 4) Success Criteria
✅ Achieved in preview
- Day/Night palettes exist and switch automatically by time.
- Background layers and composer icon set are theme-aware.
- Home icon uses Day palette.
- Splash is restored: black background + linear diagonal pink/purple/blue heart.
- Audio waveform and play/pause share the same V4 gradient for a coherent audio surface.
- All changes build clean (esbuild 0 errors).

🟡 Pending user verification
- Confirm behavior on iPhone production build after redeploy + cache hard reset.

---

## 5) Recent Fixes
- **iOS composer keyboard drifting**: fixed; user confirmed stable.
- **iOS push notification banner formatting**: fixed; user confirmed stable.
- **Day/Night palette system**: completed in preview.
  - Tokenized CSS gradients across `index.css` and `App.css`.
  - Added `useTimeOfDayTheme()` and an early theme script in `index.html`.
  - Re-themed SVG icon gradients via CSS variables.
  - Parameterized icon-source and generated Day + Night PNG sets.
- **Phase 5 refinements (preview)**:
  - Splash reverted to black + linear diagonal pink/purple/blue heart (hardcoded).
  - Audio chosen gradient = V4; play/pause updated to match waveform.
