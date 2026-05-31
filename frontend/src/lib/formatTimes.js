// Format a Date in Pittsburgh (America/New_York) and Moscow (Europe/Moscow)
// time zones as "Pittsburgh: 2:34 PM (14:34)" and "Moscow: 9:34 PM (21:34)".
// Both lines show 12-hour AM/PM followed by 24-hour military time in parens,
// matching the format the user specified.

function formatWithTz(date, tz) {
  const h12 = new Intl.DateTimeFormat('en-US', {
    timeZone: tz,
    hour: 'numeric',
    minute: '2-digit',
    hour12: true,
  }).format(date);
  const h24 = new Intl.DateTimeFormat('en-GB', {
    timeZone: tz,
    hour: '2-digit',
    minute: '2-digit',
    hour12: false,
  }).format(date);
  return { h12, h24 };
}

export function formatPittsburgh(date) {
  const { h12, h24 } = formatWithTz(date, 'America/New_York');
  return `Pittsburgh: ${h12} (${h24})`;
}

export function formatMoscow(date) {
  const { h12, h24 } = formatWithTz(date, 'Europe/Moscow');
  return `Moscow: ${h12} (${h24})`;
}

// Returns the two formatted lines in the order that matches the post's
// language layout: if Russian is on top -> Moscow first; else Pittsburgh first.
export function timeLinesForPost(post) {
  const date = new Date(post.created_at);
  // Pick the "top" language: prefer text post's original_lang, else audio's.
  const topLang = post.original_lang || post.audio?.language || 'en';
  const pgh = formatPittsburgh(date);
  const msk = formatMoscow(date);
  if (topLang === 'ru') {
    return [msk, pgh];
  }
  return [pgh, msk];
}
