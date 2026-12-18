import { COURIER_TYPES } from '@/domain/models';
import { canDeleteParcel } from '@/domain/parcel';
import { formatDimensions } from '@/shared/format/dimensions';
import { formatMoney, formatTenths } from '@/shared/format/number';
import {
  failureReasonLabel,
  priorityLabel,
  priorityTone,
  statusLabel,
  statusTone,
} from '@/shared/format/parcelLabels';
import { pluralCategory, pluralize } from '@/shared/format/plural';
import { formatDuration } from '@/shared/format/time';
import { formatWeight } from '@/shared/format/weight';
import { uk } from '@/shared/i18n/uk';

const TRIP_COLORS = ['--trip-1', '--trip-2', '--trip-3', '--trip-4'];
const DEPOT_COLOR = '--color-yellow';
export const tripColor = (number) => TRIP_COLORS[(number - 1) % TRIP_COLORS.length];

const failureNote = (parcel) =>
  uk.parcels.failureNote(failureReasonLabel(parcel.failureReason), parcel.failureComment);

const markerTitle = (title, parcel) =>
  parcel.status === 'failed' ? `${title}. ${uk.parcels.failedMarker(failureNote(parcel))}` : title;

const stopsOf = (route) => route.trips.flatMap((trip) => trip.stops);
const tripsText = (route) => pluralize(route.trips.length, uk.plural.trip);
const parcelsText = (route) => pluralize(stopsOf(route).length, uk.plural.parcel);

const initialsOf = (fullName) =>
  fullName
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0].toUpperCase())
    .join('');

export function buildKpis(summary) {
  const { walk, bike, car } = summary.couriersUsed;
  return {
    couriers: {
      value: summary.couriersUsedTotal,
      total: summary.availableCount,
      note: uk.plan.kpi.couriersNote(car, bike, walk),
    },
    parcels: {
      value: summary.parcelsInPlan,
      total: summary.parcelsTotal,
      note: uk.plan.kpi.parcelsNote(summary.statusCounts.delivered, summary.statusCounts.failed),
    },
    last: {
      value: summary.lastFinishTime ?? '—',
      note: uk.plan.kpi.lastNote(
        pluralize(summary.lastCourierTripsCount, uk.plural.trip),
        formatDuration(summary.totalTripMinutes),
      ),
    },
    unassigned: { value: summary.unassignedCount, note: uk.plan.kpi.unassignedNote },
    cost: { value: formatMoney(summary.totalCost), note: uk.plan.kpi.costNote },
    avgTime: { value: formatTenths(summary.avgDeliveryMinutes), note: uk.plan.kpi.avgTimeNote },
  };
}

export function buildShortageText(plan, unassignedCount) {
  if (!plan.shortage) return null;
  const missing = COURIER_TYPES.filter((type) => plan.shortage[type] > 0)
    .map((type) => {
      const count = plan.shortage[type];
      const form = pluralCategory(count) === 'one' ? 'one' : 'many';
      return `${count} ${uk.plan.shortageType[type][form]}`;
    })
    .join(', ');
  const verb = pluralCategory(unassignedCount) === 'one' ? 'не ввійшла' : 'не ввійшли';
  return uk.plan.shortage(missing, pluralize(unassignedCount, uk.plural.parcel), verb);
}

export function buildCourierItems(plan, couriersById, parcelsById, selectedId) {
  return plan.routes.map((route) => {
    const stops = stopsOf(route);
    const done = stops.filter((s) => parcelsById.get(s.parcelId)?.status === 'delivered').length;
    const courier = couriersById.get(route.courierId);
    return {
      id: route.courierId,
      name: courier?.fullName ?? route.courierId,
      type: courier?.type ?? 'car',
      summary: uk.plan.courierSummary(tripsText(route), parcelsText(route)),
      finishText: uk.plan.finishAt(route.finishTime),
      progressText: uk.plan.courierProgress(done, stops.length),
      done,
      total: stops.length,
      initials: initialsOf(courier?.fullName ?? ''),
      typeText: uk.courierTypes[courier?.type ?? 'car'],
      progress: stops.length === 0 ? 0 : done / stops.length,
      isSelected: route.courierId === selectedId,
    };
  });
}

export function buildStopRows(route, parcelsById) {
  return route.trips.flatMap((trip) =>
    trip.stops.map((stop) => {
      const parcel = parcelsById.get(stop.parcelId);
      return {
        key: stop.parcelId,
        parcelId: stop.parcelId,
        tripText: uk.plan.trip(trip.number),
        stop: stop.order,
        address: parcel?.address ?? '—',
        weight: parcel ? formatWeight(parcel.weightKg) : '—',
        priorityText: parcel ? priorityLabel(parcel.priority) : '—',
        priorityTone: parcel ? priorityTone(parcel.priority) : 'neutral',
        status: parcel?.status ?? 'new',
        statusText: parcel ? statusLabel(parcel.status) : '—',
        statusTone: parcel ? statusTone(parcel.status) : 'neutral',
        failure:
          parcel?.status === 'failed'
            ? { reason: failureReasonLabel(parcel.failureReason), comment: parcel.failureComment }
            : null,
      };
    }),
  );
}

const FIXABLE_REASONS = ['addressNotRecognized', 'tooBigForAnyType', 'unreachable'];

export function buildUnassignedRows(plan, parcelsById) {
  return plan.unassigned.map((item) => {
    const parcel = parcelsById.get(item.parcelId);
    const reason = uk.plan.reasons[item.reason];
    return {
      key: item.parcelId,
      parcelId: item.parcelId,
      reason: item.reason,
      needsFix: FIXABLE_REASONS.includes(item.reason),
      canChange: Boolean(parcel) && canDeleteParcel(parcel),
      address: parcel?.address ?? '—',
      reasonText:
        typeof reason === 'function'
          ? reason(parcel ? formatDimensions(parcel.dimensionsCm) : '')
          : reason,
    };
  });
}

export function buildRouteMap(route, depot, parcelsById) {
  const lines = [];
  const markers = [
    {
      id: 'depot',
      coordinate: depot.coordinate,
      kind: 'depot',
      color: DEPOT_COLOR,
      title: depot.name,
    },
  ];
  for (const trip of route.trips) {
    const color = tripColor(trip.number);
    const stops = trip.stops
      .map((stop) => ({ stop, parcel: parcelsById.get(stop.parcelId) }))
      .filter((x) => x.parcel?.coordinate);
    const straight = [depot.coordinate, ...stops.map((x) => x.parcel.coordinate), depot.coordinate];
    lines.push({
      id: `trip-${trip.number}`,
      coordinates: trip.path?.length >= 2 ? trip.path : straight,
      color,
      isDashed: trip.number > 1,
    });
    for (const { stop, parcel } of stops) {
      markers.push({
        id: `stop-${stop.parcelId}`,
        coordinate: parcel.coordinate,
        kind: 'numbered',
        label: String(stop.order),
        color,
        status: parcel.status,
        title: markerTitle(uk.map.stopMarker(stop.order, parcel.address), parcel),
      });
    }
  }
  const legend = [
    ...route.trips.map((trip) => ({
      label: uk.plan.trip(trip.number),
      kind: trip.number > 1 ? 'dashed' : 'line',
      color: tripColor(trip.number),
    })),
    { label: uk.map.legendDepot, kind: 'depot', color: DEPOT_COLOR },
  ];
  return { markers, lines, legend };
}

export function buildRouteHeader(route) {
  return uk.plan.routeSummary(tripsText(route), parcelsText(route), route.finishTime);
}
