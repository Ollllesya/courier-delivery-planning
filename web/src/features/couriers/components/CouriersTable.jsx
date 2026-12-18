import { uk } from '@/shared/i18n/uk';
import { CourierTypeBadge } from '@/shared/ui/CourierTypeBadge';
import { EmptyState } from '@/shared/ui/EmptyState';
import { ErrorState } from '@/shared/ui/ErrorState';
import { Button } from '@/shared/ui/Button';
import { Spinner } from '@/shared/ui/Spinner';
import { Table } from '@/shared/ui/Table';
import { Pill } from '@/shared/ui/Pill';
import { Toggle } from '@/shared/ui/Toggle';
import styles from './CouriersTable.module.css';

export function CouriersTable({
  status,
  rows,
  isEmpty,
  shownLabel,
  isReadOnly,
  onToggle,
  onEdit,
  onReset,
  onDelete,
}) {
  if (status.isLoading)
    return (
      <div className={styles.center}>
        <Spinner label={uk.common.loading} />
      </div>
    );
  if (status.isError) return <ErrorState message={uk.errors.generic} onRetry={status.retry} />;
  if (isEmpty) return <EmptyState title={uk.couriers.empty} />;
  if (rows.length === 0) return <EmptyState title={uk.couriers.emptyFiltered} />;

  const columns = [
    { key: 'fullName', header: uk.couriers.columns.courier },
    {
      key: 'type',
      header: uk.couriers.columns.type,
      render: (row) => <CourierTypeBadge type={row.type} />,
    },
    {
      key: 'phone',
      header: uk.couriers.columns.phone,
      render: (row) => <span className="mono">{row.phone}</span>,
    },
    {
      key: 'availability',
      header: uk.couriers.columns.status,
      render: (row) => (
        <Toggle
          checked={row.available}
          label={row.availabilityLabel}
          disabled={isReadOnly}
          onChange={(value) => onToggle(row.id, value)}
        />
      ),
    },
    {
      key: 'account',
      header: uk.couriers.columns.account,
      render: (row) =>
        row.account ? (
          <Pill tone={row.account.tone} title={row.account.hint || undefined}>
            {row.account.label}
          </Pill>
        ) : null,
    },
    {
      key: 'actions',
      header: <span className="visually-hidden">{uk.common.actions}</span>,
      render: (row) => (
        <span className={styles.actions}>
          <Button
            size="sm"
            icon="edit"
            aria-label={uk.couriers.editAction(row.fullName)}
            onClick={() => onEdit(row.id)}
          />
          <Button
            size="sm"
            icon="refresh"
            aria-label={uk.couriers.resetPassword.action(row.fullName)}
            onClick={() => onReset(row.id)}
          />
          <Button
            size="sm"
            icon="trash"
            aria-label={uk.couriers.deleteAction(row.fullName)}
            onClick={() => onDelete(row.id)}
          />
        </span>
      ),
    },
  ];

  return (
    <>
      <Table
        caption={uk.couriers.tableCaption}
        columns={columns}
        rows={rows}
        getRowKey={(row) => row.id}
        getRowClassName={(row) => (row.available ? '' : styles.off)}
      />
      <p className={styles.footer}>{shownLabel}</p>
    </>
  );
}
