import React from 'react';

// Dynamic 3-color background — yellow / pink / mint. Each color lives in
// a large, heavily-blurred radial blob that drifts slowly and independently.
// Because the blobs are bigger than the viewport and overlap heavily, the
// motion reads as a single living gradient rather than as 3 separate shapes.
export const BackgroundGradient = () => (
  <div className="bg-stage" aria-hidden="true" data-testid="background-gradient">
    <div className="bg-stage__floor" />
    <div className="bg-stage__blob bg-stage__blob--yellow" />
    <div className="bg-stage__blob bg-stage__blob--pink" />
    <div className="bg-stage__blob bg-stage__blob--mint" />
  </div>
);
