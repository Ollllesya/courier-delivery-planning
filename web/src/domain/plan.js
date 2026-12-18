import { timeToMinutes } from '@/shared/format/time';

export function summarizePlan(plan, parcels) {
  const byId = new Map(parcels.map((p) => [p.id, p]));
  const stopIds = plan.routes.flatMap((r) =>
    r.trips.flatMap((t) => t.stops.map((s) => s.parcelId)),
  );
  const statusCounts = { delivered: 0, failed: 0, inTransit: 0 };
  for (const id of stopIds) {
    const status = byId.get(id)?.status;
    if (status === 'delivered') statusCounts.delivered += 1;
    else if (status === 'failed') statusCounts.failed += 1;
    else statusCounts.inTransit += 1;
  }

  const last = plan.routes.reduce(
    (best, route) =>
      !best || timeToMinutes(route.finishTime) > timeToMinutes(best.finishTime) ? route : best,
    null,
  );
  const { walk, bike, car } = plan.couriersUsed;

  return {
    couriersUsed: plan.couriersUsed,
    couriersUsedTotal: walk + bike + car,
    availableCount: plan.availableCount,
    parcelsInPlan: stopIds.length,
    parcelsTotal: parcels.length,
    lastFinishTime: last?.finishTime ?? null,
    lastCourierTripsCount: last?.trips.length ?? 0,
    totalTripMinutes: plan.totalTripMinutes ?? 0,
    totalCost: plan.totalCost ?? null,
    avgDeliveryMinutes: plan.avgDeliveryMinutes ?? null,
    costWeight: plan.costWeight ?? null,
    timeWeight: plan.timeWeight ?? null,
    unassignedCount: plan.unassigned.length,
    shortageTotal: plan.shortage ? plan.shortage.walk + plan.shortage.bike + plan.shortage.car : 0,
    statusCounts,
  };
}

export function isPlanStale(plan, parcels) {
  const planned = new Set([
    ...plan.routes.flatMap((r) => r.trips.flatMap((t) => t.stops.map((s) => s.parcelId))),
    ...plan.unassigned.map((u) => u.parcelId),
  ]);
  return planned.size !== parcels.length || parcels.some((p) => !planned.has(p.id));
}

export function isPlanInProgress(plan, parcels) {
  const inPlan = new Set(
    plan.routes.flatMap((r) => r.trips.flatMap((t) => t.stops.map((s) => s.parcelId))),
  );
  return parcels.some(
    (p) => inPlan.has(p.id) && (p.status === 'delivered' || p.status === 'failed'),
  );
}
