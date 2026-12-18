import { uk } from '@/shared/i18n/uk';
import { Button } from '@/shared/ui/Button';
import { Table } from '@/shared/ui/Table';
import styles from './UnassignedTable.module.css';

const t = uk.plan.unassignedColumns;
const a = uk.plan.unassignedActions;

function buildColumns({ isReadOnly, onReschedule, onDelete, onEdit }) {
  return [
    {
      key: 'parcel',
      header: t.parcel,
      render: (row) => <span className="mono">{row.parcelId}</span>,
    },
    { key: 'address', header: t.address, wrap: true },
    {
      key: 'reason',
      header: t.reason,
      wrap: true,
      render: (row) => (
        <>
          {row.reasonText}
          {row.needsFix ? <div className={styles.hint}>{a.fixHint}</div> : null}
        </>
      ),
    },
    {
      key: 'actions',
      header: <span className="visually-hidden">{t.actions}</span>,
      render: (row) => {
        const disabled = isReadOnly || !row.canChange;
        return (
          <span className={styles.actions}>
            {row.needsFix ? (
              <Button
                size="sm"
                icon="edit"
                aria-label={a.edit(row.parcelId)}
                title={uk.common.edit}
                disabled={disabled}
                onClick={() => onEdit(row.parcelId)}
              >
                {uk.common.edit}
              </Button>
            ) : null}
            <Button
              size="sm"
              icon="calendar"
              aria-label={a.reschedule(row.parcelId)}
              title={a.rescheduleTitle}
              disabled={disabled}
              onClick={() => onReschedule(row.parcelId)}
            />
            <Button
              size="sm"
              icon="trash"
              aria-label={a.delete(row.parcelId)}
              title={uk.common.delete}
              disabled={disabled}
              onClick={() => onDelete(row.parcelId)}
            />
          </span>
        );
      },
    },
  ];
}

export function UnassignedTable({ rows, isReadOnly, onRescheduleAll, ...handlers }) {
  if (rows.length === 0) return null;
  return (
    <section id="unassigned" className={styles.card} aria-labelledby="unassigned-title">
      <div className={styles.header}>
        <h2 id="unassigned-title">{uk.plan.unassignedTitle}</h2>
        <Button size="sm" disabled={isReadOnly} onClick={onRescheduleAll}>
          {a.rescheduleAll}
        </Button>
      </div>
      <Table
        caption={uk.plan.unassignedCaption}
        columns={buildColumns({ isReadOnly, ...handlers })}
        rows={rows}
        getRowKey={(row) => row.key}
      />
    </section>
  );
}
