import { describe, expect, it } from 'vitest';
import { isCompatible } from '@/domain/compatibility';
import { timeToMinutes } from '@/shared/format/time';
import { haversineKm } from './geo';
import { buildPlan } from './mockPlanner';
import couriersSeed from './seed/couriers.json';
import courierTypes from './seed/courierTypes.json';
import depot from './seed/depot.json';
import parcelsSeed from './seed/parcels.json';

const NOW = new Date('2026-10-07T08:12:00');
const parcels = parcelsSeed.map((p) => ({ ...p, date: '2026-10-07' }));
const run = (overrides = {}) =>
  buildPlan({
    date: '2026-10-07',
    parcels,
    couriers: couriersSeed,
    courierTypes,
    depot,
    now: NOW,
    ...overrides,
  });

const plannedIds = (plan) =>
  plan.routes.flatMap((r) => r.trips.flatMap((t) => t.stops.map((s) => s.parcelId)));
const reasonOf = (plan, id) => plan.unassigned.find((u) => u.parcelId === id)?.reason;

describe('mockPlanner', () => {
  it('кожна посилка потрапляє в план або в unassigned рівно один раз', () => {
    const plan = run();
    const all = [...plannedIds(plan), ...plan.unassigned.map((u) => u.parcelId)];
    expect(all).toHaveLength(parcels.length);
    expect(new Set(all).size).toBe(parcels.length);
  });

  it('посилки без координат і завеликі йдуть у unassigned з причиною', () => {
    const plan = run();
    const unrecognized = parcels.filter((p) => !p.coordinate);
    expect(unrecognized).toHaveLength(2);
    unrecognized.forEach((p) => expect(reasonOf(plan, p.id)).toBe('addressNotRecognized'));
    const tooBig = parcels.find((p) => p.dimensionsCm.length === 150);
    expect(reasonOf(plan, tooBig.id)).toBe('tooBigForAnyType');
  });

  it('за достатньої кількості кур’єрів нестачі немає', () => {
    const plan = run();
    expect(plan.shortage).toBeNull();
    expect(plan.unassigned).toHaveLength(3);
  });

  it('жодна зміна не перевищує 540 хв (до 18:00) і не починається раніше 9:00', () => {
    const plan = run();
    for (const route of plan.routes) {
      expect(timeToMinutes(route.finishTime)).toBeLessThanOrEqual(18 * 60);
      expect(timeToMinutes(route.trips[0].start)).toBe(9 * 60);
      route.trips.forEach((trip, i) => {
        expect(trip.number).toBe(i + 1);
        if (i > 0) expect(trip.start).toBe(route.trips[i - 1].end);
      });
    }
  });

  it('використовує лише доступних кур’єрів, не більше однієї зміни на кур’єра', () => {
    const plan = run();
    const ids = plan.routes.map((r) => r.courierId);
    expect(new Set(ids).size).toBe(ids.length);
    ids.forEach((id) => expect(couriersSeed.find((c) => c.id === id).available).toBe(true));
    const used = plan.couriersUsed;
    expect(used.walk + used.bike + used.car).toBe(ids.length);
  });

  it('посилки призначені кур’єрам сумісного типу', () => {
    const plan = run();
    for (const route of plan.routes) {
      const type = couriersSeed.find((c) => c.id === route.courierId).type;
      const params = courierTypes.find((t) => t.type === type);
      route.trips
        .flatMap((t) => t.stops)
        .forEach((stop) =>
          expect(
            isCompatible(
              parcels.find((p) => p.id === stop.parcelId),
              params,
            ),
          ).toBe(true),
        );
    }
  });

  it('детермінований: однакові дані → однаковий план', () => {
    expect(run()).toEqual(run());
  });

  it('за нестачі кур’єрів заповнює shortage і причину notEnoughCouriers', () => {
    const fewCouriers = couriersSeed.map((c) => ({
      ...c,
      available: c.id === 'c01' || c.id === 'c13',
    }));
    const plan = run({ couriers: fewCouriers });
    expect(plan.shortage).not.toBeNull();
    expect(Object.values(plan.shortage).reduce((a, b) => a + b, 0)).toBeGreaterThan(0);
    expect(plan.unassigned.filter((u) => u.reason === 'notEnoughCouriers').length).toBeGreaterThan(
      0,
    );
    expect(plan.availableCount).toBe(2);
  });

  it('без доступних кур’єрів усі розпізнані посилки не ввійшли в план', () => {
    const plan = run({ couriers: couriersSeed.map((c) => ({ ...c, available: false })) });
    expect(plan.routes).toHaveLength(0);
    expect(plan.unassigned).toHaveLength(parcels.length);
    expect(plan.shortage).not.toBeNull();
  });
});

describe('показники плану в моку', () => {
  it('вартість і середній час рахуються за формулами сервера на одній посилці', () => {
    const parcel = parcels
      .filter((p) => p.coordinate && p.dimensionsCm.length <= 40 && p.weightKg <= 5)
      .sort(
        (a, b) =>
          haversineKm(depot.coordinate, a.coordinate) - haversineKm(depot.coordinate, b.coordinate),
      )[0];
    const walker = couriersSeed.find((c) => c.type === 'walk');
    const plan = run({
      parcels: [{ ...parcel, priority: 'high' }],
      couriers: [{ ...walker, available: true }],
    });
    const walk = courierTypes.find((t) => t.type === 'walk');
    const leg =
      (haversineKm(depot.coordinate, parcel.coordinate) * walk.detourFactor * 60) / walk.speedKmh;
    const hours = Math.ceil(walk.loadMinutes + leg + walk.serviceMinutes + leg);
    expect(plan.routes).toHaveLength(1);
    expect(plan.totalCost).toBeCloseTo(Math.round((200 + (120 * hours) / 60) * 100) / 100, 2);
    expect(plan.avgDeliveryMinutes).toBeCloseTo(Math.round((walk.loadMinutes + leg) * 10) / 10, 1);
    expect([plan.costWeight, plan.timeWeight]).toEqual([0.5, 0.5]);
  });

  it('на демо-даних вартість і середній час додатні', () => {
    const plan = run();
    expect(plan.totalCost).toBeGreaterThan(0);
    expect(plan.avgDeliveryMinutes).toBeGreaterThan(0);
  });
});
