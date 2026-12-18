import { compatibleTypes, fitsDimensions, isCompatible } from './compatibility';
import { makeParcel, PARAMS } from './fixtures';

const [walk, bike] = PARAMS;

describe('fitsDimensions', () => {
  it('враховує поворот посилки', () => {
    expect(fitsDimensions({ length: 30, width: 40, height: 30 }, walk.maxParcelDimsCm)).toBe(true);
    expect(fitsDimensions({ length: 30, width: 30, height: 40 }, walk.maxParcelDimsCm)).toBe(true);
  });
  it('відхиляє завелику посилку', () => {
    expect(fitsDimensions({ length: 41, width: 10, height: 10 }, walk.maxParcelDimsCm)).toBe(false);
    expect(fitsDimensions({ length: 40, width: 31, height: 31 }, walk.maxParcelDimsCm)).toBe(false);
  });
});

describe('isCompatible', () => {
  it('перевіряє вагу', () => {
    expect(isCompatible(makeParcel({ weightKg: 5 }), walk)).toBe(true);
    expect(isCompatible(makeParcel({ weightKg: 5.1 }), walk)).toBe(false);
    expect(isCompatible(makeParcel({ weightKg: 5.1 }), bike)).toBe(true);
  });
});

describe('compatibleTypes', () => {
  it('повертає всі підходящі типи', () => {
    expect(compatibleTypes(makeParcel(), PARAMS)).toEqual(['walk', 'bike', 'car']);
    expect(compatibleTypes(makeParcel({ weightKg: 20 }), PARAMS)).toEqual(['car']);
  });
  it('порожній список, якщо посилка 150×40×40 не підходить нікому', () => {
    const parcel = makeParcel({ dimensionsCm: { length: 150, width: 40, height: 40 } });
    expect(compatibleTypes(parcel, PARAMS)).toEqual([]);
  });
});
