import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { getToken, saveSession } from '@/features/auth/session';
import { API_URL } from '@/shared/config';
import { authApi } from './authApi';
import { couriersApi } from './couriersApi';
import { depotApi } from './depotApi';
import { parcelsApi } from './parcelsApi';
import { plansApi } from './plansApi';

const jsonResponse = (body, status = 200, headers = {}) =>
  new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json', ...headers },
  });

const lastCall = () => fetch.mock.calls.at(-1);

beforeEach(() => {
  vi.stubGlobal('fetch', vi.fn());
  sessionStorage.clear();
});
afterEach(() => vi.unstubAllGlobals());

describe('запити з токеном', () => {
  it('додають Authorization і розбирають JSON', async () => {
    saveSession({ accessToken: 'abc', user: { fullName: 'Д', role: 'dispatcher' } });
    fetch.mockResolvedValue(jsonResponse([{ id: '1' }]));
    expect(await parcelsApi.listParcels('2026-11-14')).toEqual([{ id: '1' }]);
    const [url, options] = lastCall();
    expect(url).toBe(`${API_URL}/parcels?date=2026-11-14`);
    expect(options.headers.Authorization).toBe('Bearer abc');
  });

  it('вхід надсилає логін і пароль JSON-ом', async () => {
    fetch.mockResolvedValue(jsonResponse({ accessToken: 't', user: {} }));
    await authApi.login({ login: 'dispatcher', password: 'p' });
    const [, options] = lastCall();
    expect(options.method).toBe('POST');
    expect(JSON.parse(options.body)).toEqual({ login: 'dispatcher', password: 'p' });
  });
});

describe('розрахунок плану', () => {
  it('надсилає date і costWeight у POST /plans', async () => {
    fetch.mockResolvedValue(jsonResponse({ id: 1 }));
    await plansApi.createPlan('2026-11-14', 0.7);
    const [url, options] = lastCall();
    expect(url).toBe(`${API_URL}/plans`);
    expect(options.method).toBe('POST');
    expect(JSON.parse(options.body)).toEqual({ date: '2026-11-14', costWeight: 0.7 });
  });

  it('без costWeight надсилає лише date (сервер візьме 0,5)', async () => {
    fetch.mockResolvedValue(jsonResponse({ id: 1 }));
    await plansApi.createPlan('2026-11-14');
    expect(JSON.parse(lastCall()[1].body)).toEqual({ date: '2026-11-14' });
  });
});

describe('сортувальний центр', () => {
  it('GET /depot повертає центр зі станом графа без перетворень', async () => {
    const depot = {
      name: 'Центр',
      address: 'вул. Хрещатик, 22',
      coordinate: { lat: 50.44, lng: 30.52 },
      graphStatus: 'updating',
      graphError: null,
    };
    fetch.mockResolvedValue(jsonResponse(depot));
    expect(await depotApi.getDepot()).toEqual(depot);
    expect(lastCall()[0]).toBe(`${API_URL}/depot`);
  });

  it('PUT /depot надсилає лише name і address', async () => {
    fetch.mockResolvedValue(jsonResponse({ name: 'Центр' }));
    await depotApi.updateDepot({ name: 'Центр', address: 'вул. Хрещатик, 22', зайве: 1 });
    const [url, options] = lastCall();
    expect(url).toBe(`${API_URL}/depot`);
    expect(options.method).toBe('PUT');
    expect(JSON.parse(options.body)).toEqual({ name: 'Центр', address: 'вул. Хрещатик, 22' });
  });

  it('422 depotAddressNotFound і 409 osmGraphUpdating дають AppError з кодом і текстом сервера', async () => {
    fetch.mockResolvedValue(
      jsonResponse({ code: 'depotAddressNotFound', message: 'Не вдалося знайти координати' }, 422),
    );
    await expect(depotApi.updateDepot({ name: 'Ц', address: 'x' })).rejects.toMatchObject({
      code: 'depotAddressNotFound',
      message: 'Не вдалося знайти координати',
    });
    fetch.mockResolvedValue(
      jsonResponse({ code: 'osmGraphUpdating', message: 'Оновлюється карта доріг' }, 409),
    );
    await expect(plansApi.createPlan('2026-11-14', 0.5)).rejects.toMatchObject({
      code: 'osmGraphUpdating',
      message: 'Оновлюється карта доріг',
    });
  });
});

