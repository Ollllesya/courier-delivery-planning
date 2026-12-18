import { compatibleTypes } from '@/domain/compatibility';
import { SHIFT_MINUTES, WORK_DAY_START } from '@/shared/config';
import { minutesToTime, timeToMinutes } from '@/shared/format/time';
import { angleAround, haversineKm } from './geo';

const TYPE_ORDER = ['walk', 'bike', 'car'];
const LITERS_PER_CM3 = 1 / 1000;
const PRIORITY_WEIGHT = { medium: 1, high: 3 };
const DEFAULT_COST_WEIGHT = 0.5;

const volumeLiters = ({ length, width, height }) => length * width * height * LITERS_PER_CM3;

export function buildPlan({
  date,
  parcels,
  couriers,
  courierTypes,
  depot,
  now,
  costWeight = DEFAULT_COST_WEIGHT,
}) {
  const params = Object.fromEntries(courierTypes.map((t) => [t.type, t]));
  const travel = (type, a, b) =>
    (haversineKm(a, b) * params[type].detourFactor * 60) / params[type].speedKmh;
  const available = Object.fromEntries(
    TYPE_ORDER.map((type) => [
      type,
      couriers
        .filter((c) => c.type === type && c.available)
        .sort((a, b) => a.id.localeCompare(b.id)),
    ]),
  );

  const unassigned = [];
  const candidates = [];
  for (const parcel of parcels) {
    if (!parcel.coordinate) {
      unassigned.push({ parcelId: parcel.id, reason: 'addressNotRecognized' });
      continue;
    }
    const types = TYPE_ORDER.filter((t) => compatibleTypes(parcel, courierTypes).includes(t));
    if (types.length === 0) {
      unassigned.push({ parcelId: parcel.id, reason: 'tooBigForAnyType' });
      continue;
    }
    const reachable = types.filter(
      (t) => travel(t, depot.coordinate, parcel.coordinate) <= params[t].maxLegMinutes,
    );
    if (reachable.length === 0) {
      unassigned.push({ parcelId: parcel.id, reason: 'unreachable' });
      continue;
    }
    candidates.push({ parcel, reachable, angle: angleAround(depot.coordinate, parcel.coordinate) });
  }

  candidates.sort(
    (a, b) =>
      Number(b.parcel.priority === 'high') - Number(a.parcel.priority === 'high') ||
      a.angle - b.angle ||
      a.parcel.id.localeCompare(b.parcel.id),
  );
  const rank = new Map(candidates.map((c, index) => [c.parcel.id, index]));

  function buildTrips(pool, type) {
    const p = params[type];
    const trips = [];
    const durationOf = (items) => {
      let minutes = p.loadMinutes;
      let previous = depot.coordinate;
      for (const item of items) {
        minutes += travel(type, previous, item.parcel.coordinate) + p.serviceMinutes;
        previous = item.parcel.coordinate;
      }
      return Math.ceil(minutes + travel(type, previous, depot.coordinate));
    };
    let current = [];
    for (const candidate of pool) {
      const next = [...current, candidate];
      const previous = current.length
        ? current[current.length - 1].parcel.coordinate
        : depot.coordinate;
      const fits =
        next.reduce((sum, c) => sum + c.parcel.weightKg, 0) <= p.tripMaxWeightKg &&
        next.reduce((sum, c) => sum + volumeLiters(c.parcel.dimensionsCm), 0) <= p.tripMaxVolumeL &&
        travel(type, previous, candidate.parcel.coordinate) <= p.maxLegMinutes &&
        durationOf(next) <= SHIFT_MINUTES;
      if (fits || current.length === 0) {
        current = next;
      } else {
        trips.push({ items: current, duration: durationOf(current), index: trips.length });
        current = [candidate];
      }
    }
    if (current.length)
      trips.push({ items: current, duration: durationOf(current), index: trips.length });
    return trips;
  }

  function allocate(trips, maxShifts) {
    const shifts = [];
    const leftover = [];
    for (const trip of [...trips].sort((a, b) => b.duration - a.duration || a.index - b.index)) {
      let shift = shifts.find((s) => s.used + trip.duration <= SHIFT_MINUTES);
      if (!shift && shifts.length < maxShifts) {
        shift = { trips: [], used: 0 };
        shifts.push(shift);
      }
      if (shift) {
        shift.trips.push(trip);
        shift.used += trip.duration;
      } else {
        leftover.push(trip);
      }
    }
    return { shifts, leftover };
  }

  const pools = { walk: [], bike: [], car: [] };
  candidates.forEach((c) => pools[c.reachable[0]].push(c));

  const routes = [];
  let totalCost = 0;
  let weightedArrivals = 0;
  let weights = 0;
  const couriersUsed = { walk: 0, bike: 0, car: 0 };
  const stranded = [];
  TYPE_ORDER.forEach((type, typeIndex) => {
    const pool = pools[type].sort((a, b) => rank.get(a.parcel.id) - rank.get(b.parcel.id));
    const { shifts, leftover } = allocate(buildTrips(pool, type), available[type].length);
    couriersUsed[type] = shifts.length;
    shifts.forEach((shift, shiftIndex) => {
      const shiftStart = timeToMinutes(WORK_DAY_START);
      let clock = shiftStart;
      const trips = shift.trips
        .sort((a, b) => a.index - b.index)
        .map((trip, tripIndex) => {
          const start = clock;
          let arrival = start + params[type].loadMinutes;
          let previous = depot.coordinate;
          for (const item of trip.items) {
            arrival += travel(type, previous, item.parcel.coordinate);
            const weight = PRIORITY_WEIGHT[item.parcel.priority] ?? 1;
            weightedArrivals += weight * (arrival - shiftStart);
            weights += weight;
            arrival += params[type].serviceMinutes;
            previous = item.parcel.coordinate;
          }
          clock += trip.duration;
          return {
            number: tripIndex + 1,
            start: minutesToTime(start),
            end: minutesToTime(clock),
            stops: trip.items.map((item, order) => ({
              order: order + 1,
              parcelId: item.parcel.id,
            })),
          };
        });
      totalCost +=
        params[type].costPerCourier + (params[type].costPerHour * (clock - shiftStart)) / 60;
      routes.push({
        courierId: available[type][shiftIndex].id,
        finishTime: minutesToTime(clock),
        trips,
      });
    });
    for (const item of leftover.flatMap((trip) => trip.items)) {
      const nextType = item.reachable.find((t) => TYPE_ORDER.indexOf(t) > typeIndex);
      if (nextType) pools[nextType].push(item);
      else stranded.push(item);
    }
  });

  for (const item of stranded)
    unassigned.push({ parcelId: item.parcel.id, reason: 'notEnoughCouriers' });

  const shortage = { walk: 0, bike: 0, car: 0 };
  for (const type of TYPE_ORDER) {
    const group = stranded
      .filter((c) => c.reachable[0] === type)
      .sort((a, b) => rank.get(a.parcel.id) - rank.get(b.parcel.id));
    shortage[type] = allocate(buildTrips(group, type), Infinity).shifts.length;
  }

  return {
    id: `plan-${date}`,
    date,
    createdAt: now.toISOString(),
    depot,
    couriersUsed,
    availableCount: TYPE_ORDER.reduce((sum, type) => sum + available[type].length, 0),
    totalTripMinutes: routes.reduce(
      (sum, route) =>
        sum +
        route.trips.reduce(
          (acc, trip) => acc + timeToMinutes(trip.end) - timeToMinutes(trip.start),
          0,
        ),
      0,
    ),
    costWeight,
    timeWeight: Math.round((1 - costWeight) * 10) / 10,
    totalCost: Math.round(totalCost * 100) / 100,
    avgDeliveryMinutes: weights ? Math.round((weightedArrivals / weights) * 10) / 10 : 0,
    routes: routes.sort((a, b) => a.courierId.localeCompare(b.courierId)),
    unassigned,
    shortage: Object.values(shortage).some((count) => count > 0) ? shortage : null,
  };
}
