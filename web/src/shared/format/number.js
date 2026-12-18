const money = new Intl.NumberFormat('uk-UA', {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});
const tenths = new Intl.NumberFormat('uk-UA', {
  minimumFractionDigits: 1,
  maximumFractionDigits: 1,
});
const weight = new Intl.NumberFormat('uk-UA', {
  minimumFractionDigits: 1,
  maximumFractionDigits: 1,
});

const orDash = (format) => (value) =>
  value === null || value === undefined ? '—' : format.format(value);

export const formatMoney = orDash(money);
export const formatTenths = orDash(tenths);
export const formatCoefficient = orDash(weight);
