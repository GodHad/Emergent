// ---------------------------------------------------------------------------
// Lite (low-cost) rendering mode.
// ---------------------------------------------------------------------------
// PURPOSE
//   The app's default visual stack uses several expensive GPU effects:
//
//     • SparkleRainCanvas        (140 particles drawing bezier paths @60fps)
//     • CursorTrail              (separate canvas + DOM dot per pointermove)
//     • backdrop-filter: blur()  (chat bubbles, composer pill, tooltips)
//     • filter: blur()           (newest-run glow animation)
//
//   These look great on real GPUs, but in software-rendered headless
//   Chromium (Playwright / Puppeteer in our CI sandbox) they reliably
//   crash the renderer with `Target crashed during page load`. That has
//   been blocking automated end-to-end testing for many rounds.
//
// SOLUTION
//   `isLiteMode()` returns true when:
//     1. URL query param `?lite=1` (or `?lite=true`) is present, OR
//     2. The user agent string includes `HeadlessChrome` / `Playwright`
//        / `Puppeteer` (lets the testing agent run without any URL flag).
//
//   When lite mode is active, App.js skips rendering the two heavy
//   canvases and adds `html.lite-mode`. CSS rules under that selector
//   neutralise `backdrop-filter` and the glow blur (see index.css /
//   App.css "lite mode" sections).
//
//   This is INTENTIONALLY a runtime-only switch — no build flag, no
//   environment variable. A QA engineer / testing agent triggers it by
//   loading the app with `?lite=1` appended. Real users on real
//   browsers never get a different visual stack.
// ---------------------------------------------------------------------------
export function isLiteMode() {
  if (typeof window === 'undefined') return false;
  // 1) Explicit URL opt-in.
  try {
    const params = new URLSearchParams(window.location.search || '');
    const v = params.get('lite');
    if (v === '1' || v === 'true' || v === 'yes') return true;
  } catch (_e) {
    /* ignore URL parsing edge cases */
  }
  // 2) Headless / automation user agents.
  const ua = (window.navigator && window.navigator.userAgent) || '';
  if (/HeadlessChrome|Headless|Puppeteer|Playwright/i.test(ua)) return true;
  return false;
}
