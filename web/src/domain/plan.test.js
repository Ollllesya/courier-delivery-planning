import { isPlanStale, summarizePlan } from './plan';
import { makeParcel } from './fixtures';

const plan = {
  id: 'p1',
  date: '2026-10-07',
  createdAt: '2026-10-07T08:12:00',
  depot: { name: 'СЦ', coordinate: { lat: 50.45, lng: 30.52 } },
  couriersUsed: { walk: 0, bike: 1, car: 1 },
  availableCount: 5,
  routes: [
    {
      courierId: 'a',
      finishTime: '16:30',
      trips: [
        {
          number: 1,
          start: '09:00',
          end: '12:00',
          stops: [
            { order: 1, parcelId: '1' },
            { order: 2, parcelId: '2' },
          ],
        },
      ],
    },
    {
      courierId: 'b',
      finishTime: '17:12',
      trips: [
        { number: 1, start: '09:00', end: '12:00', stops: [{ order: 1, parcelId: '3' }] },
        { number: 2, start: '13:00', end: '17:12', stops: [{ order: 1, parcelId: '4' }] },
      ],
    },
  ],
  unassigned: [{ parcelId: '5', reason: 'notEnoughCouriers' }],
  shortage: { walk: 0, bike: 2, car: 1 },
};
const parcels = [
  makeParcel({ id: '1', status: 'delivered' }),
  makeParcel({ id: '2', status: 'failed' }),
  makeParcel({ id: '3', status: 'assigned' }),
  makeParcel({ id: '4', status: 'assigned' }),
  makeParcel({ id: '5' }),
];

describe('summarizePlan', () => {
  it('рахує кур’єрів, посилки в плані та не включені', () => {
    const s = summarizePlan(plan, parcels);
    expect(s).toMatchObject({
      couriersUsedTotal: 2,
      availableCount: 5,
      parcelsInPlan: 4,
      parcelsTotal: 5,
      unassignedCount: 1,
      shortageTotal: 3,
    });
  });
  it('знаходить останнього кур’єра і кількість його рейсів', () => {
    expect(summarizePlan(plan, parcels)).toMatchObject({
      lastFinishTime: '17:12',
      lastCourierTripsCount: 2,
    });
  });
  it('рахує статуси доставки', () => {
    expect(summarizePlan(plan, parcels).statusCounts).toEqual({
      delivered: 1,
      failed: 1,
      inTransit: 2,
    });
  });
  it('передає вартість, середній час і коефіцієнти, а для старого плану — null', () => {
    const withMetrics = {
      ...plan,
      totalCost: 10580,
      avgDeliveryMinutes: 239.7,
      costWeight: 0.5,
      timeWeight: 0.5,
    };
    expect(summarizePlan(withMetrics, parcels)).toMatchObject({
      totalCost: 10580,
      avgDeliveryMinutes: 239.7,
      costWeight: 0.5,
      timeWeight: 0.5,
    });
    expect(summarizePlan(plan, parcels)).toMatchObject({
      totalCost: null,
      avgDeliveryMinutes: null,
    });
  });
  it('працює без shortage і маршрутів', () => {
    const s = summarizePlan({ ...plan, routes: [], shortage: null }, parcels);
    expect(s).toMatchObject({ lastFinishTime: null, shortageTotal: 0, parcelsInPlan: 0 });
  });
});

describe('isPlanStale', () => {
  it('не застарів, якщо посилки ті самі', () => {
    expect(isPlanStale(plan, parcels)).toBe(false);
  });
  it('застарів після додавання або видалення посилки', () => {
    expect(isPlanStale(plan, [...parcels, makeParcel({ id: '99' })])).toBe(true);
    expect(isPlanStale(plan, parcels.slice(1))).toBe(true);
  });
});
