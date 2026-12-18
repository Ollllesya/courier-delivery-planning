import { todayIso } from '@/shared/format/date';
import { getState, updateState } from './db';

const MIN_INTERVAL_MS = 20_000;
const MAX_INTERVAL_MS = 40_000;
const DELIVERED_SHARE = 0.9;
const FAILURE_REASONS = ['recipientAbsent', 'refused', 'addressNotFound', 'other'];

const FAILURE_COMMENTS = {
  recipientAbsent: 'Подзвонив двічі, не відповідає. Залишив повідомлення',
  refused: 'Отримувач відмовився: каже, що замовлення скасував. Просив повернути відправнику',
  addressNotFound: 'Будинку з таким номером на вулиці немає',
  other: 'Двері зачинені, ніхто не відповідає',
};

const pick = (items, random) => items[Math.floor(random() * items.length)];

function currentTripParcelIds(plan, parcelsById) {
  return plan.routes.flatMap((route) => {
    const trip = route.trips.find((t) =>
      t.stops.some((s) => parcelsById.get(s.parcelId)?.status === 'assigned'),
    );
    return trip
      ? trip.stops.map((s) => s.parcelId).filter((id) => parcelsById.get(id)?.status === 'assigned')
      : [];
  });
}

export function applyCourierUpdate(date, random = Math.random) {
  const plan = getState().plans[date];
  if (!plan) return null;
  const parcelsById = new Map(getState().parcels.map((p) => [p.id, p]));
  const candidates = currentTripParcelIds(plan, parcelsById);
  if (candidates.length === 0) return null;

  const id = pick(candidates, random);
  const isDelivered = random() < DELIVERED_SHARE;
  let updated = null;
  updateState((state) => {
    const parcel = state.parcels.find((p) => p.id === id);
    parcel.status = isDelivered ? 'delivered' : 'failed';
    if (!isDelivered) {
      parcel.failureReason = pick(FAILURE_REASONS, random);
      parcel.failureComment = FAILURE_COMMENTS[parcel.failureReason];
    }
    updated = { ...parcel };
  });
  return updated;
}

export function startCourierActivity() {
  let timer;
  const schedule = () => {
    const delay = MIN_INTERVAL_MS + Math.random() * (MAX_INTERVAL_MS - MIN_INTERVAL_MS);
    timer = setTimeout(() => {
      applyCourierUpdate(todayIso());
      schedule();
    }, delay);
  };
  schedule();
  return () => clearTimeout(timer);
}
