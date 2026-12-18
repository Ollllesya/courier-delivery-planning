import { beforeEach, describe, expect, it, vi } from 'vitest';
import { compatibleTypes } from '@/domain/compatibility';
import { summarizeCouriers } from '@/domain/courier';
import { summarizeParcels } from '@/domain/parcel';
import { addDaysIso, todayIso } from '@/shared/format/date';
import { getState, resetState, updateState } from './db';
import { geocode } from './geocode';
import { mockAuth } from './mockAuth';
import { couriersOn, mockCouriers } from './mockCouriers';
import { mockDepot } from './mockDepot';
import { mockImport } from './mockImport';
import { mockParcels } from './mockParcels';
import { mockPlans } from './mockPlans';
import { authApi } from '../live/authApi';
import { couriersApi } from '../live/couriersApi';
import { parcelsApi } from '../live/parcelsApi';
import { plansApi } from '../live/plansApi';

vi.mock('./mockNetwork', () => ({ simulateRequest: async (action) => action() }));

const newInput = (overrides = {}) => ({
  date: todayIso(),
  address: 'вул. Лаврська, 15',
  weightKg: 2,
  dimensionsCm: { length: 20, width: 15, height: 10 },
  priority: 'medium',
  ...overrides,
});

beforeEach(() => resetState());

describe('кур’єри в мок-режимі як на сервері', () => {
  it('створення повертає тимчасовий пароль у форматі XXX-XXXXX і мітку «Очікує першого входу»', async () => {
    const { courier, credentials } = await mockCouriers.createCourier({
      fullName: 'Новий Кур’єр',
      phone: '+380501234567',
      type: 'bike',
    });
    expect(credentials.login).toBe('+380501234567');
    expect(credentials.temporaryPassword).toMatch(/^[A-Za-z2-9]{3}-[A-Za-z2-9]{5}$/);
    expect(credentials.temporaryPassword).not.toMatch(/[0OolI1]/);
    expect(courier.accountStatus).toBe('pendingFirstLogin');
    expect(JSON.stringify(getState())).not.toContain(credentials.temporaryPassword);
  });

  it('дубль телефону — помилка conflict', async () => {
    const [first] = getState().couriers;
    await expect(
      mockCouriers.createCourier({ fullName: 'Хтось', phone: first.phone, type: 'car' }),
    ).rejects.toMatchObject({ code: 'conflict' });
  });

  it('скидання пароля повертає новий пароль і ставить мітку', async () => {
    const [first] = getState().couriers;
    const result = await mockCouriers.resetCourierPassword(first.id);
    expect(result.login).toBe(first.phone);
    expect(result.temporaryPassword).toMatch(/^.{3}-.{5}$/);
    expect(getState().couriers[0].accountStatus).toBe('pendingFirstLogin');
  });
});

describe('seed', () => {
  it('містить 30 кур’єрів: 12 авто, 10 вело, 8 пішки; 26 доступні', () => {
    const summary = summarizeCouriers(couriersOn(todayIso()));
    expect(summary.total).toBe(30);
    expect(summary.available).toBe(26);
    expect(Object.values(summary.byType).map((t) => t.total)).toEqual([12, 10, 8]);
  });

  it('містить 148 посилок, 12 пріоритетних, 2 нерозпізнані', () => {
    const summary = summarizeParcels(getState().parcels);
    expect(summary).toMatchObject({ count: 148, highPriorityCount: 12, unrecognizedCount: 2 });
    expect(
      getState().parcels.some((p) => p.address === 'вул. Сагайдачн, 4а' && p.coordinate === null),
    ).toBe(true);
  });

  it('має рівно одну посилку 150×40×40, що не підходить жодному типу', () => {
    const { parcels, courierTypes } = getState();
    const misfits = parcels.filter((p) => compatibleTypes(p, courierTypes).length === 0);
    expect(misfits).toHaveLength(1);
    expect(misfits[0].dimensionsCm).toEqual({ length: 150, width: 40, height: 40 });
  });
});

describe('geocode', () => {
  it('бере координату зі довідника seed', () => {
    const known = getState().parcels.find((p) => p.coordinate);
    expect(geocode(known.address)).toEqual(known.coordinate);
  });
  it('нерозпізнана: коротка адреса або без номера будинку', () => {
    expect(geocode('вул. 1')).toBeNull();
    expect(geocode('вулиця Лаврська')).toBeNull();
  });
  it('нова адреса дає детерміновану точку в межах Києва', () => {
    const a = geocode('вул. Лаврська, 15');
    expect(a).toEqual(geocode('вул. Лаврська, 15'));
    expect(a.lat).toBeGreaterThan(50.3);
    expect(a.lat).toBeLessThan(50.6);
    expect(a.lng).toBeGreaterThan(30.3);
    expect(a.lng).toBeLessThan(30.7);
  });
});

