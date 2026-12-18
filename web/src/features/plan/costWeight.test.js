import { afterEach, describe, expect, it, vi } from 'vitest';
import {
  COST_WEIGHT_STORAGE_KEY,
  DEFAULT_COST_WEIGHT,
  loadCostWeight,
  normalizeCostWeight,
  saveCostWeight,
} from './costWeight';

afterEach(() => {
  vi.restoreAllMocks();
  localStorage.clear();
});

describe('normalizeCostWeight', () => {
  it.each([
    ['0.3', 0.3],
    [0.7000000000000001, 0.7],
    [0, 0],
    ['1', 1],
    [1.4, 1],
    [-0.5, 0],
    [0.26, 0.3],
  ])('%s → %s', (input, expected) => {
    expect(normalizeCostWeight(input)).toBe(expected);
  });
  it.each([null, undefined, '', 'abc', Number.NaN])('%s → значення за замовчуванням', (input) => {
    expect(normalizeCostWeight(input)).toBe(DEFAULT_COST_WEIGHT);
  });
});

describe('збереження в localStorage', () => {
  it('зберігає і читає останнє значення', () => {
    saveCostWeight(0.8);
    expect(localStorage.getItem(COST_WEIGHT_STORAGE_KEY)).toBe('0.8');
    expect(loadCostWeight()).toBe(0.8);
  });
  it('порожнє сховище дає 0,5', () => {
    expect(loadCostWeight()).toBe(0.5);
  });
  it('пошкоджене значення дає 0,5', () => {
    localStorage.setItem(COST_WEIGHT_STORAGE_KEY, 'щось');
    expect(loadCostWeight()).toBe(0.5);
  });
  it('помилки сховища не пробиваються назовні', () => {
    vi.spyOn(Storage.prototype, 'getItem').mockImplementation(() => {
      throw new Error('заборонено');
    });
    vi.spyOn(Storage.prototype, 'setItem').mockImplementation(() => {
      throw new Error('переповнено');
    });
    expect(loadCostWeight()).toBe(0.5);
    expect(() => saveCostWeight(0.4)).not.toThrow();
  });
});
