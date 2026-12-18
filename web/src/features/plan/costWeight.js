export const DEFAULT_COST_WEIGHT = 0.5;
export const COST_WEIGHT_STORAGE_KEY = 'marshrut-cost-weight';

export function normalizeCostWeight(value) {
  const number = Number(value);
  if (value === null || value === '' || !Number.isFinite(number)) return DEFAULT_COST_WEIGHT;
  return Math.min(1, Math.max(0, Math.round(number * 10) / 10));
}

export function loadCostWeight() {
  try {
    return normalizeCostWeight(localStorage.getItem(COST_WEIGHT_STORAGE_KEY));
  } catch {
    return DEFAULT_COST_WEIGHT;
  }
}

export function saveCostWeight(value) {
  try {
    localStorage.setItem(COST_WEIGHT_STORAGE_KEY, String(value));
  } catch {
  }
}
