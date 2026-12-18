import { validateCourier, validateCourierTypeParams, validateParcel } from './validation';
import { PARAMS } from './fixtures';

const valid = {
  address: 'вул. Хрещатик, 1',
  weightKg: 3,
  dimensionsCm: { length: 20, width: 20, height: 10 },
  priority: 'high',
};

describe('validateParcel', () => {
  it('приймає коректну посилку', () => {
    expect(validateParcel(valid, PARAMS)).toEqual({ errors: {}, warnings: [], isValid: true });
  });
  it('вимагає адресу', () => {
    expect(validateParcel({ ...valid, address: '  ' }).errors.address).toBeDefined();
  });
  it('перевіряє вагу: > 0 і ≤ 1000 (як на сервері), а не за ліміт типів кур’єрів', () => {
    expect(validateParcel({ ...valid, weightKg: 0 }).errors.weightKg).toBeDefined();
    expect(validateParcel({ ...valid, weightKg: 1000.1 }).errors.weightKg).toBeDefined();
    expect(validateParcel({ ...valid, weightKg: Number.NaN }).errors.weightKg).toBeDefined();
    expect(validateParcel({ ...valid, weightKg: 1000 }).isValid).toBe(true);
    expect(validateParcel({ ...valid, weightKg: 70 }).isValid).toBe(true);
  });
  it('габарит не більший за 1000 см', () => {
    const dimensionsCm = { length: 1000.5, width: 10, height: 10 };
    expect(validateParcel({ ...valid, dimensionsCm }).errors.length).toBeDefined();
    expect(
      validateParcel({ ...valid, dimensionsCm: { ...dimensionsCm, length: 1000 } }).isValid,
    ).toBe(true);
  });
  it('перевіряє кожен габарит окремо', () => {
    const { errors } = validateParcel({
      ...valid,
      dimensionsCm: { length: 0, width: 10, height: -1 },
    });
    expect(Object.keys(errors).sort()).toEqual(['height', 'length']);
  });
  it('перевіряє пріоритет', () => {
    expect(validateParcel({ ...valid, priority: 'urgent' }).errors.priority).toBeDefined();
  });
  it('попереджає, якщо посилка не підходить жодному типу', () => {
    const big = { ...valid, dimensionsCm: { length: 150, width: 40, height: 40 } };
    const result = validateParcel(big, PARAMS);
    expect(result.isValid).toBe(true);
    expect(result.warnings).toHaveLength(1);
  });
});

describe('validateCourierTypeParams', () => {
  it('приймає додатні значення', () => {
    expect(validateCourierTypeParams(PARAMS[0]).isValid).toBe(true);
  });
  it('відхиляє нуль і від’ємні, зокрема у габаритах', () => {
    const { errors } = validateCourierTypeParams({
      ...PARAMS[0],
      speedKmh: 0,
      maxParcelDimsCm: { length: 40, width: -1, height: 30 },
    });
    expect(Object.keys(errors).sort()).toEqual(['speedKmh', 'width']);
  });
});

describe('вартість у параметрах типу', () => {
  const base = PARAMS[0];
  it.each([0, 120, 150.5, 99.99, 1_000_000])('приймає %s', (value) => {
    expect(validateCourierTypeParams({ ...base, costPerCourier: value }).isValid).toBe(true);
    expect(validateCourierTypeParams({ ...base, costPerHour: value }).isValid).toBe(true);
  });
  it.each([-1, -0.01, 10.123, 1_000_000.01, Number.NaN, undefined])('відхиляє %s', (value) => {
    const { errors } = validateCourierTypeParams({
      ...base,
      costPerCourier: value,
      costPerHour: value,
    });
    expect(Object.keys(errors).sort()).toEqual(['costPerCourier', 'costPerHour']);
    expect(errors.costPerHour).toBe(
      'Введіть число від 0 до 1 000 000, не більше двох знаків після коми',
    );
  });
});

describe('validateCourier', () => {
  const courier = { fullName: 'Іваненко Іван', phone: '+380 50 123 45 67', type: 'bike' };
  it('приймає телефон з пробілами і без них', () => {
    expect(validateCourier(courier).isValid).toBe(true);
    expect(validateCourier({ ...courier, phone: '+380501234567' }).isValid).toBe(true);
  });
  it('відхиляє порожнє ім’я, короткий телефон і невідомий тип', () => {
    const { errors } = validateCourier({ fullName: ' ', phone: '+380 50 123', type: 'plane' });
    expect(Object.keys(errors).sort()).toEqual(['fullName', 'phone', 'type']);
  });
  it('відхиляє чужий код країни', () => {
    expect(validateCourier({ ...courier, phone: '+48 501 234 567' }).errors.phone).toBeDefined();
  });
});

describe('коефіцієнт звивистості', () => {
  const base = PARAMS[0];
  it.each([1, 1.25, 3])('приймає %s', (value) => {
    expect(validateCourierTypeParams({ ...base, detourFactor: value }).isValid).toBe(true);
  });
  it.each([0.99, 3.01, Number.NaN, undefined])('відхиляє %s', (value) => {
    const result = validateCourierTypeParams({ ...base, detourFactor: value });
    expect(result.errors.detourFactor).toBe('Коефіцієнт має бути від 1,0 до 3,0');
  });
});
