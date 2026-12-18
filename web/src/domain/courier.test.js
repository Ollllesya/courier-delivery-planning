import { filterCouriers, summarizeCouriers } from './courier';
import { makeCourier } from './fixtures';

const couriers = [
  makeCourier({ id: '1', type: 'car' }),
  makeCourier({ id: '2', type: 'car', available: false }),
  makeCourier({ id: '3', type: 'bike', fullName: 'Петренко Петро', phone: '+380671112233' }),
  makeCourier({ id: '4', type: 'walk' }),
];

describe('summarizeCouriers', () => {
  it('рахує «X з Y» загалом і по типах', () => {
    expect(summarizeCouriers(couriers)).toEqual({
      available: 3,
      total: 4,
      byType: {
        car: { available: 1, total: 2 },
        bike: { available: 1, total: 1 },
        walk: { available: 1, total: 1 },
      },
    });
  });
});

describe('filterCouriers', () => {
  it('фільтрує за типом, іменем і телефоном', () => {
    expect(filterCouriers(couriers, { type: 'car' })).toHaveLength(2);
    expect(filterCouriers(couriers, { query: 'петр' }).map((c) => c.id)).toEqual(['3']);
    expect(filterCouriers(couriers, { query: '067 111' }).map((c) => c.id)).toEqual(['3']);
  });
});
