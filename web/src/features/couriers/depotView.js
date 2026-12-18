import { uk } from '@/shared/i18n/uk';

export const MAX_DEPOT_NAME = 120;
export const MAX_DEPOT_ADDRESS = 200;

const coordinateFormat = new Intl.NumberFormat('uk-UA', {
  minimumFractionDigits: 5,
  maximumFractionDigits: 5,
});

export const formatCoordinate = (value) => coordinateFormat.format(value);

export function describeGraph(depot) {
  const status = depot.graphStatus ?? 'ready';
  const tone = { ready: 'success', updating: 'priority', failed: 'danger', missing: 'danger' }[
    status
  ];
  return {
    status,
    tone: tone ?? 'neutral',
    label: uk.depot.graph[status] ?? uk.depot.graph.ready,
    error: status === 'failed' ? (depot.graphError ?? null) : null,
  };
}

export function validateDepot({ name, address }) {
  const errors = {};
  const cleanName = name.trim();
  const cleanAddress = address.trim();
  if (!cleanName || cleanName.length > MAX_DEPOT_NAME) errors.name = uk.depot.nameRequired;
  if (!cleanAddress || cleanAddress.length > MAX_DEPOT_ADDRESS)
    errors.address = uk.depot.addressRequired;
  return { errors, isValid: Object.keys(errors).length === 0 };
}

export const depotMarker = (depot) => ({
  id: 'depot',
  coordinate: depot.coordinate,
  kind: 'depot',
  color: '--color-yellow',
  title: depot.name,
});
