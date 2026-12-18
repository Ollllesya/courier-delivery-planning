import { uk } from '@/shared/i18n/uk';
import { KpiCard } from '@/shared/ui/KpiCard';
import styles from './PlanKpis.module.css';

export function PlanKpis({ kpis, onShowUnassigned }) {
  return (
    <div className={styles.grid}>
      <KpiCard
        tone="forest"
        label={uk.plan.kpi.couriers}
        value={kpis.couriers.value}
        total={kpis.couriers.total}
        note={kpis.couriers.note}
      />
      <KpiCard
        tone="tangerine"
        label={uk.plan.kpi.parcels}
        value={kpis.parcels.value}
        total={kpis.parcels.total}
        note={kpis.parcels.note}
      />
      <KpiCard
        tone="yellow"
        label={uk.plan.kpi.last}
        value={kpis.last.value}
        note={kpis.last.note}
      />
      <KpiCard
        tone="white"
        label={uk.plan.kpi.unassigned}
        value={kpis.unassigned.value}
        note={kpis.unassigned.note}
        onClick={onShowUnassigned}
      />
      <KpiCard
        tone="white"
        label={uk.plan.kpi.cost}
        value={kpis.cost.value}
        note={kpis.cost.note}
      />
      <KpiCard
        tone="white"
        label={uk.plan.kpi.avgTime}
        value={kpis.avgTime.value}
        note={kpis.avgTime.note}
      />
    </div>
  );
}
