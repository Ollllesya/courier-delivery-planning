
export function summarizeParcels(parcels) {
  return {
    count: parcels.length,
    highPriorityCount: parcels.filter((p) => p.priority === 'high').length,
    totalWeightKg: parcels.reduce((sum, p) => sum + p.weightKg, 0),
    unrecognizedCount: parcels.filter((p) => p.coordinate === null).length,
  };
}

export function filterParcels(
  parcels,
  { query = '', priority = '', status = '', onlyUnrecognized = false } = {},
) {
  const needle = query.trim().toLowerCase();
  return parcels.filter(
    (p) =>
      (!needle ||
        p.id.toLowerCase().includes(needle) ||
        p.address.toLowerCase().includes(needle)) &&
      (!priority || p.priority === priority) &&
      (!status || p.status === status) &&
      (!onlyUnrecognized || p.coordinate === null),
  );
}

const SORT_VALUES = {
  id: (p) => Number(p.id),
  address: (p) => p.address.toLowerCase(),
  weightKg: (p) => p.weightKg,
  dimensions: (p) => p.dimensionsCm.length * p.dimensionsCm.width * p.dimensionsCm.height,
  priority: (p) => (p.priority === 'high' ? 1 : 0),
  status: (p) => p.status,
};

export function sortParcels(parcels, key, direction = 'asc') {
  const getValue = SORT_VALUES[key];
  if (!getValue) return [...parcels];
  const sign = direction === 'asc' ? 1 : -1;
  return [...parcels].sort((a, b) => {
    const x = getValue(a);
    const y = getValue(b);
    return x === y ? 0 : x < y ? -sign : sign;
  });
}

export const canDeleteParcel = (parcel) => parcel.status === 'new';

export const canRescheduleParcel = (parcel) =>
  parcel.status === 'failed' || parcel.status === 'new';
