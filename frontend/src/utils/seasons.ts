// Hunting seasons are stored as month-day strings ("10-18" to "01-25"),
// so a season may wrap past New Year.

export type SeasonStatus =
  | { state: "open"; closesIn: number }
  | { state: "closed"; opensIn: number };

const DAY_MS = 24 * 60 * 60 * 1000;

function parseMonthDay(value: string) {
  const [month, day] = value.split("-").map(Number);
  return { month, day };
}

// Next date (today or later) that falls on the given month-day.
function nextOccurrence(value: string, today: Date) {
  const { month, day } = parseMonthDay(value);
  const start = new Date(today.getFullYear(), today.getMonth(), today.getDate());
  let date = new Date(start.getFullYear(), month - 1, day);
  if (date < start) date = new Date(start.getFullYear() + 1, month - 1, day);
  return Math.round((date.getTime() - start.getTime()) / DAY_MS);
}

function toNumber(value: string) {
  const { month, day } = parseMonthDay(value);
  return month * 100 + day;
}

export function seasonStatus(
  openMonthDay: string,
  closeMonthDay: string,
  today = new Date()
): SeasonStatus {
  const now = (today.getMonth() + 1) * 100 + today.getDate();
  const open = toNumber(openMonthDay);
  const close = toNumber(closeMonthDay);

  const isOpen =
    open <= close ? now >= open && now <= close : now >= open || now <= close;

  return isOpen
    ? { state: "open", closesIn: nextOccurrence(closeMonthDay, today) }
    : { state: "closed", opensIn: nextOccurrence(openMonthDay, today) };
}

// "10-11" -> "Oct 11"
export function formatMonthDay(value: string) {
  const { month, day } = parseMonthDay(value);
  if (!month || !day) return value;

  return new Date(Date.UTC(2000, month - 1, day)).toLocaleDateString(undefined, {
    month: "short",
    day: "numeric",
    timeZone: "UTC",
  });
}

export function describeStatus(status: SeasonStatus) {
  if (status.state === "open") {
    return status.closesIn === 0
      ? "Open · closes today"
      : `Open · closes in ${status.closesIn} ${status.closesIn === 1 ? "day" : "days"}`;
  }

  return status.opensIn === 0
    ? "Opens today"
    : `Closed · opens in ${status.opensIn} ${status.opensIn === 1 ? "day" : "days"}`;
}
