import { COURIER_TYPES } from './models';

export function summarizeCouriers(couriers) {
  const byType = Object.fromEntries(
    COURIER_TYPES.map((type) => [type, { available: 0, total: 0 }]),
  );
  for (const courier of couriers) {
    byType[courier.type].total += 1;
    if (courier.available) byType[courier.type].available += 1;
  }
  const available = couriers.filter((c) => c.available).length;
  return { available, total: couriers.length, byType };
}

export function filterCouriers(couriers, { query = '', type = '' } = {}) {
  const needle = query.trim().toLowerCase();
  const digits = needle.replace(/\D/g, '');
  return couriers.filter(
    (c) =>
      (!type || c.type === type) &&
      (!needle ||
        c.fullName.toLowerCase().includes(needle) ||
        (digits !== '' && c.phone.replace(/\D/g, '').includes(digits))),
  );
}