describe('помилки', () => {
  it('повідомлення і код беруться з відповіді сервера (409 planInProgress)', async () => {
    const message = 'План уже виконується: кур’єри почали доставку. Перерахунок неможливий';
    fetch.mockResolvedValue(jsonResponse({ code: 'planInProgress', message }, 409));
    await expect(plansApi.createPlan('2026-11-14')).rejects.toMatchObject({
      name: 'AppError',
      code: 'planInProgress',
      message,
    });
  });

  it('помилка мережі → AppError network з українським текстом', async () => {
    fetch.mockRejectedValue(new TypeError('Failed to fetch'));
    await expect(couriersApi.listCouriers()).rejects.toMatchObject({
      code: 'network',
      message: 'Не вдалося з’єднатися з сервером',
    });
  });

  it('401 очищає сеанс і веде на сторінку входу', async () => {
    saveSession({ accessToken: 'old', user: {} });
    const assign = vi.fn();
    vi.stubGlobal('location', { assign });
    fetch.mockResolvedValue(jsonResponse({ code: 'unauthorized', message: 'x' }, 401));
    await expect(couriersApi.listCouriers()).rejects.toMatchObject({ code: 'unauthorized' });
    expect(getToken()).toBeNull();
    expect(assign).toHaveBeenCalledWith('/login');
  });

  it('невірний пароль під час входу не вважається завершенням сеансу', async () => {
    const assign = vi.fn();
    vi.stubGlobal('location', { assign });
    fetch.mockResolvedValue(
      jsonResponse({ code: 'unauthorized', message: 'Невірний логін або пароль' }, 401),
    );
    await expect(authApi.login({ login: 'x', password: 'y' })).rejects.toMatchObject({
      message: 'Невірний логін або пароль',
    });
    expect(assign).not.toHaveBeenCalled();
  });
});

describe('вихід', () => {
  it('надсилає POST /auth/logout з токеном і витримує відповідь 204', async () => {
    saveSession({ accessToken: 'abc', user: {} });
    fetch.mockResolvedValue(new Response(null, { status: 204 }));
    await expect(authApi.logout()).resolves.toBeUndefined();
    const [url, options] = lastCall();
    expect(url).toBe(`${API_URL}/auth/logout`);
    expect(options.method).toBe('POST');
    expect(options.headers.Authorization).toBe('Bearer abc');
  });
});

describe('імпорт Excel', () => {
  it('надсилає multipart з файлом, а дату — у параметрі запиту', async () => {
    fetch.mockResolvedValue(jsonResponse({ imported: 2, errors: [] }));
    const file = new File(['x'], 'parcels.xlsx');
    expect(await parcelsApi.importParcels(file, '2026-11-14')).toEqual({ imported: 2, errors: [] });
    const [url, options] = lastCall();
    expect(url).toBe(`${API_URL}/parcels/import?date=2026-11-14`);
    expect(options.body).toBeInstanceOf(FormData);
    expect(options.body.get('file')).toBe(file);
    expect(options.headers['Content-Type']).toBeUndefined();
  });
});

describe('плани', () => {
  it('404 «плану немає» — це null, а не помилка', async () => {
    fetch.mockResolvedValue(jsonResponse({ code: 'planNotFound', message: 'x' }, 404));
    expect(await plansApi.getPlan('2026-11-14')).toBeNull();
  });

  it('експорт повертає файл і назву з Content-Disposition', async () => {
    fetch.mockResolvedValue(
      new Response('pdf-bytes', {
        status: 200,
        headers: { 'Content-Disposition': 'attachment; filename="plan-2026-11-14.pdf"' },
      }),
    );
    const { blob, fileName } = await plansApi.exportPlan(7, 'pdf');
    expect(fileName).toBe('plan-2026-11-14.pdf');
    expect(await blob.text()).toBe('pdf-bytes');
    expect(lastCall()[0]).toBe(`${API_URL}/plans/7/export?format=pdf`);
  });
});

