import { uk } from '@/shared/i18n/uk';
import { Button } from './Button';
import styles from './Pagination.module.css';

export function Pagination({ page, pageCount, from, to, total, onPageChange }) {
  return (
    <nav className={styles.nav} aria-label={uk.pagination.label}>
      <span className={styles.range}>{uk.pagination.range(from, to, total)}</span>
      <span className={styles.controls}>
        <Button size="sm" disabled={page <= 1} onClick={() => onPageChange(page - 1)}>
          {uk.pagination.prev}
        </Button>
        <span aria-live="polite">{uk.pagination.page(page, pageCount)}</span>
        <Button size="sm" disabled={page >= pageCount} onClick={() => onPageChange(page + 1)}>
          {uk.pagination.next}
        </Button>
      </span>
    </nav>
  );
}
