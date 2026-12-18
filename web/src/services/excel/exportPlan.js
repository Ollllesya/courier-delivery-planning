import { summarizePlan } from '@/domain/plan';
import { failureReasonLabel, priorityLabel } from '@/shared/format/parcelLabels';
import { formatDateLong } from '@/shared/format/date';
import { formatCoefficient, formatMoney, formatTenths } from '@/shared/format/number';
import { formatClock } from '@/shared/format/time';
import { uk } from '@/shared/i18n/uk';

const XLSX_MIME = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet';
const MAX_SHEET_NAME = 31;
const FORBIDDEN_IN_SHEET_NAME = /[\\/?*[\]:]/g;

function sheetName(fullName, used) {
  const base =
    fullName.replace(FORBIDDEN_IN_SHEET_NAME, ' ').trim().slice(0, MAX_SHEET_NAME) || 'Кур’єр';
  let name = base;
  for (let i = 2; used.has(name); i += 1) name = `${base.slice(0, MAX_SHEET_NAME - 3)} ${i}`;
  used.add(name);
  return name;
}

function addSummarySheet(workbook, plan, parcels, parcelsById) {
  const summary = summarizePlan(plan, parcels);
  const t = uk.export.summary;
  const sheet = workbook.addWorksheet(uk.export.summarySheet);
  sheet.columns = [{ width: 32 }, { width: 48 }];
  sheet.addRows([
    [t.date, formatDateLong(plan.date)],
    [t.createdAt, formatClock(plan.createdAt)],
    [t.workTime, '9:00–18:00'],
    [t.couriers, `${summary.couriersUsedTotal} з ${summary.availableCount}`],
    [t.parcels, `${summary.parcelsInPlan} з ${summary.parcelsTotal}`],
    [t.lastFinish, summary.lastFinishTime ?? '—'],
    [t.unassigned, summary.unassignedCount],
    [t.cost, formatMoney(summary.totalCost)],
    [t.avgTime, formatTenths(summary.avgDeliveryMinutes)],
    [
      t.weights,
      t.weightsValue(formatCoefficient(summary.costWeight), formatCoefficient(summary.timeWeight)),
    ],
  ]);
  if (plan.unassigned.length > 0) {
    sheet.addRow([]);
    sheet.addRow([uk.export.unassignedHeader]).font = { bold: true };
    for (const item of plan.unassigned) {
      const parcel = parcelsById.get(item.parcelId);
      const reason = uk.plan.reasons[item.reason];
      sheet.addRow([
        `${item.parcelId} · ${parcel?.address ?? ''}`,
        typeof reason === 'function' ? reason('') : reason,
      ]);
    }
  }
}

function addCourierSheet(workbook, route, name, parcelsById) {
  const c = uk.export.columns;
  const sheet = workbook.addWorksheet(name);
  sheet.columns = [
    { header: c.trip, width: 8 },
    { header: c.stop, width: 10 },
    { header: c.parcel, width: 12 },
    { header: c.address, width: 44 },
    { header: c.weight, width: 12 },
    { header: c.priority, width: 14 },
    { header: c.failure, width: 44 },
  ];
  sheet.getRow(1).font = { bold: true };
  for (const trip of route.trips) {
    for (const stop of trip.stops) {
      const parcel = parcelsById.get(stop.parcelId);
      sheet.addRow([
        trip.number,
        stop.order,
        stop.parcelId,
        parcel?.address ?? '',
        parcel?.weightKg ?? '',
        parcel ? priorityLabel(parcel.priority) : '',
        parcel?.status === 'failed'
          ? uk.parcels.failureNote(failureReasonLabel(parcel.failureReason), parcel.failureComment)
          : '',
      ]);
    }
  }
}

export async function buildPlanWorkbook({ plan, parcels, couriers }) {
  const { default: ExcelJS } = await import('exceljs');
  const workbook = new ExcelJS.Workbook();
  const parcelsById = new Map(parcels.map((p) => [p.id, p]));
  const couriersById = new Map(couriers.map((c) => [c.id, c]));
  addSummarySheet(workbook, plan, parcels, parcelsById);
  const used = new Set([uk.export.summarySheet]);
  for (const route of plan.routes) {
    const name = sheetName(couriersById.get(route.courierId)?.fullName ?? route.courierId, used);
    addCourierSheet(workbook, route, name, parcelsById);
  }
  return workbook;
}

export async function buildPlanWorkbookBlob(data) {
  const workbook = await buildPlanWorkbook(data);
  const buffer = await workbook.xlsx.writeBuffer();
  return new Blob([buffer], { type: XLSX_MIME });
}
