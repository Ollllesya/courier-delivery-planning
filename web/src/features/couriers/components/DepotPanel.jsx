import { uk } from '@/shared/i18n/uk';
import { Banner } from '@/shared/ui/Banner';
import { Button } from '@/shared/ui/Button';
import { ErrorState } from '@/shared/ui/ErrorState';
import { Pill } from '@/shared/ui/Pill';
import { Spinner } from '@/shared/ui/Spinner';
import { describeGraph, formatCoordinate } from '../depotView';
import styles from './DepotPanel.module.css';

export function DepotPanel({ depot, status, onEdit }) {
  const isConfigured = Boolean(depot?.configured);
  const graph = isConfigured ? describeGraph(depot) : null;
  return (
    <section className={styles.panel} aria-label={uk.depot.title}>
      <div className={styles.header}>
        <h2 className={styles.title}>{uk.depot.title}</h2>
        {isConfigured ? (
          <Button size="sm" onClick={onEdit}>
            {uk.depot.change}
          </Button>
        ) : null}
      </div>
      {status.isLoading ? (
        <div className={styles.center}>
          <Spinner label={uk.common.loading} />
        </div>
      ) : status.isError || !depot ? (
        <ErrorState message={uk.errors.generic} onRetry={status.retry} />
      ) : !isConfigured ? (
        <div className={styles.body}>
          <Banner tone="warning">{uk.depot.notConfigured}</Banner>
          <div>
            <Button variant="primary" size="sm" onClick={onEdit}>
              {uk.depot.setAddress}
            </Button>
          </div>
        </div>
      ) : (
        <div className={styles.body}>
          <strong className={styles.name}>{depot.name}</strong>
          <span className={styles.address}>{depot.address}</span>
          <span className={`${styles.muted} mono`}>
            {uk.depot.coordinates(
              formatCoordinate(depot.coordinate.lat),
              formatCoordinate(depot.coordinate.lng),
            )}
          </span>
          <div className={styles.graph} role="status">
            <Pill tone={graph.tone}>{graph.label}</Pill>
            {graph.error ? <span className={styles.error}>{graph.error}</span> : null}
          </div>
        </div>
      )}
    </section>
  );
}
