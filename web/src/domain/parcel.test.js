import { canDeleteParcel, filterParcels, sortParcels, summarizeParcels } from './parcel';
import { makeParcel } from './fixtures';

const parcels = [
  makeParcel({ id: '20', address: 'вул. Сагайдачного, 4', weightKg: 3, priority: 'high' }),
  makeParcel({ id: '3', address: 'пр. Перемоги, 10', weightKg: 10, coordinate: null }),
  makeParcel({ id: '100', address: 'вул. Хрещатик, 22', weightKg: 1, status: 'delivered' }),
];

describe('summarizeParcels', () => {
  it('рахує кількість, пріоритетні, вагу й нерозпізнані', () => {
    expect(summarizeParcels(parcels)).toEqual({
      count: 3,
      highPriorityCount: 1,
      totalWeightKg: 14,
      unrecognizedCount: 1,
    });
  });
  it('для порожнього списку — нулі', () => {
    expect(summarizeParcels([])).toEqual({
      count: 0,
      highPriorityCount: 0,
      totalWeightKg: 0,
      unrecognizedCount: 0,
    });
  });
});

describe('filterParcels', () => {
  it('шукає за номером або адресою без урахування регістру', () => {
    expect(filterParcels(parcels, { query: 'ХРЕЩАТИК' }).map((p) => p.id)).toEqual(['100']);
    expect(filterParcels(parcels, { query: '20' }).map((p) => p.id)).toEqual(['20']);
  });
  it('фільтрує за пріоритетом, статусом і нерозпізнаними', () => {
    expect(filterParcels(parcels, { priority: 'high' })).toHaveLength(1);
    expect(filterParcels(parcels, { status: 'delivered' })).toHaveLength(1);
    expect(filterParcels(parcels, { onlyUnrecognized: true }).map((p) => p.id)).toEqual(['3']);
  });
});

describe('sortParcels', () => {
  it('сортує номери як числа й не змінює оригінал', () => {
    expect(sortParcels(parcels, 'id', 'asc').map((p) => p.id)).toEqual(['3', '20', '100']);
    expect(sortParcels(parcels, 'weightKg', 'desc').map((p) => p.id)).toEqual(['3', '20', '100']);
    expect(parcels[0].id).toBe('20');
  });
});

describe('canDeleteParcel', () => {
  it('дозволяє видаляти лише нові', () => {
    expect(canDeleteParcel(parcels[0])).toBe(true);
    expect(canDeleteParcel(parcels[2])).toBe(false);
  });
});
