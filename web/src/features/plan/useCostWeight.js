import { useState } from 'react';
import { loadCostWeight, normalizeCostWeight, saveCostWeight } from './costWeight';

export function useCostWeight() {
  const [costWeight, setCostWeight] = useState(loadCostWeight);
  const change = (value) => {
    const next = normalizeCostWeight(value);
    setCostWeight(next);
    saveCostWeight(next);
  };
  return [costWeight, change];
}
