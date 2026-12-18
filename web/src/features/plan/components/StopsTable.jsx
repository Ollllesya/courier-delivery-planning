import { uk } from '@/shared/i18n/uk';
import { Card } from '@/shared/ui/Card';
import { FailureNote } from '@/shared/ui/FailureNote';
import { Pill } from '@/shared/ui/Pill';
import { Table } from '@/shared/ui/Table';
import styles from './StopsTable.module.css';

const t = uk.plan.stopsColumns;

const columns = [
  { key: 'trip', header: t.trip, render: (row) => row.tripText },
  {
    key: 'stop',
    header: t.stop,
    numeric: true,
    width: '80px',
    render: (row) => <span className="mono">{row.stop}</span>,
  },
  {
    key: 'parcel',
    header: t.parcel,
    render: (row) => <span className="mono">{row.parcelId}</span>,
  },
  { key: 'address', header: t.address },
  { key: 'weight', header: t.weight, numeric: true, width: '90px' },
  {
    key: 'priority',
    header: t.priority,
    render: (row) => <Pill tone={row.priorityTone}>{row.priorityText}</Pill>,
  },
  {
    key: 'status',
    header: t.status,
    wrap: true,
    render: (row) => (
      <>
        <Pill tone={row.statusTone}>{row.statusText}</Pill>
        {row.failure ? <FailureNote {...row.failure} /> : null}
      </>
    ),
  },
];

export function StopsTable({ rows, flashing }) {
  return (
    <Card title={uk.plan.stopsTitle}>
      <Table
        caption={uk.plan.stopsCaption}
        columns={columns}
        rows={rows}
        getRowKey={(row) => row.key}
        getRowClassName={(row) => (flashing.has(row.parcelId) ? styles.flash : '')}
      />
    </Card>
  );
}
