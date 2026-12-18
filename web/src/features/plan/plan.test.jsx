import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { makeCourier, makeParcel } from '@/domain/fixtures';
import { todayIso } from '@/shared/format/date';
import { api } from '@/services/api';
import { ToastProvider } from '@/shared/ui/ToastProvider';
import { COST_WEIGHT_STORAGE_KEY } from './costWeight';
import PlanPage from './PlanPage';
import { buildShortageText } from './planPresenter';

vi.mock('@/services/api', () => ({
  api: {
    getPlan: vi.fn(),
    listParcels: vi.fn(),
    listCouriers: vi.fn(),
    getDepot: vi.fn(),
    createPlan: vi.fn(),
    listCourierTypes: vi.fn(),
    rescheduleParcel: vi.fn(),
    deleteParcel: vi.fn(),
    exportPlan: vi.fn(),
    capabilities: { pdfViaPrintPage: true },
  },
}));

const DATE = todayIso();
const depot = {
  configured: true,
  name: 'Сортувальний центр',
  coordinate: { lat: 50.45, lng: 30.52 },
};
const parcels = [
  makeParcel({ id: '1', address: 'вул. А, 1', status: 'delivered' }),
  makeParcel({
    id: '2',
    address: 'вул. Б, 2',
    status: 'failed',
    failureReason: 'refused',
    failureComment: 'Сказав, що не замовляв',
  }),
  makeParcel({ id: '3', address: 'вул. В, 3', status: 'assigned' }),
  makeParcel({ id: '4', address: 'вул. Сагайдачн, 4а', coordinate: null }),
];
const couriers = [makeCourier({ id: 'c1', fullName: 'Андрієнко Андрій', type: 'car' })];
const plan = {
  id: 'p',
  date: DATE,
  createdAt: `${DATE}T08:12:00`,
  totalTripMinutes: 4120,
  depot,
  couriersUsed: { walk: 0, bike: 0, car: 1 },
  availableCount: 1,
  routes: [
    {
      courierId: 'c1',
      finishTime: '12:30',
      trips: [
        {
          number: 1,
          start: '09:00',
          end: '12:30',
          stops: [
            { order: 1, parcelId: '1' },
            { order: 2, parcelId: '2' },
            { order: 3, parcelId: '3' },
          ],
        },
      ],
    },
  ],
  unassigned: [{ parcelId: '4', reason: 'addressNotRecognized' }],
  shortage: { walk: 0, bike: 2, car: 0 },
};

const renderPage = (date = DATE) =>
  render(
    <QueryClientProvider
      client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}
    >
      <ToastProvider>
        <MemoryRouter initialEntries={[`/plan?date=${date}`]}>
          <PlanPage />
        </MemoryRouter>
      </ToastProvider>
    </QueryClientProvider>,
  );

beforeEach(() => {
  vi.resetAllMocks();
  localStorage.clear();
  api.getPlan.mockResolvedValue(null);
  api.listParcels.mockResolvedValue(parcels);
  api.listCouriers.mockResolvedValue(couriers);
  api.getDepot.mockResolvedValue({ ...depot, graphStatus: 'ready', graphError: null });
  api.listCourierTypes.mockResolvedValue([]);
});

