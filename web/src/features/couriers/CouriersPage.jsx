import { uk } from '@/shared/i18n/uk';
import { Button } from '@/shared/ui/Button';
import { Card } from '@/shared/ui/Card';
import { ConfirmDialog } from '@/shared/ui/ConfirmDialog';
import { PageTitle } from '@/shared/ui/PageTitle';
import { CourierForm } from './components/CourierForm';
import { CredentialsDialog } from './components/CredentialsDialog';
import { CourierTypeForm } from './components/CourierTypeForm';
import { CourierTypesPanel } from './components/CourierTypesPanel';
import { DepotForm } from './components/DepotForm';
import { DepotPanel } from './components/DepotPanel';
import { CouriersKpis } from './components/CouriersKpis';
import { CouriersTable } from './components/CouriersTable';
import { CouriersToolbar } from './components/CouriersToolbar';
import { useCouriersPage } from './useCouriersPage';
import styles from './CouriersPage.module.css';

export default function CouriersPage() {
  const page = useCouriersPage();

  const actions = (
    <>
      <Button
        onClick={page.onMarkAll}
        isLoading={page.isMarkAllLoading}
        disabled={page.isBulkDisabled}
      >
        {uk.couriers.markAll}
      </Button>
      <Button
        onClick={page.onUnmarkAll}
        isLoading={page.isUnmarkAllLoading}
        disabled={page.isBulkDisabled}
      >
        {uk.couriers.unmarkAll}
      </Button>
      <Button variant="primary" icon="plus" onClick={page.onAdd}>
        {uk.couriers.add}
      </Button>
    </>
  );

  return (
    <>
      <PageTitle title={uk.pages.couriers.title} subtitle={page.subtitle} actions={actions} />
      <CouriersKpis summary={page.summary} isReady={page.isReady} dayLabel={page.dayLabel} />
      <div className={styles.columns}>
        <div className={styles.main}>
          <Card>
            <CouriersToolbar
              search={page.search}
              typeFilter={page.typeFilter}
              onSearchChange={page.onSearchChange}
              onTypeFilterChange={page.onTypeFilterChange}
            />
            <CouriersTable
              status={page.couriersStatus}
              rows={page.rows}
              isEmpty={page.isEmpty}
              shownLabel={page.shownLabel}
              isReadOnly={page.isReadOnly}
              onToggle={page.onToggleAvailability}
              onEdit={page.onEdit}
              onReset={page.onAskReset}
              onDelete={page.onAskDelete}
            />
          </Card>
        </div>
        <div className={styles.side}>
          <CourierTypesPanel
            status={page.typesStatus}
            rows={page.typeParamRows}
            onEdit={page.onEditTypes}
          />
          <DepotPanel
            depot={page.depot}
            status={page.depotStatus}
            onEdit={page.depotEditing.open}
          />
        </div>
      </div>
      {page.courierForm ? (
        <CourierForm
          courier={page.courierForm.courier}
          isSaving={page.isSavingCourier}
          phoneError={page.phoneError}
          onSave={page.onSaveCourier}
          onClose={page.onCloseCourierForm}
        />
      ) : null}
      {page.courierToDelete ? (
        <ConfirmDialog
          title={uk.couriers.delete.title}
          text={uk.couriers.delete.text(page.courierToDelete.fullName)}
          confirmLabel={uk.common.delete}
          isDanger
          isLoading={page.isDeleting}
          onConfirm={page.onConfirmDelete}
          onCancel={page.onCancelDelete}
        />
      ) : null}
      {page.courierToReset ? (
        <ConfirmDialog
          title={uk.couriers.resetPassword.title}
          text={uk.couriers.resetPassword.text(page.courierToReset.fullName)}
          confirmLabel={uk.couriers.resetPassword.confirm}
          isDanger
          isLoading={page.isResetting}
          onConfirm={page.onConfirmReset}
          onCancel={page.onCancelReset}
        />
      ) : null}
      {page.depotEditing.isOpen && page.depot ? (
        <DepotForm
          depot={page.depot}
          isSaving={page.depotEditing.isSaving}
          saved={page.depotEditing.saved}
          error={page.depotEditing.error}
          onSave={page.depotEditing.save}
          onClose={page.depotEditing.close}
        />
      ) : null}
      {page.credentials ? (
        <CredentialsDialog
          credentials={page.credentials.value}
          isReset={page.credentials.isReset}
          onClose={page.onCloseCredentials}
        />
      ) : null}
      {page.isTypeFormOpen ? (
        <CourierTypeForm
          courierTypes={page.courierTypes}
          isSaving={page.isSavingType}
          onSave={page.onSaveType}
          onClose={page.onCloseTypeForm}
        />
      ) : null}
    </>
  );
}
