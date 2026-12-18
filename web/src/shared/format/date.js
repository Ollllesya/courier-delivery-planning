const parse = (iso) => new Date(`${iso}T00:00:00`);

export const formatDateLong = (iso) =>
  new Intl.DateTimeFormat('uk-UA', { weekday: 'long', day: 'numeric', month: 'long' }).format(
    parse(iso),
  );

export const formatWeekdayDayMonth = (iso) =>
  new Intl.DateTimeFormat('uk-UA', { weekday: 'short', day: 'numeric', month: 'long' }).format(
    parse(iso),
  );

export const formatDayMonth = (iso) =>
  new Intl.DateTimeFormat('uk-UA', { day: 'numeric', month: 'long' }).format(parse(iso));

const KYIV_TIME_ZONE = 'Europe/Kyiv';
const kyivDateFormat = new Intl.DateTimeFormat('en-CA', {
  timeZone: KYIV_TIME_ZONE,
  year: 'numeric',
  month: '2-digit',
  day: '2-digit',
});

export const todayIso = () => kyivDateFormat.format(new Date());

export function addDaysIso(iso, days) {
  const date = new Date(`${iso}T00:00:00Z`);
  date.setUTCDate(date.getUTCDate() + days);
  return date.toISOString().slice(0, 10);
}
