// Reusable SVG icons rendered with a soft pastel pink → yellow → green
// gradient fill. Each icon accepts size + className props. The gradient
// is defined inline (with a per-icon unique id so multiple instances
// coexist).
import React from 'react';

// Default gradient — DRAMATICALLY SWAG mode (mic + audio wave).
//
// Six neon-saturated stops. The cycle used to be pink → yellow → mint →
// pink → yellow → mint, which put a SECOND pink hit at the 60 % mark.
// On a rotate(135) gradient that 60 % stop lands in the bottom-left
// corner of each icon — visible as a small pink smudge in the bottom
// corner of the microphone. Per user request, that second pink is now
// mint so the bottom-left reads as clean green. The remaining cycle is
// pink → yellow → mint → MINT → yellow → mint, which keeps the
// holographic Y2K feel (yellow still returns at 80 %) without the
// stray pink in the wrong spot.
const defaultStops = (
  <>
    <stop offset="0%"   stopColor="#FF66AC" />  {/* background-match pink */}
    <stop offset="20%"  stopColor="#FFE049" />  {/* neon yellow */}
    <stop offset="40%"  stopColor="#3FE2A5" />  {/* neon mint */}
    <stop offset="60%"  stopColor="#3FE2A5" />  {/* was pink — now mint, killing the bottom-left pink smudge */}
    <stop offset="80%"  stopColor="#FFE049" />  {/* loop back to yellow */}
    <stop offset="100%" stopColor="#3FE2A5" />  {/* loop back to mint */}
  </>
);

// Paperclip uses a SEPARATE simpler 3-stop gradient — pink → yellow →
// mint in equal-thirds (33/33/33) running TOP-DOWN per user request.
// Same colour family as the swag gradient (so the buttons still feel
// like a set) but a calmer single-pass distribution.
const paperclipStops = (
  <>
    <stop offset="0%"   stopColor="#FF66AC" />  {/* pink at top */}
    <stop offset="50%"  stopColor="#FFE049" />  {/* yellow in the middle */}
    <stop offset="100%" stopColor="#3FE2A5" />  {/* mint at the bottom */}
  </>
);

let _uid = 0;
function useUid(prefix) {
  // Generate a stable-ish id per render; React.useId would be cleaner but
  // we keep it simple.
  return React.useMemo(() => `${prefix}-${++_uid}-${Math.random().toString(36).slice(2, 7)}`, [prefix]);
}

export function PaperclipIcon({ size = 20, className = '' }) {
  const id = useUid('grad-clip');
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" className={className} aria-hidden="true">
      <defs>
        <linearGradient id={id} x1="0%" y1="0%" x2="0%" y2="100%">{paperclipStops}</linearGradient>
      </defs>
      <path
        fill="none"
        stroke={`url(#${id})`}
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
        d="M21.44 11.05 12.25 20.24a5.5 5.5 0 1 1-7.78-7.78l9.19-9.19a3.5 3.5 0 1 1 4.95 4.95L9.41 17.42a1.5 1.5 0 1 1-2.12-2.12l8.49-8.49"
      />
    </svg>
  );
}

export function MicIcon({ size = 20, className = '' }) {
  const id = useUid('grad-mic');
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" className={className} aria-hidden="true">
      <defs>
        <linearGradient id={id} gradientTransform="rotate(135)">{defaultStops}</linearGradient>
      </defs>
      <path fill={`url(#${id})`} d="M12 14a3 3 0 0 0 3-3V6a3 3 0 1 0-6 0v5a3 3 0 0 0 3 3Z" />
      <path
        fill="none"
        stroke={`url(#${id})`}
        strokeWidth="2"
        strokeLinecap="round"
        d="M19 11a7 7 0 0 1-14 0M12 18v3M8 21h8"
      />
    </svg>
  );
}

export function AudioWaveIcon({ size = 20, className = '' }) {
  const id = useUid('grad-wave');
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" className={className} aria-hidden="true">
      <defs>
        <linearGradient id={id} x1="0%" y1="0%" x2="100%" y2="100%">{defaultStops}</linearGradient>
      </defs>
      <g fill={`url(#${id})`}>
        <rect x="2" y="10" width="2.6" height="4" rx="1.3" />
        <rect x="6.5" y="7" width="2.6" height="10" rx="1.3" />
        <rect x="11" y="3" width="2.6" height="18" rx="1.3" />
        <rect x="15.5" y="6" width="2.6" height="12" rx="1.3" />
        <rect x="20" y="9" width="2.6" height="6" rx="1.3" />
      </g>
    </svg>
  );
}

export function PlayIcon({ size = 18, className = '' }) {
  const id = useUid('grad-play');
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" className={className} aria-hidden="true">
      <defs>
        <linearGradient id={id} gradientTransform="rotate(135)">{defaultStops}</linearGradient>
      </defs>
      <path fill={`url(#${id})`} d="M7 5v14l12-7z" />
    </svg>
  );
}

export function PauseIcon({ size = 18, className = '' }) {
  const id = useUid('grad-pause');
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" className={className} aria-hidden="true">
      <defs>
        <linearGradient id={id} gradientTransform="rotate(135)">{defaultStops}</linearGradient>
      </defs>
      <rect x="6" y="5" width="4" height="14" rx="1" fill={`url(#${id})`} />
      <rect x="14" y="5" width="4" height="14" rx="1" fill={`url(#${id})`} />
    </svg>
  );
}

export function CloseIcon({ size = 12, className = '' }) {
  const id = useUid('grad-close');
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" className={className} aria-hidden="true">
      <defs>
        <linearGradient id={id} gradientTransform="rotate(135)">{defaultStops}</linearGradient>
      </defs>
      <path
        fill="none"
        stroke={`url(#${id})`}
        strokeWidth="3"
        strokeLinecap="round"
        d="M6 6l12 12M18 6L6 18"
      />
    </svg>
  );
}
