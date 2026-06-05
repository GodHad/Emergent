// ---------------------------------------------------------------------------
// useStableViewportHeight — iOS-PWA-safe replacement for `100lvh` / `100vh`.
// ---------------------------------------------------------------------------
// THE PROBLEM (REPRODUCED IN PLAYWRIGHT AND VISUAL-VERIFIED)
//   On iOS Safari in PWA-standalone mode with
//   `interactive-widget=resizes-content` (our viewport meta tag), every
//   CSS viewport-height unit COLLAPSES when the on-screen keyboard
//   appears — `vh`, `dvh`, `lvh`, `svh`. The CSS spec says `lvh` is the
//   largest viewport and SHOULD be stable across keyboard show/hide;
//   iOS Safari simply does not implement it that way.
//
//   When `100lvh` collapses, the gradient layer (`.bg-stage__floor`,
//   sized `100vw x 100lvh`) gets squeezed into the visible strip above
//   the keyboard. The user sees:
//     • the green/blue `--bg-3` end of the gradient compressed right
//       under the composer pill ("green block behind the white bar"), and
//     • the html/body solid `--bg-3` background colour exposed wherever
//       the squeezed gradient no longer reaches.
//
//   ADDITIONAL FAILURE MODE (introduced when VerificationGate was added):
//   if the very FIRST measurement happens while the iOS keyboard is
//   already open (e.g. the gate's <input> auto-focused before <App />
//   mounted), `window.innerHeight` reports the keyboard-shrunk value
//   and pins `--app-stable-h` to that small value FOREVER until a
//   subsequent resize bumps it. In practice the keyboard-close `resize`
//   does fire, but during the brief transition the user sees the
//   pink `--bg-1` background-color fallback on `.bg-stage__floor`
//   exposed under the composer ("pink shelf at the bottom" bug).
//
// THE FIX
//   This hook installs a single CSS custom property on `<html>`:
//
//       --app-stable-h: <pixels>px
//
//   It is set to the LARGEST `window.innerHeight` value the page has
//   ever observed since the last orientation change. Because the
//   keyboard only ever SHRINKS `innerHeight`, the hook ignores those
//   smaller measurements and the value stays glued to the keyboard-DOWN
//   reading — i.e. the true full-screen height. Orientation change wipes
//   the cap and re-measures so portrait <-> landscape continues to work.
//
//   IMPORTANT: `maxSeen` is SEEDED with `screen.height` (when available)
//   so the very first publish is ALREADY at-or-above the physical screen
//   height even if the actual measurement is keyboard-shrunk. `screen.
//   height` is the device's TOTAL physical screen height (including
//   status bar, home indicator, etc.) — using it as a floor cannot
//   make the gradient too short; at worst it makes it slightly too
//   tall, which is harmless because the gradient image is no-repeat
//   and the bottom rows are anchored to the same colour as the floor's
//   fallback.
//
//   All gradient-sizing CSS now reads from this variable with `100lvh`
//   as the pre-JS / non-supporting-browser fallback:
//
//       background-size: 100vw var(--app-stable-h, 100lvh);
//       height: calc(var(--app-stable-h, 100lvh) + Npx);
//
// WHAT THIS DOES NOT TOUCH
//   Composer position, keyboard logic, `--kb-offset`, `--composer-bottom-pad`,
//   scroll-lock, day/night theme, sparkle canvases. The hook only changes
//   how tall the gradient image draws. Real users on real desktop / non-iOS
//   browsers never see any visible difference (their viewports don't
//   shrink for the keyboard anyway).
// ---------------------------------------------------------------------------
import { useEffect } from 'react';

const CSS_VAR = '--app-stable-h';

// Best-effort guess of the device's physical screen height for use as a
// floor on `maxSeen`. On iOS Safari, `window.screen.height` reflects the
// full physical screen height (it does NOT shrink with the keyboard the
// way `window.innerHeight` does), so it's a safe upper bound that lets
// the very first measurement publish a sensible value even if it
// happens while the keyboard is open.
//
// Falls back to `window.innerHeight` (current observed value) on
// platforms where `screen` is missing or returns 0.
function getScreenHeightFloor() {
  if (typeof window === 'undefined') return 0;
  const screenH =
    (window.screen && typeof window.screen.height === 'number' && window.screen.height) || 0;
  const innerH = typeof window.innerHeight === 'number' ? window.innerHeight : 0;
  return Math.max(screenH, innerH);
}

export function useStableViewportHeight() {
  useEffect(() => {
    if (typeof window === 'undefined') return undefined;

    // Seed with the physical screen height so the very first publish
    // can't get stuck at a keyboard-shrunk innerHeight. This is the
    // anti-regression for the VerificationGate scenario where the iOS
    // keyboard is already open before this hook ever runs (the gate's
    // input auto-focuses before App mounts).
    let maxSeen = getScreenHeightFloor();

    const apply = (px) => {
      document.documentElement.style.setProperty(CSS_VAR, `${px}px`);
    };

    // Publish the seed value immediately so the gradient renders at full
    // height from the very first frame even before any resize fires.
    if (maxSeen > 0) apply(maxSeen);

    const measure = () => {
      const h = window.innerHeight;
      if (h > maxSeen) {
        maxSeen = h;
        apply(h);
      }
    };

    const reset = () => {
      // Portrait <-> landscape changes the true full-screen height —
      // wipe the cap and re-measure once the rotation animation has
      // settled. 300 ms is comfortably longer than iOS's ~250 ms
      // rotation animation. Re-seed from screen.height so we keep the
      // floor invariant after rotation too.
      maxSeen = getScreenHeightFloor();
      if (maxSeen > 0) apply(maxSeen);
      window.setTimeout(measure, 300);
    };

    measure();
    window.addEventListener('resize', measure);
    window.addEventListener('orientationchange', reset);

    return () => {
      window.removeEventListener('resize', measure);
      window.removeEventListener('orientationchange', reset);
    };
  }, []);
}
