// -----------------------------------------------------------------------------
// Time-of-day theme controller
// -----------------------------------------------------------------------------
// We support two saved palettes:
//   DAY   — pink / yellow / green (default)
//   NIGHT — pink / purple / blue
//
// Switching is automatic based on the user's local clock:
//   07:00 – 20:59  => day
//   21:00 – 06:59  => night
//
// The theme is applied by setting `data-theme` on <html>. All theme-aware
// styling lives in `index.css` under `:root[data-theme="day"]` and
// `:root[data-theme="night"]` selectors, and re-themable SVG icons read
// `--c-icon-1/2/3` CSS variables for their gradient stops.
// -----------------------------------------------------------------------------
import { useEffect } from 'react';

export const DAY_START_HOUR = 7;    // inclusive  → 07:00 (7 am)
export const NIGHT_START_HOUR = 21; // inclusive  → 21:00 (9 pm)

// Bottom-of-gradient anchor colours for each theme — kept in sync with the
// `--bg-3-light` CSS variable in index.css. We mirror them here in JS so the
// `<meta name="theme-color">` can be set dynamically (iOS PWA standalone uses
// theme-color for its system chrome tinting, including the home-indicator
// zone and any pixel iOS clips out of `position: fixed` element paints).
const THEME_COLOR_BY_THEME = {
  day:   '#88E0B5',  // mint  — matches `--bg-3-light` under [data-theme="day"]
  night: '#9fd1ff',  // light blue — matches `--bg-3-light` under [data-theme="night"]
};

function setMetaThemeColor(theme) {
  if (typeof document === 'undefined') return;
  const colour = THEME_COLOR_BY_THEME[theme] || THEME_COLOR_BY_THEME.day;
  let tag = document.querySelector('meta[name="theme-color"]');
  if (!tag) {
    tag = document.createElement('meta');
    tag.setAttribute('name', 'theme-color');
    document.head.appendChild(tag);
  }
  if (tag.getAttribute('content') !== colour) {
    tag.setAttribute('content', colour);
  }
}

export function getThemeForDate(date = new Date()) {
  const h = date.getHours();
  return h >= DAY_START_HOUR && h < NIGHT_START_HOUR ? 'day' : 'night';
}

export function applyThemeNow() {
  if (typeof document === 'undefined') return 'day';
  const theme = getThemeForDate();
  if (document.documentElement.dataset.theme !== theme) {
    document.documentElement.dataset.theme = theme;
  }
  // Always re-assert the theme-color meta tag — cheap, and defends against
  // any code path that may have overwritten it.
  setMetaThemeColor(theme);
  return theme;
}

// Hook: keeps document.documentElement.dataset.theme in sync with local time.
// Re-evaluates every 60 seconds, and also when the tab becomes visible again
// (so a phone that's been asleep for hours flips immediately on wake).
export function useTimeOfDayTheme() {
  useEffect(() => {
    applyThemeNow();
    const intervalId = setInterval(applyThemeNow, 60_000);

    const onVisibility = () => {
      if (document.visibilityState === 'visible') applyThemeNow();
    };
    document.addEventListener('visibilitychange', onVisibility);

    return () => {
      clearInterval(intervalId);
      document.removeEventListener('visibilitychange', onVisibility);
    };
  }, []);
}
