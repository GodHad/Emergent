import React from 'react';

// Five large, blurred neon blobs that drift slowly across the screen,
// creating an aurora-like "dynamic gradient" effect on top of the base
// background. Disabled (kept stationary) when the user prefers reduced
// motion — see App.css.
export const AnimatedGradient = () => (
  <div className="anim-gradient" aria-hidden="true" data-testid="animated-gradient">
    <span className="anim-gradient__blob anim-gradient__blob--1" />
    <span className="anim-gradient__blob anim-gradient__blob--2" />
    <span className="anim-gradient__blob anim-gradient__blob--3" />
    <span className="anim-gradient__blob anim-gradient__blob--4" />
    <span className="anim-gradient__blob anim-gradient__blob--5" />
  </div>
);
