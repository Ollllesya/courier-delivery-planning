import { canDeleteParcel, canRescheduleParcel } from '@/domain/parcel';
import { formatDimensions } from '@/shared/format/dimensions';
import {
  failureReasonLabel,
  priorityLabel,
  priorityTone,
  statusLabel,
  statusTone,
} from '@/shared/format/parcelLabels';
import { formatWeight } from '@/shared/format/weight';
import { uk } from '@/shared/i18n/uk';

export function toParcelRow(parcel) {
  const failure =
    parcel.status === 'failed'
      ? { reason: failureReasonLabel(parcel.failureReason), comment: parcel.failureComment }
      : null;
  return {
    id: parcel.id,
    address: parcel.address,
    weight: formatWeight(parcel.weightKg),
    dimensions: formatDimensions(parcel.dimensionsCm),
    priorityText: priorityLabel(parcel.priority),
    priorityTone: priorityTone(parcel.priority),
    statusText: statusLabel(parcel.status),
    statusTone: statusTone(parcel.status),
    failure,
    canReschedule: canRescheduleParcel(parcel),
    isUnrecognized: parcel.coordinate === null,
    isDeleteDisabled: !canDeleteParcel(parcel),
    deleteHint: canDeleteParcel(parcel)
      ? uk.parcels.deleteAction(parcel.id)
      : uk.parcels.deleteDisabled,
  };
}
