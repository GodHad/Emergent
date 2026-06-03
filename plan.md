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
  - ✅ Remaining icon/splash gradient tweaks: **DONE in preview**.
- **Phase 4 (Day/Night Palette System): COMPLETE in preview** — two saved palettes + automatic time-of-day switching.
  - 🟡 Awaiting **user verification on iPhone in production** (requires redeploy + iOS cache hard reset).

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

✅ **COMPLETED (preview)**
3. **Icon/splash gradient adjustments**
   - Splash heart gradient: diagonal **top-left → bottom-right**.
   - Paperclip: preserved calm 3-stop top-down gradient.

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
   - Splash heart palette via CSS variables.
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
   - New file: `/app/frontend/src/lib/theme.js`
     - `useTimeOfDayTheme()` hook
     - `getThemeForDate()` helper

3. **No theme-flash on load**
   - `public/index.html` includes a synchronous inline script that sets `data-theme` before React renders.

4. **Theme-aware SVG icon gradients**
   - `src/lib/icons.js` now uses CSS variables for SVG stop colors:
     - `--c-icon-1/2/3` via the `style` prop (required for SVG var() reliability).

5. **Theme-aware splash heart**
   - `src/components/SplashScreen.js` heart gradient is diagonal and uses `--c-icon-1/2/3`.

6. **Parameterized icon source + generated icon sets**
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

## 3) Next Actions
1. **User verification in production (iPhone)**
   - Redeploy production.
   - Perform iOS hard reset (delete app + clear website data + reinstall).
   - Confirm:
     - Day palette in daytime.
     - Automatic switch to Night at 19:00.
     - Composer icons and splash heart follow the palette.

2. (Optional, after verification) Decide icon strategy
   - If you want the Home Screen icon to be Day-only (recommended), keep manifest pointing to Day icons.
   - If you want a Night-only build, swap manifest + apple-touch-icon to night files and reinstall.

---

## 4) Success Criteria
✅ Achieved in preview
- Two palettes exist (Day + Night).
- Auto-switch by time works (07:00/19:00 cutoffs).
- Background layers + composer icons + splash heart all re-theme.
- Night icon PNG set generated and stored.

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
  - Splash heart diagonal gradient uses theme tokens.
  - Parameterized icon-source and generated Day + Night PNG sets.
