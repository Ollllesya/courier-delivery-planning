import { failureReasonLabel } from '@/shared/format/parcelLabels';
import { uk } from '@/shared/i18n/uk';

const HIGH_COLOR = '--color-priority-dot';
const MEDIUM_COLOR = '--color-primary';
const DEPOT_COLOR = '--color-yellow';

const markerTitle = (parcel) => {
  const title = uk.map.parcelMarker(parcel.id, parcel.address);
  if (parcel.status !== 'failed') return title;
  const note = uk.parcels.failureNote(
    failureReasonLabel(parcel.failureReason),
    parcel.failureComment,
  );
  return `${title}. ${uk.parcels.failedMarker(note)}`;
};

export function buildParcelMarkers(parcels, depot, selectedId, onSelect) {
  const markers = parcels
    .filter((parcel) => parcel.coordinate)
    .map((parcel) => ({
      id: parcel.id,
      coordinate: parcel.coordinate,
      kind: 'dot',
      color: parcel.priority === 'high' ? HIGH_COLOR : MEDIUM_COLOR,
      isSelected: parcel.id === selectedId,
      title: markerTitle(parcel),
      onSelect: () => onSelect(parcel.id),
    }));
  if (depot) {
    markers.push({
      id: 'depot',
      coordinate: depot.coordinate,
      kind: 'depot',
      color: DEPOT_COLOR,
      title: depot.name,
    });
  }
  return markers;
}

export const PARCEL_LEGEND = [
  { label: uk.map.legendHigh, kind: 'dot', color: HIGH_COLOR },
  { label: uk.map.legendMedium, kind: 'dot', color: MEDIUM_COLOR },
  { label: uk.map.legendDepot, kind: 'depot', color: DEPOT_COLOR },
];
