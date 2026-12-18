import { COURIER_TYPES } from '@/domain/models';
import { uk } from '@/shared/i18n/uk';
import { KpiCard } from '@/shared/ui/KpiCard';
import styles from './CouriersKpis.module.css';

const TONES = { car: 'tangerine', bike: 'yellow', walk: 'white' };

export function CouriersKpis({ summary, isReady, dayLabel }) {
  return (
    <div className={styles.grid}>
      <KpiCard
        tone="forest"
        label={uk.couriers.availableOn(dayLabel)}
        value={isReady ? summary.available : '—'}
        total={isReady ? summary.total : undefined}
      />
      {COURIER_TYPES.map((type) => (
        <KpiCard
          key={type}
          tone={TONES[type]}
          label={uk.courierTypes[type]}
          value={isReady ? summary.byType[type].available : '—'}
          total={isReady ? summary.byType[type].total : undefined}
        />
      ))}
    </div>
  );
}
