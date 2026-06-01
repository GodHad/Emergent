// Time / date formatting helpers for two timezones:
//   • Pittsburgh  (America/New_York)
//   • Moscow      (Europe/Moscow)
//
// Two distinct output formats are used in the app:
//
//   1) Click-to-flip time card  (used inside bubbles on click):
//        "Pittsburgh: 7:25 PM (19:25)"
//        "Moscow:     2:25 AM (02:25)"
//      Uppercase AM/PM with a space.
//
//   2) Date-change separator   (inserted between posts when the day rolls
//      over in either tz):
//        "Pittsburgh: 5:02pm (17:02) Sun, May, 31, 2026"
//        "Moscow: 12:02 AM (00:02) Пн, Июн, 1, 2026"
//      Pittsburgh uses lowercase am/pm with no space.
//      Moscow uses uppercase AM/PM with a space.
//      Moscow date parts are written in 3-letter Russian abbreviations,
//      but the word "Moscow" itself stays in English (per spec).

const EN_DAYS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
const EN_MONTHS = [
  'Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
  'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec',
];

const RU_DAYS = ['Вс', 'Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб'];
const RU_MONTHS = [
  'Янв', 'Фев', 'Мар', 'Апр', 'Май', 'Июн',
  'Июл', 'Авг', 'Сен', 'Окт', 'Ноя', 'Дек',
];

const WEEKDAY_INDEX = {
  Sunday: 0, Monday: 1, Tuesday: 2, Wednesday: 3, Thursday: 4, Friday: 5, Saturday: 6,
};

function dateParts(date, tz) {
  const parts = new Intl.DateTimeFormat('en-US', {
    timeZone: tz,
    year: 'numeric',
    month: 'numeric',
    day: 'numeric',
    weekday: 'long',
    hour: 'numeric',
    minute: '2-digit',
    hour12: true,
  }).formatToParts(date);
  const get = (t) => parts.find((p) => p.type === t)?.value;
  return {
    year: Number(get('year')),
    month: Number(get('month')) - 1, // 0-indexed
    day: Number(get('day')),
    weekday: WEEKDAY_INDEX[get('weekday')] ?? 0,
  };
}

function timeStrings(date, tz) {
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

// ---------------------------------------------------------------------------
// Click-to-flip format (no date)
// ---------------------------------------------------------------------------

export function formatPittsburgh(date) {
  const { h12, h24 } = timeStrings(date, 'America/New_York');
  return `Pittsburgh: ${h12} (${h24})`;
}

export function formatMoscow(date) {
  const { h12, h24 } = timeStrings(date, 'Europe/Moscow');
  return `Moscow: ${h12} (${h24})`;
}

export function timeLinesForPost(post) {
  const date = new Date(post.created_at);
  const topLang = post.original_lang || post.audio?.language || 'en';
  const pgh = formatPittsburgh(date);
  const msk = formatMoscow(date);
  if (topLang === 'ru') return [msk, pgh];
  return [pgh, msk];
}

// ---------------------------------------------------------------------------
// Date-change separator format (with full date)
// ---------------------------------------------------------------------------

export function formatSeparatorPittsburgh(date) {
  // "Pittsburgh: 5:02pm (17:02) Sun, May, 31, 2026"
  const tz = 'America/New_York';
  const { h12, h24 } = timeStrings(date, tz);
  // Pittsburgh wants lowercase am/pm with no space.
  const h12lower = h12.replace(' ', '').toLowerCase();
  const { weekday, month, day, year } = dateParts(date, tz);
  return `Pittsburgh: ${h12lower} (${h24}) ${EN_DAYS[weekday]}, ${EN_MONTHS[month]}, ${day}, ${year}`;
}

export function formatSeparatorMoscow(date) {
  // "Moscow: 12:02 AM (00:02) Пн, Июн, 1, 2026"
  const tz = 'Europe/Moscow';
  const { h12, h24 } = timeStrings(date, tz);
  const { weekday, month, day, year } = dateParts(date, tz);
  return `Moscow: ${h12} (${h24}) ${RU_DAYS[weekday]}, ${RU_MONTHS[month]}, ${day}, ${year}`;
}

// ---------------------------------------------------------------------------
// Detect when the date changes between two posts (in either timezone).
// Returns:
//   • null            — no change
//   • 'pittsburgh'    — Pittsburgh date changed (Moscow stayed the same)
//   • 'moscow'        — Moscow date changed (Pittsburgh stayed the same)
//   • 'both'          — both timezones rolled over to a new date
// ---------------------------------------------------------------------------

function dateKey(date, tz) {
  return new Intl.DateTimeFormat('en-CA', {
    timeZone: tz,
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
  }).format(date);
}

export function whichDateChanged(prevPost, currPost) {
  const prev = new Date(prevPost.created_at);
  const curr = new Date(currPost.created_at);
  const pgh1 = dateKey(prev, 'America/New_York');
  const pgh2 = dateKey(curr, 'America/New_York');
  const msk1 = dateKey(prev, 'Europe/Moscow');
  const msk2 = dateKey(curr, 'Europe/Moscow');
  const pghChanged = pgh1 !== pgh2;
  const mskChanged = msk1 !== msk2;
  if (pghChanged && mskChanged) return 'both';
  if (mskChanged) return 'moscow';
  if (pghChanged) return 'pittsburgh';
  return null;
}
