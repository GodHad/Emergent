# plan.md

## 1) Objectives
- Deliver a link-only, no-login, chat-aesthetic posting platform titled **“dayna 🖤 rachel”**.
- Ensure **no end-to-end/2-way encryption features** (no messaging, no comments, no per-user secrets/keys; simple post+view).
- Prove the **core AI/media workflow** works before app build: EN↔RU translation + Whisper STT with **word-level timestamps** for synced playback.
- Ship an MVP with: text/image/video/audio posts, right/left alignment by local device_id, chronological feed (newest at bottom), neon glow for newest contiguous run.

## 2) Implementation Steps

### Phase 1 — Core POC (Isolation: must pass before app build)
**Goal:** validate external integrations + required response formats.

1. **Web search (targeted)**
   - Confirm latest OpenAI/Whisper API support for **word-level timestamps** and required parameters/response shape.
   - Confirm best practice for aligning displayed words to `audio.currentTime`.

2. **Create `/app/tests/test_core.py`**
   - Translation test: auto-detect input lang, produce the other lang (EN↔RU) via Emergent LLM.
   - Whisper STT test (dictation): audio → plain text.
   - Whisper STT test (audio posts): audio → **words[{word,start,end}]** (or closest supported granularity) + language.
   - Print/validate:
     - non-empty translations
     - timestamps monotonic increasing
     - coverage across the clip duration

3. **Test data**
   - Include 1 short EN and 1 short RU sample audio (small files committed or fetched) to verify multilingual behavior.

4. **Exit criteria (hard gate)**
   - Word-timestamp output is reliable enough to drive UI word-highlighting.
   - Translation returns deterministic EN/RU output with minimal formatting.

**User stories (Phase 1)**
1. As a developer, I can translate EN text to RU and get a usable result.
2. As a developer, I can translate RU text to EN and get a usable result.
3. As a developer, I can transcribe a short EN audio file into text.
4. As a developer, I can transcribe a short RU audio file into text.
5. As a developer, I can obtain word-level timestamps suitable for syncing to playback.

---

### Phase 2 — V1 App Development (MVP)
**Goal:** build the full app around the proven POC flows.

1. **Backend (FastAPI + MongoDB)**
   - Models: `Post` with `device_id`, `type`, `text`, `translation`, `attachments[]`, `audio{base64,mime,duration,words[],translation_words[]}`, `created_at`.
   - Endpoints:
     - `GET /api/posts` (oldest→newest)
     - `POST /api/posts` (create text/image/video/audio)
     - `POST /api/translate` (EN↔RU autodetect)
     - `POST /api/transcribe` (Whisper word timestamps + optional translate)
     - `POST /api/dictate` (Whisper text-only)
   - Constraints: base64 size limits + server-side validation (mime/type/duration).

2. **Frontend (React)**
   - Single-page layout:
     - Title: lowercase “dayna 🖤 rachel”, Verdana, 40pt, black.
     - Feed: chat bubbles Verdana 21pt, black text; bubbles white @ 50% opacity.
     - Divider: 25% opacity black line between original and translation.
     - Background: soft neon rainbow gradient.
     - Effects: black sparkle rain + black cursor with sparkle trail.
   - Posting bar (bottom, 50% translucent white):
     - Buttons left: 📎 (attach), 🎤 (dictate), 🎵 (audio post)
     - Right: send bubble with **🖤**
     - Attachment previews above composer prior to send.
   - Right/left alignment:
     - Generate silent `device_id` in `localStorage`.
     - Render posts from current `device_id` on right; others left.
   - Glow rule:
     - Compute newest contiguous run at end of feed with same `device_id`; apply neon gradient glow.

3. **Audio post UX**
   - Record via `MediaRecorder` → preview player.
   - On send: upload audio base64 → backend transcribe+translate → store words.
   - Playback: highlight/append words in sync with `audio.currentTime`; show translation line under it.

4. **1 round end-to-end testing (testing agent)**
   - Verify posting, viewing, alignment, translation, attachments, audio playback sync.

**User stories (Phase 2)**
1. As a visitor with the link, I can scroll a chronological feed where newest posts appear at the bottom.
2. As a poster, I can submit an English text post and immediately see the Russian translation under it.
3. As a poster, I can submit a Russian text post and immediately see the English translation under it.
4. As a poster, I can attach an image/video, preview it, and publish it in a chat bubble.
5. As a poster, I can record an audio post, preview it, publish it, and play it back with word-synced transcription + translation.
6. As a poster, I can dictate speech into the composer and get editable text.
7. As a viewer, I see my device’s posts on the right and other devices’ posts on the left.

---

### Phase 3 — Polish + Stability
1. **Design exactness pass**
   - Tune gradient, glow, bubble opacity, typography, spacing; ensure all text is black Verdana.
   - Ensure icons are neon-gradient on black buttons; send is 🖤 in a bubble.

2. **Performance + limits**
   - Enforce max attachment sizes; graceful UI errors.
   - Optimize sparkle/cursor effects for smoothness.

3. **Audio sync hardening**
   - Handle pause/seek/replay; keep transcript sync stable.
   - Fallback: if word timestamps missing, show full transcript.

4. **2nd end-to-end testing (testing agent)**
   - Regression test all core flows + edge cases.

**User stories (Phase 3)**
1. As a viewer, sparkle rain and cursor trail remain smooth while scrolling and posting.
2. As a viewer, the newest contiguous run glow is correct even after refresh.
3. As a viewer, audio transcription stays aligned when pausing and seeking.
4. As a poster, I get clear feedback when an attachment is too large.
5. As a visitor, the app remains usable and readable on common screen sizes.

## 3) Next Actions
1. Implement `/app/tests/test_core.py` and run until word-level timestamps + translation are confirmed.
2. If Whisper timestamps aren’t available as needed, decide on fallback granularity (segment-level) and update UI sync approach.
3. Build V1 backend + frontend in minimal passes; wire data flow end-to-end.
4. Run testing agent round 1; fix issues.

## 4) Success Criteria
- Phase 1: POC proves EN↔RU translation and Whisper STT with usable word timestamps.
- Phase 2: Users can post/view text, image, video, and audio posts; translations always shown; alignment and glow rules correct.
- Phase 3: Visual spec matches; effects are smooth; audio word-sync is reliable; tests pass with no major regressions.
