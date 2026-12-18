import { uk } from '@/shared/i18n/uk';
import { Button } from '@/shared/ui/Button';
import { CourierTypeBadge } from '@/shared/ui/CourierTypeBadge';
import { EmptyState } from '@/shared/ui/EmptyState';
import { ErrorState } from '@/shared/ui/ErrorState';
import { Spinner } from '@/shared/ui/Spinner';
import { usePlanPrintPage } from './usePlanPrintPage';
import styles from './PlanPrintPage.module.css';

const c = uk.plan.stopsColumns;

function StopsPrintTable({ rows }) {
  return (
    <table className={styles.table}>
      <thead>
        <tr>
          {[c.trip, c.stop, c.parcel, c.address, c.weight, c.priority, c.status].map((header) => (
            <th key={header} scope="col">
              {header}
            </th>
          ))}
        </tr>
      </thead>
      <tbody>
        {rows.map((row) => (
          <tr key={row.key}>
            <td>{row.tripText}</td>
            <td className="mono">{row.stop}</td>
            <td className="mono">{row.parcelId}</td>
            <td>{row.address}</td>
            <td>{row.weight}</td>
            <td>{row.priorityText}</td>
            <td>
              {row.statusText}
              {row.failure ? (
                <div>{uk.parcels.failureNote(row.failure.reason, row.failure.comment)}</div>
              ) : null}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

export default function PlanPrintPage() {
  const page = usePlanPrintPage();

  if (page.isLoading)
    return (
      <div className={styles.center}>
        <Spinner label={uk.export.print.loading} />
      </div>
    );
  if (page.isError)
    return <ErrorState message={uk.errors.generic} onRetry={() => window.location.reload()} />;
  if (!page.hasPlan) return <EmptyState title={uk.plan.emptyTitle} />;

  return (
    <main className={styles.page}>
      <div className={`${styles.toolbar} no-print`}>
        <Button icon="chevronUp" onClick={page.onBack}>
          {uk.export.print.back}
        </Button>
        <Button variant="primary" icon="printer" onClick={page.onPrint}>
          {uk.export.print.print}
        </Button>
      </div>
      <h1 className={styles.title}>{page.title}</h1>
      <p className={styles.subtitle}>{page.subtitle}</p>
      <ul className={styles.summary}>
        <li>{`${uk.plan.kpi.couriers}: ${page.kpis.couriers.value} з ${page.kpis.couriers.total} (${page.kpis.couriers.note})`}</li>
        <li>{`${uk.plan.kpi.parcels}: ${page.kpis.parcels.value} з ${page.kpis.parcels.total} (${page.kpis.parcels.note})`}</li>
        <li>{`${uk.plan.kpi.last}: ${page.kpis.last.value} (${page.kpis.last.note})`}</li>
        <li>{`${uk.plan.kpi.unassigned}: ${page.kpis.unassigned.value}`}</li>
        <li>{`${uk.plan.kpi.cost}: ${page.kpis.cost.value}`}</li>
        <li>{`${uk.plan.kpi.avgTime}: ${page.kpis.avgTime.value}`}</li>
      </ul>
      {page.sections.map((section) => (
        <section key={section.id} className={styles.section}>
          <h2 className={styles.heading}>
            {section.name} <CourierTypeBadge type={section.type} />{' '}
            <span className={styles.finish}>{section.finishText}</span>
          </h2>
          <StopsPrintTable rows={section.rows} />
        </section>
      ))}
      {page.unassignedRows.length > 0 ? (
        <section className={styles.section}>
          <h2 className={styles.heading}>{uk.plan.unassignedTitle}</h2>
          <table className={styles.table}>
            <thead>
              <tr>
                {Object.values(uk.plan.unassignedColumns).map((header) => (
                  <th key={header} scope="col">
                    {header}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {page.unassignedRows.map((row) => (
                <tr key={row.key}>
                  <td className="mono">{row.parcelId}</td>
                  <td>{row.address}</td>
                  <td>{row.reasonText}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      ) : null}
    </main>
  );
}
