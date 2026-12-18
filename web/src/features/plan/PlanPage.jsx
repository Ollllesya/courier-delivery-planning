import { Link } from 'react-router-dom';
import { uk } from '@/shared/i18n/uk';
import { Banner } from '@/shared/ui/Banner';
import { Button } from '@/shared/ui/Button';
import { ConfirmDialog } from '@/shared/ui/ConfirmDialog';
import { ErrorState } from '@/shared/ui/ErrorState';
import { PageTitle } from '@/shared/ui/PageTitle';
import { ParcelForm } from '@/features/parcels/components/ParcelForm';
import { RescheduleDialog } from '@/features/parcels/components/RescheduleDialog';
import { Spinner } from '@/shared/ui/Spinner';
import { ExportMenu } from './components/ExportMenu';
import { PlanCouriersList } from './components/PlanCouriersList';
import { CostWeightSlider } from './components/CostWeightSlider';
import { PlanEmpty } from './components/PlanEmpty';
import { PlanKpis } from './components/PlanKpis';
import { RescheduleAllDialog } from './components/RescheduleAllDialog';
import { RouteMap } from './components/RouteMap';
import { StopsTable } from './components/StopsTable';
import { UnassignedTable } from './components/UnassignedTable';
import { usePlanPage } from './usePlanPage';
import styles from './PlanPage.module.css';

export default function PlanPage() {
  const page = usePlanPage();

  const { planExport } = page;
  const actions = page.hasPlan ? (
    <>
      <ExportMenu planExport={planExport} />
      <Button
        variant="primary"
        onClick={page.onCalculate}
        disabled={page.isCalculateDisabled}
        isLoading={page.isCalculating}
        title={page.lockReason ?? (page.isDepotMissing ? uk.plan.depotNotConfigured : undefined)}
        icon="refresh"
      >
        {page.isCalculating ? uk.plan.calculatingButton : uk.plan.recalculate}
      </Button>
    </>
  ) : null;

  return (
    <>
      <PageTitle
        title={page.title}
        accent={page.titleAccent}
        subtitle={page.subtitle}
        actions={actions}
      />
      <div className="visually-hidden" aria-live="polite">
        {page.announcement}
      </div>
      {page.status.isLoading ? (
        <div className={styles.center}>
          <Spinner label={uk.common.loading} />
        </div>
      ) : page.status.isError ? (
        <ErrorState message={uk.errors.generic} onRetry={page.status.retry} />
      ) : page.isCalculating && !page.hasPlan ? (
        <div className={styles.center} role="status">
          <Spinner />
          <span>{uk.plan.calculating}</span>
        </div>
      ) : !page.hasPlan ? (
        <PlanEmpty
          blockReason={page.blockReason}
          isDepotMissing={page.isDepotMissing}
          isCalculating={page.isCalculating}
          onCalculate={page.onCalculate}
          costWeight={page.costWeight}
          onCostWeightChange={page.onCostWeightChange}
        />
      ) : (
        <>
          {page.isCalculating ? (
            <div className={styles.center} role="status">
              <Spinner />
              <span>{uk.plan.calculating}</span>
            </div>
          ) : null}
          {page.lockReason ? <Banner tone="warning">{page.lockReason}</Banner> : null}
          {page.isDepotMissing ? (
            <Banner tone="warning" action={<Link to="/couriers">{uk.plan.goToDepotSettings}</Link>}>
              {uk.plan.depotNotConfigured}
            </Banner>
          ) : null}
          {page.isStale ? (
            <Banner>
              {uk.plan.staleBanner}. {uk.plan.staleHint}
            </Banner>
          ) : null}
          {page.shortageText ? <Banner tone="danger">{page.shortageText}</Banner> : null}
          <div className={styles.top}>
            <div className={styles.left}>
              <PlanKpis kpis={page.kpis} onShowUnassigned={page.onShowUnassigned} />
              <PlanCouriersList items={page.courierItems} onSelect={page.onSelectCourier} />
            </div>
            <div className={styles.mapSticky}>
              {page.routeMap ? (
                <RouteMap
                  name={page.selectedName}
                  summary={page.selectedSummary}
                  map={page.routeMap}
                />
              ) : null}
            </div>
          </div>
          <div className={styles.details}>
            <StopsTable rows={page.stopRows} flashing={page.flashing} />
            <UnassignedTable
              rows={page.unassignedRows}
              isReadOnly={page.isReadOnly}
              onEdit={page.onEditUnassigned}
              onReschedule={page.onAskReschedule}
              onDelete={page.onAskDelete}
              onRescheduleAll={page.onAskRescheduleAll}
            />
          </div>
        </>
      )}
      {page.parcelForm ? (
        <ParcelForm
          parcel={page.parcelForm.parcel}
          courierTypes={page.courierTypes}
          isSaving={page.isSaving}
          savedWarnings={page.savedWarnings}
          onSave={page.onSaveParcel}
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
      {page.isRescheduleAllOpen ? (
        <RescheduleAllDialog
          count={page.unassignedCount}
          isSaving={page.isReschedulingAll}
          onConfirm={page.onConfirmRescheduleAll}
          onClose={page.onCancelRescheduleAll}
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
      {page.isReplaceOpen ? (
        <ConfirmDialog
          title={uk.plan.replace.title}
          text={uk.plan.replace.text}
          confirmLabel={page.isCalculating ? uk.plan.calculatingButton : uk.plan.replace.confirm}
          isLoading={page.isCalculating}
          onConfirm={page.onConfirmReplace}
          onCancel={page.onCancelReplace}
        >
          <CostWeightSlider
            id="cost-weight-replace"
            value={page.costWeight}
            onChange={page.onCostWeightChange}
            disabled={page.isCalculating}
          />
        </ConfirmDialog>
      ) : null}
    </>
  );
}
