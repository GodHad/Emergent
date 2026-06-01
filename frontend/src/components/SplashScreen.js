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

  if (!visible) return null;

  return (
    <div className="splash" role="presentation" data-testid="splash-screen">
      <div className="splash__stack">
        <svg
          className="splash__heart"
          viewBox="0 0 100 90"
          xmlns="http://www.w3.org/2000/svg"
          aria-hidden="true"
        >
          <defs>
            <linearGradient id="splashHeartGradient" x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%"  stopColor="#ff7fb8" />
              <stop offset="50%" stopColor="#b695ff" />
              <stop offset="100%" stopColor="#7fbdff" />
            </linearGradient>
          </defs>
          {/* Geometric heart (option #3) — sharper bottom point, modern
              minimal silhouette. Matches the home-screen app icon. */}
          <path
            fill="url(#splashHeartGradient)"
            d="M50 88
               L 8 46
               C -2 30, 6 8, 26 6
               C 38 5, 47 12, 50 24
               C 53 12, 62 5, 74 6
               C 94 8, 102 30, 92 46
               L 50 88 Z"
          />
        </svg>

        <div className="splash__title">danya &amp; rachel</div>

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
    </div>
  );
};