describe('mockParcels', () => {
  it('додає посилку з новим номером і координатою', async () => {
    const before = getState().nextParcelNumber;
    const parcel = await mockParcels.createParcel(newInput());
    expect(parcel.id).toBe(String(before));
    expect(parcel).toMatchObject({ status: 'new', city: 'Київ' });
    expect(parcel.coordinate).not.toBeNull();
    expect((await mockParcels.listParcels(todayIso())).some((p) => p.id === parcel.id)).toBe(true);
  });

  it('відхиляє некоректні дані', async () => {
    await expect(mockParcels.createParcel(newInput({ weightKg: 0 }))).rejects.toMatchObject({
      code: 'validation',
    });
  });

  it('змінює адресу з повторним геокодуванням', async () => {
    const parcel = await mockParcels.createParcel(newInput({ address: 'вул. Лаврська, 15' }));
    const updated = await mockParcels.updateParcel(parcel.id, { address: 'вул. Сагайдачн' });
    expect(updated.coordinate).toBeNull();
  });

  it('не дає видалити посилку не зі статусом «нова»', async () => {
    const id = getState().parcels[0].id;
    getState().parcels[0].status = 'delivered';
    await expect(mockParcels.deleteParcel(id)).rejects.toMatchObject({ code: 'conflict' });
  });

  it('зберігає зміни в localStorage і повертає seed після скидання', async () => {
    const parcel = await mockParcels.createParcel(newInput());
    expect(localStorage.getItem('marshrut-mock-db-v2')).toContain(parcel.address);
    await mockParcels.deleteParcel(parcel.id);
    resetState();
    expect(getState().parcels).toHaveLength(148);
  });
});

describe('mockCouriers', () => {
  it('доступність зберігається по днях: позначка на завтра не стирає позначку на сьогодні', async () => {
    const today = todayIso();
    const tomorrow = addDaysIso(today, 1);
    const [first] = getState().couriers;
    const wasAvailable = (await mockCouriers.listCouriers(today)).find(
      (c) => c.id === first.id,
    ).available;
    expect((await mockCouriers.listCouriers(tomorrow)).every((c) => !c.available)).toBe(true);
    await mockCouriers.setCourierAvailability({
      date: tomorrow,
      courierIds: [first.id],
      available: true,
    });
    const onTomorrow = await mockCouriers.listCouriers(tomorrow);
    expect(onTomorrow.find((c) => c.id === first.id).available).toBe(true);
    expect((await mockCouriers.listCouriers(today)).find((c) => c.id === first.id).available).toBe(
      wasAvailable,
    );
    await mockCouriers.setCourierAvailability({
      date: tomorrow,
      courierIds: [first.id],
      available: false,
    });
    expect(
      (await mockCouriers.listCouriers(tomorrow)).find((c) => c.id === first.id).available,
    ).toBe(false);
  });

  it('доступність на минулу дату змінити не можна', async () => {
    await expect(
      mockCouriers.setCourierAvailability({
        date: addDaysIso(todayIso(), -1),
        courierIds: [getState().couriers[0].id],
        available: true,
      }),
    ).rejects.toMatchObject({ code: 'dateInPast' });
  });

  it('відхиляє зайві значення параметрів типу', async () => {
    await expect(mockCouriers.updateCourierType('car', { speedKmh: 0 })).rejects.toMatchObject({
      code: 'validation',
    });
  });
});

describe('мок сортувального центру', () => {
  it('GET /depot має ті самі поля, що й сервер, а граф у моку завжди готовий', async () => {
    const depot = await mockDepot.getDepot();
    expect(depot).toMatchObject({
      configured: true,
      name: 'Сортувальний центр',
      address: 'майдан Незалежності, Київ',
      graphStatus: 'ready',
      graphError: null,
    });
    expect(depot.coordinate).toEqual({ lat: expect.any(Number), lng: expect.any(Number) });
  });

  it('центр без адреси: GET /depot — лише { configured: false }, розрахунок плану — помилка', async () => {
    updateState((state) => {
      state.depot = { ...state.depot, address: null };
    });
    expect(await mockDepot.getDepot()).toEqual({ configured: false });
    await expect(mockPlans.createPlan(todayIso(), 0.5)).rejects.toMatchObject({
      code: 'depotNotConfigured',
    });
  });

  it('PUT /depot геокодує адресу і зберігає новий центр', async () => {
    const saved = await mockDepot.updateDepot({ name: ' Новий ', address: 'вул. Хрещатик, 22' });
    expect(saved).toMatchObject({
      name: 'Новий',
      address: 'вул. Хрещатик, 22',
      graphStatus: 'ready',
    });
    expect((await mockDepot.getDepot()).name).toBe('Новий');
  });

  it('нерозпізнана адреса: depotAddressNotFound, центр не змінюється', async () => {
    const before = await mockDepot.getDepot();
    await expect(
      mockDepot.updateDepot({ name: 'Центр', address: 'Невідома вулиця' }),
    ).rejects.toMatchObject({ code: 'depotAddressNotFound' });
    expect(await mockDepot.getDepot()).toEqual(before);
  });

  it('порожня назва або задовга адреса — помилка валідації', async () => {
    await expect(
      mockDepot.updateDepot({ name: ' ', address: 'вул. Хрещатик, 22' }),
    ).rejects.toMatchObject({
      code: 'validation',
    });
    await expect(
      mockDepot.updateDepot({ name: 'Центр', address: 'а'.repeat(201) }),
    ).rejects.toMatchObject({ code: 'validation' });
  });
});

