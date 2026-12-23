/**
 * "No new stories since Tuesday": a section says when no story has come in for any section in
 * days (#270). "You're caught up" alone looks the same on a quiet day as when NoNews has stopped
 * publishing, and one section can't tell: Decisions may be quiet while Good News isn't.
 */

const DAY_MS = 24 * 3600 * 1000;

/**
 * How long no section may have a new story before a section says so. A quiet day happens, and a
 * day whose spending limit is reached early publishes nothing more until the next one.
 */
export const QUIET_FOR_MS = 2 * DAY_MS;

/** Days before today, by the calendar, of a day given as its UTC midnight. */
function daysBefore(day: number, now: number): number {
  const n = new Date(now);
  return Math.round((Date.UTC(n.getFullYear(), n.getMonth(), n.getDate()) - day) / DAY_MS);
}

/**
 * The day of `iso` for "since …": its weekday in the last week ("Tuesday"), else its date
 * ("Dec 1", with the year if it isn't this year's). A time of exactly midnight UTC is a date-only
 * story's date (formatDate in lib/api.ts), so it names that day in every time zone, and so is a
 * plain date ("2026-12-08").
 */
export function sinceDay(iso: string, now: number): string {
  const d = new Date(iso);
  const dateOnly = d.getTime() % DAY_MS === 0;
  const timeZone = dateOnly ? 'UTC' : undefined;
  const day = dateOnly ? d.getTime() : Date.UTC(d.getFullYear(), d.getMonth(), d.getDate());
  if (daysBefore(day, now) < 7) {
    return d.toLocaleDateString(undefined, { weekday: 'long', timeZone });
  }
  const thisYear = new Date(day).getUTCFullYear() === new Date(now).getFullYear();
  const year = thisYear ? undefined : 'numeric';
  return d.toLocaleDateString(undefined, { month: 'short', day: 'numeric', year, timeZone });
}

/**
 * "No new stories since Tuesday." when the newest story in any section (`newest`, from the
 * server) is more than QUIET_FOR_MS before `now`, else null. Null too when the server didn't say.
 * `day` is the day to call it, when the server named one (#380).
 */
export function noNewStories(
  newest: string | null,
  now: number,
  day: string | null = null
): string | null {
  if (!newest) return null;
  const at = Date.parse(newest);
  if (Number.isNaN(at) || now - at <= QUIET_FOR_MS) return null;
  return `No new stories since ${sinceDay(day ?? newest, now)}.`;
}
