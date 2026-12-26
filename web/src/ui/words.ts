/** Without capitals and accents, for comparing what someone types. */
export function plain(text: string): string {
  return text.toLowerCase().normalize('NFD').replace(/\p{M}/gu, '');
}

/** The words of a search, or none. */
export function wordsOf(text: string): string[] {
  return plain(text).split(/\s+/).filter(Boolean);
}

/** A day like 2026-12-24 as 24 Dec. */
export function shortDay(day: string): string {
  return DAY.format(new Date(`${day}T12:00`));
}

/** And as 24 Dec 2026. */
export function longDay(day: string): string {
  return DAY_AND_YEAR.format(new Date(`${day}T12:00`));
}

const DAY = new Intl.DateTimeFormat('en-GB', { day: 'numeric', month: 'short' });
const DAY_AND_YEAR = new Intl.DateTimeFormat('en-GB', { day: 'numeric', month: 'short', year: 'numeric' });
