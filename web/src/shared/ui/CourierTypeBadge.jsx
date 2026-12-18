import { uk } from '@/shared/i18n/uk';
import { Icon } from './icons/Icon';
import styles from './CourierTypeBadge.module.css';

export function CourierTypeBadge({ type }) {
  return (
    <span className={styles.badge}>
      <span className={`${styles.icon} ${styles[type] ?? ''}`}>
        <Icon name={type} />
      </span>
      {uk.courierTypes[type]}
    </span>
  );
}
