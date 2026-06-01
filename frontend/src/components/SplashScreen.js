import React, { useEffect, useState } from 'react';

// Splash screen shown on first mount of the app — black background, big white
// title, gradient-filled heart, credits underneath. After 2 seconds it snaps
// off (no fade), revealing the chat feed beneath. Mobile-aware: all sizes use
// vmin so the layout always fits the viewport on any device.
const SPLASH_DURATION_MS = 2000;

export const SplashScreen = () => {
  const [visible, setVisible] = useState(true);

  useEffect(() => {
    const t = setTimeout(() => setVisible(false), SPLASH_DURATION_MS);
    return () => clearTimeout(t);
  }, []);

  if (!visible) return null;

  return (
    <div className="splash" role="presentation" data-testid="splash-screen">
      <div className="splash__title">Danya &amp; rachel</div>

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
        <path
          fill="url(#splashHeartGradient)"
          d="M50,82
             C50,82, 10,55, 10,28
             C10,15, 20,6,  30,6
             C40,6,  46,13, 50,22
             C54,13, 60,6,  70,6
             C80,6,  90,15, 90,28
             C90,55, 50,82, 50,82
             Z"
        />
      </svg>

      <div className="splash__credits">
        <div className="splash__line">for Danya</div>
        <div className="splash__line">designed entirely by me using emergent ai</div>
        <div className="splash__gap" />
        <div className="splash__line">для Дани</div>
        <div className="splash__line">разработано мной полностью на emergent ai</div>
        <div className="splash__gap" />
        <div className="splash__line">2026</div>
      </div>
    </div>
  );
};
