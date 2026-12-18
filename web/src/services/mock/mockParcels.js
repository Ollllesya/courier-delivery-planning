import { canDeleteParcel, canRescheduleParcel } from '@/domain/parcel';
import { validateParcel } from '@/domain/validation';
import { AppError } from '@/shared/lib/errors';
import { uk } from '@/shared/i18n/uk';
import { todayIso } from '@/shared/format/date';
import { getState, updateState } from './db';
import { geocode } from './geocode';
import { simulateRequest } from './mockNetwork';

const DEFAULT_CITY = 'Київ';

function findParcel(id) {
  const parcel = getState().parcels.find((p) => p.id === id);
  if (!parcel) throw new AppError('notFound', uk.errors.parcelNotFound);
  return parcel;
}

function assertValid(input) {
  const { isValid } = validateParcel(input);
  if (!isValid) throw new AppError('validation', uk.errors.invalidData);
}

export function insertParcel(input) {
  assertValid(input);
  const parcel = {
    id: String(getState().nextParcelNumber),
    date: input.date,
    address: input.address.trim(),
    city: DEFAULT_CITY,
    coordinate: geocode(input.address),
    weightKg: input.weightKg,
    dimensionsCm: { ...input.dimensionsCm },
    priority: input.priority,
    status: 'new',
  };
  updateState((state) => {
    state.parcels.push(parcel);
    state.nextParcelNumber += 1;
  });
  return parcel;
}

function removeFromPlan(state, date, parcelId) {
  const plan = state.plans[date];
  if (!plan) return;
  plan.unassigned = plan.unassigned.filter((item) => item.parcelId !== parcelId);
  for (const route of plan.routes) {
    for (const trip of route.trips) trip.stops = trip.stops.filter((s) => s.parcelId !== parcelId);
    route.trips = route.trips.filter((trip) => trip.stops.length > 0);
    route.trips.forEach((trip, tripIndex) => {
      trip.number = tripIndex + 1;
      trip.stops.forEach((stop, stopIndex) => {
        stop.order = stopIndex + 1;
      });
    });
  }
  plan.routes = plan.routes.filter((route) => route.trips.length > 0);
}

export const mockParcels = {
  listParcels: (date) => simulateRequest(() => getState().parcels.filter((p) => p.date === date)),

  createParcel: (input) => simulateRequest(() => insertParcel(input)),

  updateParcel: (id, patch) =>
    simulateRequest(() => {
      const current = findParcel(id);
      const next = { ...current, ...patch };
      assertValid(next);
      if (patch.address !== undefined && patch.address.trim() !== current.address) {
        next.address = patch.address.trim();
        next.coordinate = geocode(next.address);
      }
      updateState((state) => {
        state.parcels[state.parcels.findIndex((p) => p.id === id)] = next;
      });
      return next;
    }),

  deleteParcel: (id) =>
    simulateRequest(() => {
      if (!canDeleteParcel(findParcel(id)))
        throw new AppError('conflict', uk.errors.parcelNotDeletable);
      updateState((state) => {
        state.parcels = state.parcels.filter((p) => p.id !== id);
      });
    }),

  rescheduleParcel: (id, date) =>
    simulateRequest(() => {
      const parcel = findParcel(id);
      if (!canRescheduleParcel(parcel))
        throw new AppError('conflict', uk.errors.parcelNotReschedulable);
      if (date < todayIso()) throw new AppError('validation', uk.parcels.reschedule.pastDate);
      if (date === parcel.date) throw new AppError('validation', uk.parcels.reschedule.sameDate);
      const previousDate = parcel.date;
      updateState((state) => {
        const target = state.parcels.find((p) => p.id === id);
        target.date = date;
        target.status = 'new';
        delete target.failureReason;
        delete target.failureComment;
        removeFromPlan(state, previousDate, id);
      });
      return findParcel(id);
    }),
};
