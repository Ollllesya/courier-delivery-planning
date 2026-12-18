import { COURIER_TYPES } from '@/domain/models';
import { uk } from '@/shared/i18n/uk';
import { Button } from '@/shared/ui/Button';
import { ErrorState } from '@/shared/ui/ErrorState';
import { Icon } from '@/shared/ui/icons/Icon';
import { Spinner } from '@/shared/ui/Spinner';
import styles from './CourierTypesPanel.module.css';

const ORDER = ['car', 'bike', 'walk'].filter((type) => COURIER_TYPES.includes(type));

export function CourierTypesPanel({ status, rows, onEdit }) {
  return (
    <section className={styles.panel} aria-label={uk.couriers.types.title}>
      <div className={styles.header}>
        <h2 className={styles.title}>{uk.couriers.types.title}</h2>
        <Button size="sm" onClick={onEdit} disabled={status.isLoading || status.isError}>
          {uk.couriers.types.edit}
        </Button>
      </div>
      {status.isLoading ? (
        <div className={styles.center}>
          <Spinner label={uk.common.loading} />
        </div>
      ) : status.isError ? (
        <ErrorState message={uk.errors.generic} onRetry={status.retry} />
      ) : (
        <div className={styles.cards} role="table" aria-label={uk.couriers.types.tableCaption}>
          {ORDER.map((type) => (
            <article key={type} className={`${styles.card} ${styles[type]}`} role="row">
              <h3 className={styles.name}>
                <span className={styles.icon}>
                  <Icon name={type} />
                </span>
                {uk.courierTypes[type]}
              </h3>
              <dl className={styles.params}>
                {rows.map((row) => (
                  <div key={row.key} className={styles.param} role="cell">
                    <dt>{row.label}</dt>
                    <dd className="mono">{row.values[type]}</dd>
                  </div>
                ))}
              </dl>
            </article>
          ))}
        </div>
      )}
      <p className={styles.note}>{uk.couriers.types.workTime}</p>
    </section>
  );
}
