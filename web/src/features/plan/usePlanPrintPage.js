import { useEffect, useRef } from 'react';
import { useQuery } from '@tanstack/react-query';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { summarizePlan } from '@/domain/plan';
import { api } from '@/services/api';
import { formatDayMonth } from '@/shared/format/date';
import { formatClock } from '@/shared/format/time';
import { uk } from '@/shared/i18n/uk';
import { useSelectedDate } from '@/shared/lib/useSelectedDate';
import { buildKpis, buildStopRows, buildUnassignedRows } from './planPresenter';

const PRINT_DELAY_MS = 300;
const NO_ITEMS = [];

export function usePlanPrintPage() {
  const { date } = useSelectedDate();
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const planQuery = useQuery({ queryKey: ['plan', date], queryFn: () => api.getPlan(date) });
  const parcelsQuery = useQuery({
    queryKey: ['parcels', date],
    queryFn: () => api.listParcels(date),
  });
  const couriersQuery = useQuery({
    queryKey: ['couriers', date],
    queryFn: () => api.listCouriers(date),
  });

  const plan = planQuery.data ?? null;
  const parcels = parcelsQuery.data ?? NO_ITEMS;
  const couriers = couriersQuery.data ?? NO_ITEMS;
  const isReady = planQuery.isSuccess && parcelsQuery.isSuccess && couriersQuery.isSuccess;

  const shouldPrint = searchParams.get('print') === '1';
  const printed = useRef(false);
  useEffect(() => {
    if (!shouldPrint || !isReady || !plan || printed.current) return undefined;
    printed.current = true;
    const timer = setTimeout(() => window.print(), PRINT_DELAY_MS);
    return () => clearTimeout(timer);
  }, [shouldPrint, isReady, plan]);

  const parcelsById = new Map(parcels.map((p) => [p.id, p]));
  const couriersById = new Map(couriers.map((c) => [c.id, c]));
  const summary = plan ? summarizePlan(plan, parcels) : null;

  return {
    isLoading: !isReady,
    isError: planQuery.isError || parcelsQuery.isError || couriersQuery.isError,
    hasPlan: Boolean(plan),
    title: uk.export.print.title(formatDayMonth(date)),
    subtitle: plan ? uk.plan.subtitle(formatClock(plan.createdAt)) : '',
    kpis: summary ? buildKpis(summary) : null,
    sections: plan
      ? plan.routes.map((route) => {
          const courier = couriersById.get(route.courierId);
          return {
            id: route.courierId,
            name: courier?.fullName ?? route.courierId,
            type: courier?.type ?? 'car',
            finishText: uk.plan.finishAt(route.finishTime),
            rows: buildStopRows(route, parcelsById),
          };
        })
      : NO_ITEMS,
    unassignedRows: plan ? buildUnassignedRows(plan, parcelsById) : NO_ITEMS,
    onBack: () => navigate(`/plan?date=${date}`),
    onPrint: () => window.print(),
  };
}
