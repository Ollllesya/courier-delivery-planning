import { PRIORITIES, PARCEL_STATUSES } from '@/domain/models';
import { priorityLabel, statusLabel } from '@/shared/format/parcelLabels';
import { uk } from '@/shared/i18n/uk';
import styles from './ParcelsToolbar.module.css';

export function ParcelsToolbar({
  search,
  priority,
  statusFilter,
  onSearchChange,
  onPriorityChange,
  onStatusChange,
}) {
  return (
    <div className={styles.toolbar}>
      <label htmlFor="parcel-search" className="visually-hidden">
        {uk.parcels.searchLabel}
      </label>
      <input
        id="parcel-search"
        type="search"
        className={styles.search}
        placeholder={uk.parcels.searchPlaceholder}
        value={search}
        onChange={(event) => onSearchChange(event.target.value)}
      />
      <label htmlFor="parcel-priority" className={styles.label}>
        {uk.parcels.priorityFilter}
      </label>
      <select
        id="parcel-priority"
        className={styles.select}
        value={priority}
        onChange={(event) => onPriorityChange(event.target.value)}
      >
        <option value="">{uk.parcels.all}</option>
        {PRIORITIES.map((value) => (
          <option key={value} value={value}>
            {priorityLabel(value)}
          </option>
        ))}
      </select>
      <label htmlFor="parcel-status" className={styles.label}>
        {uk.parcels.statusFilter}
      </label>
      <select
        id="parcel-status"
        className={styles.select}
        value={statusFilter}
        onChange={(event) => onStatusChange(event.target.value)}
      >
        <option value="">{uk.parcels.all}</option>
        {PARCEL_STATUSES.map((value) => (
          <option key={value} value={value}>
            {statusLabel(value)}
          </option>
        ))}
      </select>
    </div>
  );
}
