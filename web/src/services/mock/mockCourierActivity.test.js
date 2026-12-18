import { beforeEach, describe, expect, it } from 'vitest';
import { applyCourierUpdate } from './mockCourierActivity';
import { getState, resetState, updateState } from './db';
import { couriersOn } from './mockCouriers';
import { buildPlan } from './mockPlanner';

const DATE = getState().demoDate;

function seedPlan() {
  const state = getState();
  const plan = buildPlan({
    date: DATE,
    parcels: state.parcels,
    couriers: couriersOn(DATE),
    courierTypes: state.courierTypes,
    depot: state.depot,
    now: new Date(),
  });
  const planned = new Set(
    plan.routes.flatMap((r) => r.trips.flatMap((t) => t.stops.map((s) => s.parcelId))),
  );
  updateState((s) => {
    s.plans[DATE] = plan;
    s.parcels.forEach((p) => {
      if (planned.has(p.id)) p.status = 'assigned';
    });
  });
  return plan;
}

beforeEach(() => resetState());

describe('applyCourierUpdate', () => {
  it('нічого не робить, якщо плану немає', () => {
    expect(applyCourierUpdate(DATE)).toBeNull();
  });

  it('доставляє посилку з першого рейсу кур’єра (random < 0.9)', () => {
    const plan = seedPlan();
    const firstTripIds = plan.routes.flatMap((r) => r.trips[0].stops.map((s) => s.parcelId));
    const updated = applyCourierUpdate(DATE, () => 0.1);
    expect(updated.status).toBe('delivered');
    expect(firstTripIds).toContain(updated.id);
  });

  it('позначає «не вдалося» з причиною (random ≥ 0.9)', () => {
    seedPlan();
    const updated = applyCourierUpdate(DATE, () => 0.95);
    expect(updated.status).toBe('failed');
    expect(updated.failureReason).toBeDefined();
    expect(updated.failureComment).toBeTruthy();
  });

  it('не чіпає вже доставлені й доходить до кінця без помилок', () => {
    seedPlan();
    const touched = new Set();
    for (let i = 0; i < 400; i += 1) {
      const updated = applyCourierUpdate(DATE, () => 0.1);
      if (!updated) break;
      expect(touched.has(updated.id)).toBe(false);
      touched.add(updated.id);
    }
    expect(applyCourierUpdate(DATE, () => 0.1)).toBeNull();
    expect(touched.size).toBeGreaterThan(0);
  });
});
