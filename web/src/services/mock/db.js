import parcelsSeed from './seed/parcels.json';
import couriersSeed from './seed/couriers.json';
import courierTypesSeed from './seed/courierTypes.json';
import depotSeed from './seed/depot.json';
import { todayIso } from '@/shared/format/date';
import { MOCK_DEPOT_CONFIGURED } from '@/shared/config';

const STORAGE_KEY = 'marshrut-mock-db-v2';

const clone = (value) => JSON.parse(JSON.stringify(value));

const withoutAvailability = (courier) => {
  const copy = { ...courier };
  delete copy.availableToday;
  return copy;
};

function createSeedState() {
  const date = todayIso();
  const parcels = clone(parcelsSeed).map((parcel) => ({ ...parcel, date }));
  const seedCouriers = clone(couriersSeed);
  return {
    demoDate: date,
    parcels,
    couriers: seedCouriers.map((c) => withoutAvailability({ ...c, accountStatus: 'active' })),
    availability: { [date]: seedCouriers.filter((c) => c.availableToday).map((c) => c.id) },
    courierTypes: clone(courierTypesSeed),
    depot: MOCK_DEPOT_CONFIGURED ? clone(depotSeed) : null,
    plans: {},
    nextParcelNumber: Math.max(...parcels.map((p) => Number(p.id))) + 1,
    nextCourierNumber: couriersSeed.length + 1,
  };
}

function readStorage() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

function withCostDefaults(stored) {
  if (!stored) return stored;
  if (!stored.availability) {
    stored.availability = {
      [stored.demoDate ?? todayIso()]: stored.couriers
        .filter((c) => c.availableToday)
        .map((c) => c.id),
    };
    stored.couriers = stored.couriers.map(withoutAvailability);
  }
  if (MOCK_DEPOT_CONFIGURED && stored.depot && !stored.depot.address)
    stored.depot.address = depotSeed.address;
  stored.courierTypes = stored.courierTypes.map((type) => {
    const seed = courierTypesSeed.find((t) => t.type === type.type);
    return {
      costPerCourier: seed?.costPerCourier ?? 0,
      costPerHour: seed?.costPerHour ?? 0,
      ...type,
    };
  });
  return stored;
}

let state = withCostDefaults(readStorage()) ?? createSeedState();

function persist() {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
  } catch {
  }
}

export const getState = () => state;

export function updateState(updater) {
  updater(state);
  persist();
}

export function resetState() {
  state = createSeedState();
  persist();
}
