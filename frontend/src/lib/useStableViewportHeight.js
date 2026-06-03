// ---------------------------------------------------------------------------
// useStableViewportHeight — iOS-PWA-safe replacement for `100lvh`.
// ---------------------------------------------------------------------------
// WHY
//   The CSS spec says `lvh` (largest viewport height) is the value of the
//   viewport's height assuming any retractable UI is RETRACTED — i.e. it
//   should be stable across keyboard show/hide. In practice iOS Safari in
//   PWA standalone mode with `interactive-widget=resizes-content` does
//   NOT keep `lvh` stable when the on-screen keyboard appears: it
//   evaluates `lvh` against the *current* (shrunk) layout viewport and
//   collapses it the same way `100vh` and `100dvh` already collapse.
//
//   That breaks any element whose size depends on `100lvh` while the
//   keyboard is up — most importantly the gradient-painting layers
//   (`.bg-stage__floor`, `body::before`, `.app-title::before`). When
//   they collapse, the gradient's `--bg-3` (green / blue) corner ends up
//   compressed right under the composer pill — exactly the "green/blue
//   block behind the text bubble" bug the user keeps reporting.
//
// WHAT
//   This hook installs a single CSS custom property on `<html>`:
//
//       --app-stable-h: <pixels>px
//
//   It is set to the LARGEST `window.innerHeight` value the page has
//   ever observed since the last orientation change. Because the
//   keyboard only ever SHRINKS `innerHeight`, the hook ignores those
//   changes and the value stays glued to the keyboard-DOWN measurement
//   — i.e. the true full-screen height. Orientation change resets the
//   max so portrait <-> landscape continues to work.
//
//   CSS rules use it as `var(--app-stable-h, 100lvh)` so we degrade to
//   `100lvh` (and ultimately `100vh`) on browsers / SSR contexts where
//   JavaScript hasn't run yet, but on iOS PWA we always end up with a
//   pixel value that doesn't move when the keyboard appears.
//
// WHAT WE DELIBERATELY DO NOT TOUCH
//   • Composer position / `--kb-offset` / `--composer-bottom-pad`.
//   • The `position: fixed` body scroll-lock during input focus.
//   • Any visualViewport listener — those still drive composer lift
//     above the keyboard; the gradient just no longer compresses
//     because its sizing source is decoupled from the layout viewport.
// ---------------------------------------------------------------------------
import { useEffect } from 'react';

const CSS_VAR = '--app-stable-h';

export function useStableViewportHeight() {
  useEffect(() => {
    if (typeof window === 'undefined') return undefined;

    let maxSeen = 0;

    const apply = (px) => {
      document.documentElement.style.setProperty(CSS_VAR, `${px}px`);
    };

    const measure = () => {
      // window.innerHeight on iOS PWA standalone reports the layout
      // viewport — keyboard-DOWN it's the full screen, keyboard-UP it
      // shrinks to the area above the keyboard. We want the FORMER.
      const h = window.innerHeight;
      if (h > maxSeen) {
        maxSeen = h;
        apply(h);
      }
    };

    const reset = () => {
      // Portrait <-> landscape changes the true full-screen height —
      // wipe the cap and re-measure once the rotation animation has
      // settled. 300ms is comfortably longer than the iOS rotation
      // animation (typically ~250ms).
      maxSeen = 0;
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
