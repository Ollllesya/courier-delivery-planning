import { uk } from '@/shared/i18n/uk';
import { KpiCard } from '@/shared/ui/KpiCard';
import styles from './ParcelsKpis.module.css';

export function ParcelsKpis({ summary, onToggleUnrecognized }) {
  return (
    <div className={styles.grid}>
      <KpiCard tone="forest" label={uk.parcels.kpi.count} value={summary.count} />
      <KpiCard tone="tangerine" label={uk.parcels.kpi.high} value={summary.highPriorityCount} />
      <KpiCard tone="yellow" label={uk.parcels.kpi.weight} value={summary.weightText} />
      <KpiCard
        tone="white"
        label={uk.parcels.kpi.unrecognized}
        value={summary.unrecognizedCount}
        onClick={onToggleUnrecognized}
      />
    </div>
  );
}
