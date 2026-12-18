import { COURIER_TYPES } from '@/domain/models';
import { uk } from '@/shared/i18n/uk';
import styles from './CouriersToolbar.module.css';

export function CouriersToolbar({ search, typeFilter, onSearchChange, onTypeFilterChange }) {
  return (
    <div className={styles.toolbar}>
      <label htmlFor="courier-search" className="visually-hidden">
        {uk.couriers.searchLabel}
      </label>
      <input
        id="courier-search"
        type="search"
        className={styles.search}
        placeholder={uk.couriers.searchPlaceholder}
        value={search}
        onChange={(event) => onSearchChange(event.target.value)}
      />
      <label htmlFor="courier-type-filter" className={styles.label}>
        {uk.couriers.typeFilter}
      </label>
      <select
        id="courier-type-filter"
        className={styles.select}
        value={typeFilter}
        onChange={(event) => onTypeFilterChange(event.target.value)}
      >
        <option value="">{uk.couriers.allTypes}</option>
        {COURIER_TYPES.map((type) => (
          <option key={type} value={type}>
            {uk.courierTypes[type]}
          </option>
        ))}
      </select>
    </div>
  );
}
