import { uk } from '@/shared/i18n/uk';
import { Button } from '@/shared/ui/Button';
import { EmptyState } from '@/shared/ui/EmptyState';
import { ErrorState } from '@/shared/ui/ErrorState';
import { FailureNote } from '@/shared/ui/FailureNote';
import { Pagination } from '@/shared/ui/Pagination';
import { Pill } from '@/shared/ui/Pill';
import { Spinner } from '@/shared/ui/Spinner';
import { Table } from '@/shared/ui/Table';
import styles from './ParcelsTable.module.css';

const t = uk.parcels.columns;

export function ParcelsTable({
  status,
  rows,
  isEmpty,
  pagination,
  sort,
  onSortChange,
  onPageChange,
  onSelect,
  isReadOnly,
  onEdit,
  onReschedule,
  onDelete,
}) {
  if (status.isLoading)
    return (
      <div className={styles.center}>
        <Spinner label={uk.common.loading} />
      </div>
    );
  if (status.isError) return <ErrorState message={uk.errors.generic} onRetry={status.retry} />;
  if (isEmpty) return <EmptyState title={uk.parcels.empty} />;
  if (rows.length === 0) return <EmptyState title={uk.parcels.emptyFiltered} />;

  const columns = [
    {
      key: 'id',
      header: t.id,
      width: '90px',
      sortable: true,
      render: (row) => <span className="mono">{row.id}</span>,
    },
    {
      key: 'address',
      header: t.address,
      sortable: true,
      render: (row) => (
        <span>
          {row.address}
          {row.isUnrecognized ? (
            <span className={styles.hint}> — {uk.parcels.unrecognizedHint}</span>
          ) : null}
        </span>
      ),
    },
    {
      key: 'weightKg',
      header: t.weight,
      sortable: true,
      numeric: true,
      width: '90px',
      render: (row) => row.weight,
    },
    {
      key: 'dimensions',
      header: t.dimensions,
      sortable: true,
      render: (row) => <span className="mono">{row.dimensions}</span>,
    },
    {
      key: 'priority',
      header: t.priority,
      sortable: true,
      render: (row) => <Pill tone={row.priorityTone}>{row.priorityText}</Pill>,
    },
    {
      key: 'status',
      header: t.status,
      sortable: true,
      wrap: true,
      render: (row) => (
        <>
          <Pill tone={row.statusTone}>{row.statusText}</Pill>
          {row.failure ? <FailureNote {...row.failure} /> : null}
        </>
      ),
    },
    {
      key: 'actions',
      header: <span className="visually-hidden">{uk.common.actions}</span>,
      render: (row) => (
        <span className={styles.actions}>
          <Button
            size="sm"
            icon="edit"
            aria-label={uk.parcels.editAction(row.id)}
            disabled={isReadOnly}
            onClick={() => onEdit(row.id)}
          />
          {row.canReschedule ? (
            <Button
              size="sm"
              icon="calendar"
              aria-label={uk.parcels.rescheduleAction(row.id)}
              title={uk.parcels.reschedule.title}
              disabled={isReadOnly}
              onClick={() => onReschedule(row.id)}
            />
          ) : null}
          <Button
            size="sm"
            icon="trash"
            aria-label={uk.parcels.deleteAction(row.id)}
            title={row.deleteHint}
            disabled={isReadOnly || row.isDeleteDisabled}
            onClick={() => onDelete(row.id)}
          />
        </span>
      ),
    },
  ];

  return (
    <>
      <Table
        caption={uk.parcels.tableCaption}
        columns={columns}
        rows={rows}
        getRowKey={(row) => row.id}
        sort={sort}
        onSortChange={onSortChange}
        getRowClassName={(row) =>
          [
            row.isUnrecognized ? styles.unrecognized : '',
            row.isSelected ? styles.selected : '',
          ].join(' ')
        }
        onRowClick={(row) => onSelect(row.id)}
      />
      <Pagination {...pagination} onPageChange={onPageChange} />
    </>
  );
}
