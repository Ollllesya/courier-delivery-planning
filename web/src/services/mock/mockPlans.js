import { isPlanInProgress } from '@/domain/plan';
import { todayIso } from '@/shared/format/date';
import { buildPlanWorkbookBlob } from '../excel/exportPlan';
import { AppError } from '@/shared/lib/errors';
import { uk } from '@/shared/i18n/uk';
import { getState, updateState } from './db';
import { couriersOn } from './mockCouriers';
import { buildPlan } from './mockPlanner';
import { simulateRequest } from './mockNetwork';

const PLANNABLE = ['new', 'assigned'];

function calculatePlan(date, costWeight) {
  const state = getState();
  const { parcels, courierTypes, depot } = state;
  const couriers = couriersOn(date);
  if (!depot?.address) throw new AppError('depotNotConfigured', uk.errors.depotNotConfigured);
  if (date < todayIso()) throw new AppError('planDateInPast', uk.errors.planInPast);
  const existing = state.plans[date];
  if (
    existing &&
    isPlanInProgress(
      existing,
      parcels.filter((p) => p.date === date),
    )
  )
    throw new AppError('planInProgress', uk.errors.planInProgress);
  const dayParcels = parcels.filter((p) => p.date === date && PLANNABLE.includes(p.status));
  if (dayParcels.length === 0) throw new AppError('validation', uk.errors.noParcels);
  if (!couriers.some((c) => c.available)) throw new AppError('validation', uk.errors.noCouriers);

  const plan = buildPlan({
    date,
    parcels: dayParcels,
    couriers,
    courierTypes,
    depot,
    now: new Date(),
    costWeight,
  });
  const planned = new Set(
    plan.routes.flatMap((r) => r.trips.flatMap((t) => t.stops.map((s) => s.parcelId))),
  );
  updateState((state) => {
    state.plans[date] = plan;
    for (const parcel of state.parcels) {
      if (parcel.date === date && PLANNABLE.includes(parcel.status)) {
        parcel.status = planned.has(parcel.id) ? 'assigned' : 'new';
      }
    }
  });
  return plan;
}

async function exportPlan(planId, format) {
  if (format !== 'xlsx') throw new AppError('notImplemented', uk.export.pdfInMock);
  const { plans, parcels, couriers } = getState();
  const plan = Object.values(plans).find((p) => p.id === planId);
  if (!plan) throw new AppError('notFound', uk.errors.planNotFound);
  const blob = await buildPlanWorkbookBlob({
    plan,
    parcels: parcels.filter((p) => p.date === plan.date),
    couriers,
  });
  return { blob, fileName: `plan-${plan.date}.xlsx` };
}

export const mockPlans = {
  getPlan: (date) => simulateRequest(() => getState().plans[date] ?? null),
  createPlan: (date, costWeight) => simulateRequest(() => calculatePlan(date, costWeight)),
  exportPlan: (planId, format) =>
    simulateRequest(() => exportPlan(planId, format), { clone: false }),
};
