import { lazy, Suspense } from 'react';
import { Link } from 'react-router-dom';
import { formatDateLong } from '@/shared/format/date';
import { uk } from '@/shared/i18n/uk';
import { Banner } from '@/shared/ui/Banner';
import { Button } from '@/shared/ui/Button';
import { Card } from '@/shared/ui/Card';
import { ConfirmDialog } from '@/shared/ui/ConfirmDialog';
import { PageTitle } from '@/shared/ui/PageTitle';
import { ImportDialog } from './components/ImportDialog';
import { ParcelForm } from './components/ParcelForm';
import { ParcelsKpis } from './components/ParcelsKpis';
import { ParcelsTable } from './components/ParcelsTable';
import { ParcelsToolbar } from './components/ParcelsToolbar';
import { RescheduleDialog } from './components/RescheduleDialog';
import { Spinner } from '@/shared/ui/Spinner';
import { useParcelsPage } from './useParcelsPage';
import styles from './ParcelsPage.module.css';

const ParcelsMap = lazy(() =>
  import('./components/ParcelsMap').then((m) => ({ default: m.ParcelsMap })),
);

export default function ParcelsPage() {
  const page = useParcelsPage();

  const subtitle = page.isReadOnly
    ? `${formatDateLong(page.date)} · ${uk.parcels.pastSubtitle}`
    : formatDateLong(page.date);
  const actions = (
    <>
      <Button icon="download" onClick={page.onImport} disabled={page.isReadOnly}>
        {uk.parcels.importExcel}
      </Button>
      <Button icon="plus" onClick={page.onAdd} disabled={page.isReadOnly}>
        {uk.parcels.add}
      </Button>
    </>
  );

  return (
    <>
      <PageTitle title={uk.pages.parcels.title} subtitle={subtitle} actions={actions} />
      {page.isStaleBanner ? (
        <Banner action={<Link to={page.planPath}>{uk.parcels.goToPlan}</Link>}>
          {uk.parcels.staleBanner}
        </Banner>
      ) : null}
      <ParcelsKpis summary={page.summary} onToggleUnrecognized={page.onToggleUnrecognized} />
      <div className={styles.columns}>
        <div className={styles.main}>
          <Card>
            <ParcelsToolbar
              search={page.search}
              priority={page.priority}
              statusFilter={page.statusFilter}
              onSearchChange={page.onSearchChange}
              onPriorityChange={page.onPriorityChange}
              onStatusChange={page.onStatusChange}
            />
            <ParcelsTable
              status={page.status}
              rows={page.rows}
              isEmpty={page.isEmpty}
              pagination={page.pagination}
              sort={page.sort}
              onSortChange={page.onSortChange}
              onPageChange={page.onPageChange}
              onSelect={page.onSelectParcel}
              isReadOnly={page.isReadOnly}
              onEdit={page.onEdit}
              onReschedule={page.onAskReschedule}
              onDelete={page.onAskDelete}
            />
          </Card>
        </div>
        <div className={styles.side}>
          <Suspense fallback={<Spinner label={uk.common.loading} />}>
            <ParcelsMap markers={page.mapMarkers} />
          </Suspense>
        </div>
      </div>
      {page.isImportOpen ? <ImportDialog date={page.date} onClose={page.onCloseImport} /> : null}
      {page.parcelForm ? (
        <ParcelForm
          parcel={page.parcelForm.parcel}
          courierTypes={page.courierTypes}
          isSaving={page.isSaving}
          savedWarnings={page.savedWarnings}
          onSave={page.onSave}
          onClose={page.onCloseForm}
        />
      ) : null}
      {page.parcelToReschedule ? (
        <RescheduleDialog
          parcel={page.parcelToReschedule}
          isSaving={page.isRescheduling}
          onConfirm={page.onConfirmReschedule}
          onClose={page.onCancelReschedule}
        />
      ) : null}
      {page.parcelToDelete ? (
        <ConfirmDialog
          title={uk.parcels.delete.title}
          text={uk.parcels.delete.text(page.parcelToDelete.id)}
          confirmLabel={uk.common.delete}
          isDanger
          isLoading={page.isDeleting}
          onConfirm={page.onConfirmDelete}
          onCancel={page.onCancelDelete}
        />
      ) : null}
    </>
  );
}