describe('сторінка плану без плану', () => {
  it('кнопка розрахунку неактивна без посилок', async () => {
    api.listParcels.mockResolvedValue([]);
    renderPage();
    expect(await screen.findByText('Додайте посилки на цю дату')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Розрахувати план' })).toBeDisabled();
  });

  it('кнопка розрахунку неактивна без доступних кур’єрів', async () => {
    api.listCouriers.mockResolvedValue([makeCourier({ available: false })]);
    renderPage();
    expect(await screen.findByText('Позначте доступних кур’єрів')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Розрахувати план' })).toBeDisabled();
  });

  it('запускає розрахунок і показує план', async () => {
    api.createPlan.mockResolvedValue(plan);
    const user = userEvent.setup();
    renderPage();
    await user.click(await screen.findByRole('button', { name: 'Розрахувати план' }));
    expect(api.createPlan).toHaveBeenCalledWith(DATE, 0.5);
    expect(
      await screen.findByText('Андрієнко Андрій', { selector: 'strong[class*="name"]' }),
    ).toBeInTheDocument();
  });
});

describe('центр без адреси', () => {
  it('кнопка неактивна з поясненням і посиланням на «Кур’єри»', async () => {
    api.getDepot.mockResolvedValue({ configured: false });
    renderPage();
    expect(
      await screen.findByText(
        'Вкажіть адресу сортувального центру — без неї не можна розрахувати план',
      ),
    ).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Розрахувати план' })).toBeDisabled();
    expect(screen.getByRole('link', { name: 'Перейти до налаштування' })).toHaveAttribute(
      'href',
      '/couriers',
    );
  });
});

describe('карта доріг і розрахунок', () => {
  it('поки карта доріг оновлюється, кнопка неактивна з поясненням з тексту помилки сервера', async () => {
    api.getDepot.mockResolvedValue({ ...depot, graphStatus: 'updating', graphError: null });
    renderPage();
    expect(
      await screen.findByText(
        'Оновлюється карта доріг для нового сортувального центру. Спробуйте за кілька хвилин',
      ),
    ).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Розрахувати план' })).toBeDisabled();
  });

  it('якщо оновлення не вдалося, розрахунок заблоковано з порадою зберегти адресу ще раз', async () => {
    api.getDepot.mockResolvedValue({
      ...depot,
      graphStatus: 'failed',
      graphError: 'Не вдалося завантажити карту доріг (OSError)',
    });
    renderPage();
    expect(await screen.findByText(/збережіть адресу центру ще раз/)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Розрахувати план' })).toBeDisabled();
  });

  it('коли карта готова, кнопка активна', async () => {
    renderPage();
    await screen.findByText('Система визначить мінімальну кількість кур’єрів і побудує маршрути.');
    expect(screen.getByRole('button', { name: 'Розрахувати план' })).toBeEnabled();
  });
});

describe('важливість вартості й часу', () => {
  const slider = () => screen.getByLabelText('Що важливіше');

  it('повзунок за замовчуванням 0,5 з підписами та значенням під ним', async () => {
    renderPage();
    await screen.findByRole('button', { name: 'Розрахувати план' });
    expect(slider()).toHaveValue('0.5');
    expect(screen.getByText('Нижча вартість')).toBeInTheDocument();
    expect(screen.getByText('Швидша доставка')).toBeInTheDocument();
    expect(screen.getByText('Коефіцієнт вартості 0,5 · коефіцієнт часу 0,5')).toBeInTheDocument();
  });

  it('обране значення йде в запит як costWeight і запам’ятовується', async () => {
    api.createPlan.mockResolvedValue(plan);
    const user = userEvent.setup();
    renderPage();
    await screen.findByRole('button', { name: 'Розрахувати план' });
    fireEvent.change(slider(), { target: { value: '0.7' } });
    expect(screen.getByText('Коефіцієнт вартості 0,7 · коефіцієнт часу 0,3')).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Розрахувати план' }));
    expect(api.createPlan).toHaveBeenCalledWith(DATE, 0.7);
    expect(localStorage.getItem(COST_WEIGHT_STORAGE_KEY)).toBe('0.7');
  });

  it('після перезавантаження повзунок стоїть на останньому обраному значенні', async () => {
    localStorage.setItem(COST_WEIGHT_STORAGE_KEY, '0.3');
    renderPage();
    await screen.findByRole('button', { name: 'Розрахувати план' });
    expect(slider()).toHaveValue('0.3');
    expect(screen.getByText('Коефіцієнт вартості 0,3 · коефіцієнт часу 0,7')).toBeInTheDocument();
  });

  it('несправне сховище не ламає сторінку: лишається 0,5', async () => {
    vi.spyOn(Storage.prototype, 'getItem').mockImplementation(() => {
      throw new Error('заборонено');
    });
    vi.spyOn(Storage.prototype, 'setItem').mockImplementation(() => {
      throw new Error('переповнено');
    });
    renderPage();
    await screen.findByRole('button', { name: 'Розрахувати план' });
    expect(slider()).toHaveValue('0.5');
    fireEvent.change(slider(), { target: { value: '0.9' } });
    expect(slider()).toHaveValue('0.9');
    vi.restoreAllMocks();
  });

  it('перерахунок: повзунок у вікні підтвердження, під час розрахунку кнопка «Розрахунок…»', async () => {
    const calm = parcels.map((p) => ({ ...p, status: p.coordinate ? 'assigned' : 'new' }));
    api.listParcels.mockResolvedValue(calm);
    api.getPlan.mockResolvedValue(plan);
    api.createPlan.mockReturnValue(new Promise(() => {}));
    const user = userEvent.setup();
    renderPage();
    await user.click(await screen.findByRole('button', { name: 'Перерахувати план' }));
    const dialog = screen.getByRole('dialog');
    fireEvent.change(within(dialog).getByLabelText('Що важливіше'), { target: { value: '0.2' } });
    await user.click(within(dialog).getByRole('button', { name: 'Замінити' }));
    expect(api.createPlan).toHaveBeenCalledWith(DATE, 0.2);
    const busy = await screen.findAllByRole('button', { name: 'Розрахунок…' });
    expect(busy.length).toBeGreaterThan(0);
    busy.forEach((button) => expect(button).toBeDisabled());
  });

  it('на сторінці плану видно, з якими коефіцієнтами його розраховано', async () => {
    api.getPlan.mockResolvedValue({ ...plan, costWeight: 0.7, timeWeight: 0.3 });
    renderPage();
    expect(
      await screen.findByText(/Коефіцієнт важливості вартості 0,7 · часу 0,3/),
    ).toBeInTheDocument();
  });

  it('для старого плану без коефіцієнтів підпис не показується', async () => {
    api.getPlan.mockResolvedValue(plan);
    renderPage();
    await screen.findByText('Залучено кур’єрів');
    expect(screen.queryByText(/Коефіцієнт важливості вартості \d/)).not.toBeInTheDocument();
  });
});

describe('сторінка плану з планом', () => {
  beforeEach(() => api.getPlan.mockResolvedValue(plan));

  it('показує плитки, банер нестачі, зупинки і не включені посилки', async () => {
    renderPage();
    expect(
      await screen.findByText(
        'Недостатньо кур’єрів: бракує 2 велосипедних. 1 посилка не ввійшла в план',
      ),
    ).toBeInTheDocument();
    expect(screen.getByText('Залучено кур’єрів').parentElement).toHaveTextContent('1 з 1');
    expect(screen.getByText('Посилок у плані').parentElement).toHaveTextContent(
      'доставлено 1 · не вдалося 1',
    );
    expect(screen.getByText('Адресу не розпізнано')).toBeInTheDocument();
    expect(screen.getByText('Не вдалося доставити')).toHaveAttribute(
      'title',
      'Отримувач відмовився',
    );
    expect(
      screen.getByText('Андрієнко Андрій', { selector: 'strong[class*="name"]' }).closest('button'),
    ).toHaveTextContent('1 рейс · 3 посилки');
  });

  it('у списку зупинок причина невдачі й коментар кур’єра видимі, а не лише в підказці', async () => {
    api.getPlan.mockResolvedValue(plan);
    renderPage();
    expect(await screen.findByText('Отримувач відмовився')).toBeVisible();
    expect(screen.getByText('Сказав, що не замовляв')).toBeVisible();
  });

  it('показує сумарний час у дорозі', async () => {
    renderPage();
    await screen.findByText('Залучено кур’єрів');
    expect(screen.getByText('Останній кур’єр завершує').parentElement).toHaveTextContent(
      '68 год 40 хв загалом',
    );
  });

  it('показує вартість плану і середній час доставки, а для старого плану — прочерк', async () => {
    api.getPlan.mockResolvedValue({ ...plan, totalCost: 10580, avgDeliveryMinutes: 239.7 });
    const { unmount } = renderPage();
    await screen.findByText('Залучено кур’єрів');
    expect(screen.getByText('Вартість плану, грн').parentElement).toHaveTextContent('10 580,00');
    expect(screen.getByText('Середній час доставки, хв').parentElement).toHaveTextContent('239,7');
    unmount();

    api.getPlan.mockResolvedValue(plan);
    renderPage();
    await screen.findByText('Залучено кур’єрів');
    expect(screen.getByText('Вартість плану, грн').parentElement).toHaveTextContent('—');
  });

  it('перерахунок неактивний з поясненням, коли кур’єри вже почали доставку', async () => {
    renderPage();
    expect(
      await screen.findAllByText('План уже виконується: кур’єри почали доставку'),
    ).not.toHaveLength(0);
    expect(screen.getByRole('button', { name: 'Перерахувати план' })).toBeDisabled();
  });

  it('перерахунок неактивний для дати в минулому', async () => {
    api.getPlan.mockResolvedValue({ ...plan, date: '2020-01-01' });
    renderPage('2020-01-01');
    expect(
      await screen.findAllByText('Дата в минулому: розрахунок плану неможливий'),
    ).not.toHaveLength(0);
    expect(screen.getByRole('button', { name: 'Перерахувати план' })).toBeDisabled();
  });

  it('показує причину «поза досяжністю» для unreachable', async () => {
    api.getPlan.mockResolvedValue({
      ...plan,
      unassigned: [{ parcelId: '4', reason: 'unreachable' }],
    });
    renderPage();
    expect(
      await screen.findByText('Адреса поза досяжністю для всіх типів кур’єрів'),
    ).toBeInTheDocument();
  });

  it('просить підтвердження перед заміною плану', async () => {
    api.listParcels.mockResolvedValue(parcels.map((p) => ({ ...p, status: 'assigned' })));
    api.createPlan.mockResolvedValue(plan);
    const user = userEvent.setup();
    renderPage();
    await user.click(await screen.findByRole('button', { name: 'Перерахувати план' }));
    expect(screen.getByText('Поточний план буде замінено.')).toBeInTheDocument();
    expect(api.createPlan).not.toHaveBeenCalled();
    await user.click(screen.getByRole('button', { name: 'Замінити' }));
    await waitFor(() => expect(api.createPlan).toHaveBeenCalledTimes(1));
  });
});

describe('buildShortageText', () => {
  it('склоняє типи і кількість посилок', () => {
    expect(buildShortageText({ shortage: { walk: 1, bike: 5, car: 0 } }, 5)).toBe(
      'Недостатньо кур’єрів: бракує 5 велосипедних, 1 пішохідного. 5 посилок не ввійшли в план',
    );
    expect(buildShortageText({ shortage: null }, 0)).toBeNull();
  });
});

describe('експорт', () => {
  it('«Експорт в Excel» запитує файл і скачує його', async () => {
    api.getPlan.mockResolvedValue(plan);
    api.exportPlan.mockResolvedValue({ blob: new Blob(['x']), fileName: 'plan-x.xlsx' });
    URL.createObjectURL = vi.fn(() => 'blob:x');
    URL.revokeObjectURL = vi.fn();
    vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => {});
    const user = userEvent.setup();
    renderPage();
    await user.click(await screen.findByRole('button', { name: 'Експорт' }));
    await user.click(screen.getByRole('menuitem', { name: 'Експорт в Excel' }));
    await waitFor(() => expect(api.exportPlan).toHaveBeenCalledWith('p', 'xlsx'));
    expect(URL.createObjectURL).toHaveBeenCalled();
  });
});

describe('дії з непризначеними посилками', () => {
  async function openPlan() {
    api.getPlan.mockResolvedValue(plan);
    const user = userEvent.setup();
    renderPage();
    await screen.findByText('Не ввійшли в план', { selector: 'h2' });
    return user;
  }

  it('для нерозпізнаної адреси є підказка й кнопка «Редагувати»', async () => {
    const user = await openPlan();
    expect(screen.getByText('Виправте дані посилки або видаліть її')).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Редагувати посилку 4' }));
    expect(await screen.findByText('Редагування посилки')).toBeInTheDocument();
  });

  it('переносить посилку на інший день і позначає план застарілим', async () => {
    api.rescheduleParcel.mockResolvedValue({});
    const user = await openPlan();
    expect(screen.queryByText(/Дані змінилися після розрахунку плану/)).not.toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Перенести посилку 4 на інший день' }));
    await user.click(await screen.findByRole('button', { name: 'Перенести' }));
    await waitFor(() => expect(api.rescheduleParcel).toHaveBeenCalledWith('4', expect.any(String)));
    expect(await screen.findByText(/Дані змінилися після розрахунку плану/)).toBeInTheDocument();
  });

  it('видаляє посилку лише після підтвердження', async () => {
    api.deleteParcel.mockResolvedValue(undefined);
    const user = await openPlan();
    await user.click(screen.getByRole('button', { name: 'Видалити посилку 4' }));
    expect(api.deleteParcel).not.toHaveBeenCalled();
    await user.click(await screen.findByRole('button', { name: 'Видалити', hidden: false }));
    await waitFor(() => expect(api.deleteParcel).toHaveBeenCalledWith('4'));
  });

  it('«Перенести всі непризначені» переносить кожну на обрану дату', async () => {
    api.rescheduleParcel.mockResolvedValue({});
    const user = await openPlan();
    await user.click(screen.getByRole('button', { name: 'Перенести всі непризначені на…' }));
    await user.click(await screen.findByRole('button', { name: 'Перенести всі' }));
    await waitFor(() => expect(api.rescheduleParcel).toHaveBeenCalledTimes(1));
    expect(api.rescheduleParcel).toHaveBeenCalledWith('4', expect.any(String));
  });
});
