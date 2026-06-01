import React from 'react';
import {
  formatSeparatorPittsburgh,
  formatSeparatorMoscow,
} from '@/lib/formatTimes';

// Date separator. Shows three centered lines (🖤, primary location, other
// location), with a thin horizontal rule UNDER the text. Used:
//   • above the very first post in the feed (changedAt === 'first')
//   • between two posts whenever the date rolls over in either tz
export const DateSeparator = ({ post, changedAt }) => {
  const date = new Date(post.created_at);
  const pgh = formatSeparatorPittsburgh(date);
  const msk = formatSeparatorMoscow(date);

  // Which location is shown on the first text line?
  //   'moscow'       -> Moscow date changed                -> Moscow first
  //   'pittsburgh'   -> Pittsburgh date changed            -> Pittsburgh first
  //   'both'         -> both changed (Moscow leads)        -> Moscow first
  //   'first'        -> very first post in the feed        -> Moscow first
  const moscowFirst = changedAt !== 'pittsburgh';

  return (
    <li
      className="date-separator"
      role="presentation"
      data-testid="date-separator"
    >
      {changedAt !== 'first' && (
        <div className="date-separator__heart" aria-hidden="true">🖤</div>
      )}
      <div className="date-separator__line">
        {moscowFirst ? msk : pgh}
      </div>
      <div className="date-separator__line">
        {moscowFirst ? pgh : msk}
      </div>
      <hr className="date-separator__rule" />
    </li>
  );
};
