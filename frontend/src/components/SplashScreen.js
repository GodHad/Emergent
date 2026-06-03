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
  // iOS PWA standalone mode has a well-known bug where the area around
  // `env(safe-area-inset-bottom)` renders as a white strip on first paint
  // until the user (or the app) triggers a scroll — that ONE scroll forces
  // iOS to repaint the bottom safe-area region with the page's actual
  // background, and the white strip never comes back for the rest of the
  // session.
  //
  // We perform that scroll WHILE THE SPLASH IS COVERING THE SCREEN, so
  // the user never sees the white strip OR the scroll motion. The scroll
  // needs the body to be slightly taller than the viewport (no scroll
  // happens otherwise), so we temporarily add 80 px of body slack JUST
  // for the duration of the nudge, then strip it back off. After the
  // nudge the body is back to normal height — so the composer is never
  // dragged by iOS's auto-scroll-on-focus bug (that bug only fires when
  // body remains taller than viewport, which is what the previous
  // implementation accidentally left in place permanently).
  useEffect(() => {
    if (!visible || typeof window === 'undefined') return undefined;

    const prevMinHeight = document.body.style.minHeight;
    document.body.style.minHeight = 'calc(100vh + 80px)';

    let restored = false;
    const restore = () => {
      if (restored) return;
      restored = true;
      document.body.style.minHeight = prevMinHeight;
    };

    // Two-step scroll. The first scroll forces iOS to repaint the safe-area
    // region; the second scroll restores the user-visible scroll position
    // to zero so the rest of the app behaves normally.
    const t1 = setTimeout(() => {
      try {
        window.scrollTo(0, 60);
      } catch (_e) {
        /* no-op */
      }
    }, 200);
    const t2 = setTimeout(() => {
      try {
        window.scrollTo(0, 0);
      } catch (_e) {
        /* no-op */
      }
      // Strip the temporary slack immediately so the body is back to
      // viewport-height for the rest of the session.
      restore();
    }, 400);

    return () => {
      clearTimeout(t1);
      clearTimeout(t2);
      restore();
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
