import React, { useEffect, useState } from 'react';

// Splash screen — shown ONLY when the app is running in standalone PWA mode
// (i.e. the user tapped the icon from their home screen). In a normal
// browser it never renders. After 5 seconds it snaps off (no fade).
const SPLASH_DURATION_MS = 5000;

function isStandalonePWA() {
  if (typeof window === 'undefined') return false;
  // iOS Safari sets navigator.standalone when launched from home screen.
  if (window.navigator && window.navigator.standalone === true) return true;
  // Android Chrome (and desktop installed PWAs) match this media query.
  if (window.matchMedia && window.matchMedia('(display-mode: standalone)').matches) {
    return true;
  }
  return false;
}

export const SplashScreen = () => {
  // If we're not in PWA mode, don't render anything.
  const [visible, setVisible] = useState(() => isStandalonePWA());

  useEffect(() => {
    if (!visible) return undefined;
    const t = setTimeout(() => setVisible(false), SPLASH_DURATION_MS);
    return () => clearTimeout(t);
  }, [visible]);

  // One-time iOS PWA safe-area paint fix.
  //
  // iOS PWA standalone mode has a well-known WebKit bug: with
  // `viewport-fit=cover` set, the `env(safe-area-inset-bottom)` region
  // (the home-indicator strip at the very bottom of the screen) renders
  // as a SOLID WHITE STRIP on first paint, regardless of what the page
  // is supposed to be drawing there. It stays white until WebKit
  // receives a viewport-mutation signal — historically the easiest
  // trigger was a `window.scrollTo()` call, which forced the renderer
  // to re-evaluate the painted regions and the strip would never come
  // back for the rest of the session.
  //
  // PREVIOUS APPROACH (no longer works):
  //   The page used to add 80 px of body slack, call window.scrollTo(0, 1),
  //   then strip the slack. That worked because the document was
  //   scrollable. Once the document was locked non-scrollable
  //   (html / body `overflow: hidden` — needed to kill iOS rubber-band
  //   overscroll exposing the page background colour), window.scrollTo
  //   became a no-op and the white strip came back permanently.
  //
  // CURRENT APPROACH:
  //   Run the paint nudge AFTER the splash dismisses (i.e. when the
  //   black `position: fixed; inset: 0` splash overlay is gone and the
  //   user would otherwise see the bug). Two complementary triggers,
  //   both safe and cheap:
  //
  //     1. Toggle `.app-shell.scrollTop` by 1 px and back. `.app-shell`
  //        IS scrollable (it owns scroll for the entire app now), so
  //        WebKit sees a real scroll event and re-evaluates the paint
  //        regions — including the safe-area-inset-bottom strip.
  //
  //     2. Briefly mutate `.bg-stage`'s `transform` property
  //        (`translateZ(0)` → `translateZ(0.001px)` → back). This
  //        forces iOS Safari to recomposite the GPU layer that paints
  //        the gradient background — which is the layer we WANT painted
  //        into the safe area. Defence in depth in case the scroll
  //        trigger alone doesn't unstick the paint cache on a
  //        particular iOS version.
  //
  // The nudges run on the FIRST FRAME after the splash hides
  // (`requestAnimationFrame` inside a `useEffect` that fires on visible
  // → false). The user never perceives the 1 px scroll because the
  // chat-feed sits below the title and the title is fixed.
  useEffect(() => {
    if (visible) return undefined;
    if (typeof window === 'undefined') return undefined;
    // Wait one frame so that React has actually unmounted the splash
    // overlay and iOS Safari has committed the paint that exposes the
    // (currently white) safe-area zone — we want to nudge the renderer
    // AFTER the bug is visually present, otherwise the trigger may be
    // batched with the splash dismissal and not fire at all.
    const rafId = window.requestAnimationFrame(() => {
      try {
        const sc = document.querySelector('.app-shell');
        if (sc) {
          const original = sc.scrollTop;
          sc.scrollTop = original + 1;
          // Restore on the very next frame so the user can't perceive
          // the 1 px movement.
          window.requestAnimationFrame(() => {
            sc.scrollTop = original;
          });
        }
        const bg = document.querySelector('.bg-stage');
        if (bg) {
          const prevTransform = bg.style.transform;
          bg.style.transform = 'translateZ(0.001px)';
          window.requestAnimationFrame(() => {
            bg.style.transform = prevTransform || '';
          });
        }
      } catch (_e) {
        /* no-op — paint nudge is best-effort. */
      }
    });
    return () => {
      window.cancelAnimationFrame(rafId);
    };
  }, [visible]);

  if (!visible) return null;

  return (
    <div className="splash" role="presentation" data-testid="splash-screen">
      {/*
        Title sits at the top of the splash. Heart grows large beneath it,
        filling the space between the title and the credits block. Per user
        direction the heart is NOT vertically centered — it's positioned
        high so its top edge tucks just under the title, and it expands
        DOWN to roughly the previous heart-bottom position.
      */}
      <div className="splash__title" data-testid="splash-title">
        danya &amp; rachel
      </div>

      <svg
        className="splash__heart"
        viewBox="0 0 100 90"
        xmlns="http://www.w3.org/2000/svg"
        aria-hidden="true"
      >
        <defs>
          {/*
            Splash heart — restored to the original linear diagonal
            pink → purple → blue gradient against the splash's black
            backdrop. This is the "previous splash" the user explicitly
            asked to bring back.

            Colors are hardcoded (not theme tokens) so the splash always
            reads the same on every launch — it is an intentional branded
            moment, not a time-of-day surface.

            Direction: top-left (pink) → bottom-right (blue), traversing
            purple at the midpoint.
          */}
          <linearGradient id="splashHeartGradient" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%"   stopColor="#ff7fb8" />
            <stop offset="50%"  stopColor="#b695ff" />
            <stop offset="100%" stopColor="#7fbdff" />
          </linearGradient>
        </defs>
        {/* H5 — Apple-style iOS heart (smoother iOS curves, slight bump
            at the top dip, softer overall silhouette than the previous
            geometric one). Picked by the user in round 6. */}
        <path
          fill="url(#splashHeartGradient)"
          d="M50 88
             C 20 70, 4 52, 4 30
             C 4 14, 16 6, 28 6
             C 40 6, 48 14, 50 24
             C 52 14, 60 6, 72 6
             C 84 6, 96 14, 96 30
             C 96 52, 80 70, 50 88 Z"
        />
      </svg>

      <div className="splash__credits">
        <div className="splash__line">for danya</div>
        <div className="splash__line">designed entirely by me using emergent ai</div>
        <div className="splash__gap" />
        <div className="splash__line">для дани</div>
        <div className="splash__line">разработано мной полностью на emergent ai</div>
        <div className="splash__gap" />
        <div className="splash__line">2026</div>
      </div>
    </div>
  );
};
