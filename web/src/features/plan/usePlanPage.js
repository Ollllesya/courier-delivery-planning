import { useMemo, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { isPlanInProgress, isPlanStale, summarizePlan } from '@/domain/plan';
import { api } from '@/services/api';
import { PLAN_POLL_INTERVAL_MS } from '@/shared/config';
import { formatDayMonth, todayIso } from '@/shared/format/date';
import { formatCoefficient } from '@/shared/format/number';
import { formatClock } from '@/shared/format/time';
import { uk } from '@/shared/i18n/uk';
import { useSelectedDate } from '@/shared/lib/useSelectedDate';
import { useToast } from '@/shared/ui/toastContext';
import {
  buildCourierItems,
  buildKpis,
  buildRouteHeader,
  buildRouteMap,
  buildShortageText,
  buildStopRows,
  buildUnassignedRows,
} from './planPresenter';
import { useDepot } from '@/features/couriers/useDepot';
import { useParcelMutations } from '@/features/parcels/useParcelMutations';
import { useCostWeight } from './useCostWeight';
import { usePlanExport } from './usePlanExport';
import { useStatusFlash } from './useStatusFlash';

const NO_ITEMS = [];

const weightsText = (plan) =>
  typeof plan.costWeight === 'number' && typeof plan.timeWeight === 'number'
    ? uk.plan.weights.calculatedWith(
        formatCoefficient(plan.costWeight),
        formatCoefficient(plan.timeWeight),
      )
    : null;

export function usePlanPage() {
  const { date } = useSelectedDate();
  const queryClient = useQueryClient();
  const toast = useToast();
  const isToday = date === todayIso();
  const refetchInterval = isToday ? PLAN_POLL_INTERVAL_MS : false;

  const planQuery = useQuery({
    queryKey: ['plan', date],
    queryFn: () => api.getPlan(date),
    refetchInterval,
  });
  const parcelsQuery = useQuery({
    queryKey: ['parcels', date],
    queryFn: () => api.listParcels(date),
    refetchInterval,
  });
  const couriersQuery = useQuery({
    queryKey: ['couriers', date],
    queryFn: () => api.listCouriers(date),
  });
  const depotQuery = useDepot();

  const typesQuery = useQuery({ queryKey: ['courierTypes'], queryFn: api.listCourierTypes });

  const [costWeight, setCostWeight] = useCostWeight();
  const [parcelForm, setParcelForm] = useState(null);
  const [savedWarnings, setSavedWarnings] = useState([]);
  const [parcelToDelete, setParcelToDelete] = useState(null);
  const [parcelToReschedule, setParcelToReschedule] = useState(null);
  const [isRescheduleAllOpen, setIsRescheduleAllOpen] = useState(false);
  const [changedAfterCalc, setChangedAfterCalc] = useState(false);
  const [selectedCourierId, setSelectedCourierId] = useState(null);
  const [isReplaceOpen, setIsReplaceOpen] = useState(false);

  const plan = planQuery.data ?? null;
  const parcels = parcelsQuery.data ?? NO_ITEMS;
  const couriers = couriersQuery.data ?? NO_ITEMS;
  const parcelsById = useMemo(() => new Map(parcels.map((p) => [p.id, p])), [parcels]);
  const couriersById = useMemo(() => new Map(couriers.map((c) => [c.id, c])), [couriers]);
  const statusById = useMemo(() => new Map(parcels.map((p) => [p.id, p.status])), [parcels]);
  const { flashing, announcement } = useStatusFlash(statusById);

  const markChanged = () => setChangedAfterCalc(true);
  const mutations = useParcelMutations({
    date,
    onSaved: () => {
      setParcelForm(null);
      markChanged();
    },
    onWarnings: (warnings) => {
      setSavedWarnings(warnings);
      markChanged();
    },
    onDeleted: () => {
      setParcelToDelete(null);
      markChanged();
    },
    onRescheduled: () => {
      setParcelToReschedule(null);
      markChanged();
    },
  });
  const rescheduleAll = useMutation({
    mutationFn: async ({ ids, newDate }) => {
      const results = await Promise.allSettled(ids.map((id) => api.rescheduleParcel(id, newDate)));
      const failed = results.filter((r) => r.status === 'rejected');
      return { done: results.length - failed.length, failed: failed.length };
    },
    onSuccess: ({ done, failed }, { newDate }) => {
      if (failed > 0) toast.error(uk.plan.rescheduleAll.partial(done, failed));
      else toast.success(uk.plan.rescheduleAll.toast(done, formatDayMonth(newDate)));
      setIsRescheduleAllOpen(false);
      markChanged();
      queryClient.invalidateQueries({ queryKey: ['parcels'] });
      queryClient.invalidateQueries({ queryKey: ['plan', date] });
    },
    onError: (error) => toast.error(error.message),
  });

  const calculate = useMutation({
    mutationFn: () => api.createPlan(date, costWeight),
    onSuccess: (newPlan) => {
      queryClient.setQueryData(['plan', date], newPlan);
      queryClient.invalidateQueries({ queryKey: ['parcels', date] });
      setSelectedCourierId(null);
      setIsReplaceOpen(false);
      setChangedAfterCalc(false);
      toast.success(uk.plan.toast.calculated);
    },
    onError: (error) => {
      setIsReplaceOpen(false);
      toast.error(error.message);
      queryClient.invalidateQueries({ queryKey: ['parcels', date] });
    },
  });

  const hasParcels = parcels.length > 0;
  const hasAvailableCouriers = couriers.some((c) => c.available);
  const lockReason =
    date < todayIso()
      ? uk.plan.pastDate
      : plan && isPlanInProgress(plan, parcels)
        ? uk.plan.inProgress
        : null;
  const isDepotMissing = depotQuery.isSuccess && depotQuery.data?.configured === false;
  const graphReason =
    depotQuery.data?.graphStatus === 'updating'
      ? uk.plan.graphUpdating
      : depotQuery.data?.graphStatus === 'failed'
        ? uk.plan.graphOutdated
        : null;
  const blockReason =
    lockReason ??
    (isDepotMissing ? uk.plan.depotNotConfigured : null) ??
    graphReason ??
    (!hasParcels ? uk.plan.needParcels : !hasAvailableCouriers ? uk.plan.needCouriers : null);

  const requestCalculate = () => (plan ? setIsReplaceOpen(true) : calculate.mutate());

  const routes = plan?.routes ?? NO_ITEMS;
  const selectedRoute = routes.find((r) => r.courierId === selectedCourierId) ?? routes[0] ?? null;
  const planExport = usePlanExport(plan, date);
  const summary = plan ? summarizePlan(plan, parcels) : null;
  const selectedCourier = selectedRoute ? couriersById.get(selectedRoute.courierId) : null;

  return {
    date,
    title: uk.plan.titlePrefix,
    titleAccent: formatDayMonth(date),
    subtitle: plan ? uk.plan.subtitle(formatClock(plan.createdAt), weightsText(plan)) : null,
    status: {
      isLoading: planQuery.isLoading || parcelsQuery.isLoading || couriersQuery.isLoading,
      isError:
        (planQuery.isError && planQuery.data === undefined) ||
        (parcelsQuery.isError && parcelsQuery.data === undefined) ||
        (couriersQuery.isError && couriersQuery.data === undefined),
      retry: () => {
        planQuery.refetch();
        parcelsQuery.refetch();
        couriersQuery.refetch();
      },
    },
    hasPlan: Boolean(plan),
    planExport,
    blockReason,
    isDepotMissing,
    lockReason,
    costWeight,
    onCostWeightChange: setCostWeight,
    isCalculating: calculate.isPending,
    isCalculateDisabled: Boolean(blockReason) || calculate.isPending,
    onCalculate: requestCalculate,
    isReplaceOpen,
    onConfirmReplace: () => calculate.mutate(),
    onCancelReplace: () => setIsReplaceOpen(false),
    shortageText: plan ? buildShortageText(plan, plan.unassigned.length) : null,
    kpis: summary ? buildKpis(summary) : null,
    onShowUnassigned: () =>
      document.getElementById('unassigned')?.scrollIntoView({ behavior: 'smooth' }),
    courierItems: plan
      ? buildCourierItems(plan, couriersById, parcelsById, selectedRoute?.courierId)
      : NO_ITEMS,
    onSelectCourier: setSelectedCourierId,
    selectedName: selectedCourier?.fullName ?? '',
    selectedSummary: selectedRoute ? buildRouteHeader(selectedRoute) : '',
    stopRows: selectedRoute ? buildStopRows(selectedRoute, parcelsById) : NO_ITEMS,
    routeMap: selectedRoute ? buildRouteMap(selectedRoute, plan.depot, parcelsById) : null,
    unassignedRows: plan ? buildUnassignedRows(plan, parcelsById) : NO_ITEMS,
    isStale: Boolean(plan) && (changedAfterCalc || isPlanStale(plan, parcels)),
    isReadOnly: date < todayIso(),
    courierTypes: typesQuery.data ?? NO_ITEMS,
    parcelForm,
    savedWarnings,
    isSaving: mutations.save.isPending,
    onEditUnassigned: (id) => setParcelForm({ parcel: parcelsById.get(id) ?? null }),
    onCloseForm: () => {
      setParcelForm(null);
      setSavedWarnings([]);
    },
    onSaveParcel: (values) => mutations.save.mutate({ id: parcelForm?.parcel?.id, values }),
    parcelToDelete,
    isDeleting: mutations.remove.isPending,
    onAskDelete: (id) => setParcelToDelete(parcelsById.get(id) ?? null),
    onCancelDelete: () => setParcelToDelete(null),
    onConfirmDelete: () => mutations.remove.mutate(parcelToDelete.id),
    parcelToReschedule,
    isRescheduling: mutations.reschedule.isPending,
    onAskReschedule: (id) => setParcelToReschedule(parcelsById.get(id) ?? null),
    onCancelReschedule: () => setParcelToReschedule(null),
    onConfirmReschedule: (newDate) =>
      mutations.reschedule.mutate({ id: parcelToReschedule.id, newDate }),
    isRescheduleAllOpen,
    unassignedCount: plan?.unassigned.length ?? 0,
    isReschedulingAll: rescheduleAll.isPending,
    onAskRescheduleAll: () => setIsRescheduleAllOpen(true),
    onCancelRescheduleAll: () => setIsRescheduleAllOpen(false),
    onConfirmRescheduleAll: (newDate) =>
      rescheduleAll.mutate({
        ids: (plan?.unassigned ?? []).map((item) => item.parcelId),
        newDate,
      }),
    flashing,
    announcement,
  };
}
