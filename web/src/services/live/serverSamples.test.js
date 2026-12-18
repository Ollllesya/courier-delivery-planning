import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { isPlanInProgress, summarizePlan } from '@/domain/plan';
import { buildKpis, buildRouteMap } from '@/features/plan/planPresenter';
import { couriersApi } from './couriersApi';

const SAMPLES_DIR = resolve(process.cwd(), '../docs/samples');
const sample = (name) => JSON.parse(readFileSync(resolve(SAMPLES_DIR, name), 'utf8'));

beforeEach(() => vi.stubGlobal('fetch', vi.fn()));
afterEach(() => vi.unstubAllGlobals());

describe('відповіді сервера', () => {
  it('план: плитки рахуються без змін у domain', () => {
    const plan = sample('plan.json');
    const parcelIds = plan.routes.flatMap((r) =>
      r.trips.flatMap((t) => t.stops.map((s) => s.parcelId)),
    );
    const parcels = parcelIds.map((id) => ({ id, status: 'assigned' }));
    const summary = summarizePlan(plan, parcels);
    expect(summary.totalTripMinutes).toBe(plan.totalTripMinutes);
    expect(summary.parcelsInPlan).toBe(parcelIds.length);
    expect(buildKpis(summary).last.note).toContain('загалом');
    expect(summary.totalCost).toBe(plan.totalCost);
    expect(summary.avgDeliveryMinutes).toBe(plan.avgDeliveryMinutes);
    expect(plan.costWeight + plan.timeWeight).toBe(1);
    expect(buildKpis(summary).cost.value).not.toBe('—');
    expect(isPlanInProgress(plan, parcels)).toBe(false);
    expect(isPlanInProgress(plan, [{ id: parcelIds[0], status: 'delivered' }])).toBe(true);
  });

  it('типи кур’єрів: плоскі габарити стають вкладеними, коефіцієнт зберігається', async () => {
    const types = sample('courier-types.json');
    fetch.mockResolvedValue(
      new Response(JSON.stringify(types), { headers: { 'Content-Type': 'application/json' } }),
    );
    const result = await couriersApi.listCourierTypes();
    const car = result.find((t) => t.type === 'car');
    expect(car.maxParcelDimsCm).toEqual({ length: 120, width: 80, height: 60 });
    expect(car.detourFactor).toBe(1.4);
    expect(car.costPerCourier).toBe(400);
    expect(car.costPerHour).toBe(200);
  });

  it('відповідь створення кур’єра містить courier і credentials', () => {
    const created = sample('courier-created.json');
    expect(created.courier.accountStatus).toBe('pendingFirstLogin');
    expect(Object.keys(created.credentials).sort()).toEqual(['login', 'temporaryPassword']);
  });

  it('помилка 409 має code і message', () => {
    expect(sample('error-plan-in-progress.json')).toMatchObject({ code: 'planInProgress' });
  });

  it('рейс із path: ламана з сервера йде на карту без перетворень', () => {
    const trip = sample('trip-with-path.json');
    expect(trip.path.length).toBeGreaterThanOrEqual(2);
    expect(Object.keys(trip.path[0]).sort()).toEqual(['lat', 'lng']);
    const depot = { name: 'Склад', coordinate: trip.path[0] };
    const parcelsById = new Map(
      trip.stops.map((stop) => [
        stop.parcelId,
        { id: stop.parcelId, address: '—', status: 'assigned', coordinate: trip.path[1] },
      ]),
    );
    const { lines } = buildRouteMap({ trips: [trip] }, depot, parcelsById);
    expect(lines[0].coordinates).toBe(trip.path);
  });
});
