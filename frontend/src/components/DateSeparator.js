import React from 'react';
import {
  formatSeparatorPittsburgh,
  formatSeparatorMoscow,
} from '@/lib/formatTimes';

// Thin horizontal rule + 🖤 + 2 location lines (date in each timezone),
// inserted between two consecutive posts when the date rolls over in
// either Pittsburgh or Moscow. The location whose date changed is shown
// on the top line; the other location follows underneath.
export const DateSeparator = ({ post, changedAt }) => {
  const date = new Date(post.created_at);
  const pgh = formatSeparatorPittsburgh(date);
  const msk = formatSeparatorMoscow(date);

  // For 'both' (both timezones changed at once), default to Moscow on top
  // since Moscow is ahead of Pittsburgh and crosses midnight first.
  const moscowFirst = changedAt === 'moscow' || changedAt === 'both';

  return (
    <li
      className="date-separator"
      role="presentation"
      data-testid="date-separator"
    >
      <hr className="date-separator__rule" />
      <div className="date-separator__heart" aria-hidden="true">🖤</div>
      <div className="date-separator__line">
        {moscowFirst ? msk : pgh}
      </div>
      <div className="date-separator__line">
        {moscowFirst ? pgh : msk}
      </div>
    </li>
  );
};