describe('кур’єри та посилки', () => {
  it('створення кур’єра повертає облікові дані з відповіді', async () => {
    const body = {
      courier: { id: 31 },
      credentials: { login: '+380501112233', temporaryPassword: 'K7m-29xQ' },
    };
    fetch.mockResolvedValue(jsonResponse(body, 201));
    expect(
      await couriersApi.createCourier({ fullName: 'Н', phone: '+380501112233', type: 'bike' }),
    ).toEqual(body);
  });

  it('кур’єри на дату: GET /couriers?date=', async () => {
    fetch.mockResolvedValue(jsonResponse([]));
    await couriersApi.listCouriers('2026-12-05');
    expect(lastCall()[0]).toBe(`${API_URL}/couriers?date=2026-12-05`);
  });

  it('доступність: POST /couriers/availability з датою', async () => {
    fetch.mockResolvedValue(jsonResponse([]));
    await couriersApi.setCourierAvailability({
      date: '2026-12-05',
      courierIds: [1, 2],
      available: true,
    });
    const [url, options] = lastCall();
    expect(url).toBe(`${API_URL}/couriers/availability`);
    expect(options.method).toBe('POST');
    expect(JSON.parse(options.body)).toEqual({
      date: '2026-12-05',
      courierIds: [1, 2],
      available: true,
    });
  });

  it('скидання пароля — POST без тіла', async () => {
    fetch.mockResolvedValue(
      jsonResponse({ login: '+380501112233', temporaryPassword: 'Zx9-m4Rt' }),
    );
    await couriersApi.resetCourierPassword(5);
    const [url, options] = lastCall();
    expect(url).toBe(`${API_URL}/couriers/5/reset-password`);
    expect(options.method).toBe('POST');
  });

  it('типи кур’єрів: плоскі габарити сервера ↔ вкладені maxParcelDimsCm сайту', async () => {
    const server = {
      type: 'car',
      speedKmh: 25,
      maxParcelWeightKg: 50,
      maxParcelLengthCm: 120,
      maxParcelWidthCm: 80,
      maxParcelHeightCm: 60,
      tripMaxWeightKg: 100,
      tripMaxVolumeL: 400,
      maxLegMinutes: 40,
      loadMinutes: 15,
      serviceMinutes: 6,
      detourFactor: 1.4,
    };
    fetch.mockResolvedValue(jsonResponse([server]));
    const [car] = await couriersApi.listCourierTypes();
    expect(car.maxParcelDimsCm).toEqual({ length: 120, width: 80, height: 60 });
    expect(car.detourFactor).toBe(1.4);

    fetch.mockResolvedValue(jsonResponse(server));
    await couriersApi.updateCourierType('car', {
      type: 'car',
      detourFactor: 1.5,
      maxParcelDimsCm: { length: 100, width: 70, height: 50 },
    });
    const [url, options] = lastCall();
    expect(url).toBe(`${API_URL}/courier-types/car`);
    expect(JSON.parse(options.body)).toEqual({
      detourFactor: 1.5,
      maxParcelLengthCm: 100,
      maxParcelWidthCm: 70,
      maxParcelHeightCm: 50,
    });
  });

  it('перенесення посилки — POST з новою датою', async () => {
    fetch.mockResolvedValue(jsonResponse({ id: '1', status: 'new' }));
    await parcelsApi.rescheduleParcel('1', '2026-11-15');
    const [url, options] = lastCall();
    expect(url).toBe(`${API_URL}/parcels/1/reschedule`);
    expect(JSON.parse(options.body)).toEqual({ date: '2026-11-15' });
  });
});
