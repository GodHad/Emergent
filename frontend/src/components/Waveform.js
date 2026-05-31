import React from 'react';

// SVG waveform for an audio post. Width is proportional to duration (capped),
// height fixed. Rendered with neon rainbow gradient stroke.
export const Waveform = ({ duration = 0, maxWidth = 240, height = 22, className = '', dataTestId }) => {
  // Determine bars based on duration; clamp.
  const bars = Math.max(18, Math.min(72, Math.round(duration * 3)));
  const widthPx = Math.max(60, Math.min(maxWidth, 28 + duration * 18));

  // Deterministic pseudo-random heights based on bar index (so the same audio
  // doesn't shimmer between renders).
  const heights = React.useMemo(() => {
    const out = [];
    for (let i = 0; i < bars; i += 1) {
      // mix of sin curves for a pleasant shape
      const a = Math.abs(Math.sin(i * 0.35 + 1.1));
      const b = Math.abs(Math.sin(i * 0.92 + 0.3)) * 0.6;
      const c = Math.abs(Math.sin(i * 0.18 + 2.2)) * 0.3;
      out.push(0.3 + a * 0.55 + b * 0.2 + c * 0.15);
    }
    return out;
  }, [bars]);

  const gradId = React.useMemo(() => `wave-grad-${Math.random().toString(36).slice(2, 8)}`, []);
  const barW = widthPx / bars - 1;

  return (
    <svg
      width={widthPx}
      height={height}
      viewBox={`0 0 ${widthPx} ${height}`}
      className={`audio-post__wave ${className}`}
      data-testid={dataTestId}
      aria-hidden="true"
    >
      <defs>
        <linearGradient id={gradId} gradientTransform="rotate(0)">
          <stop offset="0%" stopColor="#FFD6E7" />
          <stop offset="22%" stopColor="#E7D7FF" />
          <stop offset="48%" stopColor="#CFE8FF" />
          <stop offset="72%" stopColor="#CFF7E8" />
          <stop offset="100%" stopColor="#FFE7C7" />
        </linearGradient>
      </defs>
      {heights.map((h, i) => {
        const x = i * (barW + 1) + 0.5;
        const barH = Math.max(2, h * height);
        const y = (height - barH) / 2;
        return (
          <rect
            key={i}
            x={x}
            y={y}
            width={Math.max(1.2, barW)}
            height={barH}
            rx={Math.min(1.5, barW / 2)}
            fill={`url(#${gradId})`}
            opacity={0.95}
          />
        );
      })}
    </svg>
  );
};