describe('мок-плани як на сервері', () => {
  it('розраховує план з сумарним часом у дорозі, що дорівнює сумі рейсів', async () => {
    const plan = await mockPlans.createPlan(todayIso());
    const minutes = (time) => Number(time.slice(0, 2)) * 60 + Number(time.slice(3));
    const sum = plan.routes
      .flatMap((r) => r.trips)
      .reduce((acc, trip) => acc + minutes(trip.end) - minutes(trip.start), 0);
    expect(plan.totalTripMinutes).toBe(sum);
    expect(plan.totalTripMinutes).toBeGreaterThan(0);
  });

  it('приймає costWeight і повертає його в плані разом із timeWeight', async () => {
    const plan = await mockPlans.createPlan(todayIso(), 0.7);
    expect([plan.costWeight, plan.timeWeight]).toEqual([0.7, 0.3]);
    const byDefault = await mockPlans.createPlan(todayIso());
    expect([byDefault.costWeight, byDefault.timeWeight]).toEqual([0.5, 0.5]);
  });

  it('забороняє перерахунок, коли кур’єри вже почали доставку', async () => {
    const plan = await mockPlans.createPlan(todayIso());
    const id = plan.routes[0].trips[0].stops[0].parcelId;
    getState().parcels.find((p) => p.id === id).status = 'delivered';
    await expect(mockPlans.createPlan(todayIso())).rejects.toMatchObject({
      code: 'planInProgress',
    });
  });

  it('забороняє розрахунок на минулу дату', async () => {
    await expect(mockPlans.createPlan('2020-01-01')).rejects.toMatchObject({
      code: 'planDateInPast',
    });
  });
});

describe('перенесення невдалої посилки', () => {
  it('посилка зникає з плану, стає «новою» на нову дату і очищає причину', async () => {
    const today = todayIso();
    const tomorrow = addDaysIso(today, 1);
    const plan = await mockPlans.createPlan(today);
    const id = plan.routes[0].trips[0].stops[0].parcelId;
    const parcel = getState().parcels.find((p) => p.id === id);
    Object.assign(parcel, { status: 'failed', failureReason: 'other', failureComment: 'Зачинено' });

    const moved = await mockParcels.rescheduleParcel(id, tomorrow);

    expect(moved).toMatchObject({ date: tomorrow, status: 'new' });
    expect(moved.failureReason).toBeUndefined();
    expect(moved.failureComment).toBeUndefined();
    const stops = getState().plans[today].routes.flatMap((r) => r.trips.flatMap((t) => t.stops));
    expect(stops.some((s) => s.parcelId === id)).toBe(false);
    expect((await mockParcels.listParcels(today)).some((p) => p.id === id)).toBe(false);
    expect((await mockParcels.listParcels(tomorrow)).some((p) => p.id === id)).toBe(true);
  });

  it('відхиляє минулу дату і посилку, яку вже доставлено', async () => {
    const parcel = getState().parcels[0];
    await expect(mockParcels.rescheduleParcel(parcel.id, '2020-01-01')).rejects.toMatchObject({
      code: 'validation',
    });
    parcel.status = 'delivered';
    await expect(
      mockParcels.rescheduleParcel(parcel.id, addDaysIso(todayIso(), 1)),
    ).rejects.toMatchObject({ code: 'conflict' });
  });
});

describe('mockAuth', () => {
  it('пускає dispatcher / dispatcher123 і відхиляє інших', async () => {
    const session = await mockAuth.login({ login: 'dispatcher', password: 'dispatcher123' });
    expect(session.user.role).toBe('dispatcher');
    await expect(mockAuth.login({ login: 'x', password: 'y' })).rejects.toMatchObject({
      code: 'invalidCredentials',
    });
  });
});

describe('відповідність контракту', () => {
  it('mock і live мають однаковий набір функцій', () => {
    const mockKeys = Object.keys({
      ...mockAuth,
      ...mockParcels,
      ...mockImport,
      ...mockCouriers,
      ...mockPlans,
    }).sort();
    const liveKeys = Object.keys({ ...authApi, ...parcelsApi, ...couriersApi, ...plansApi }).sort();
    expect(mockKeys).toEqual(liveKeys);
  });
});
