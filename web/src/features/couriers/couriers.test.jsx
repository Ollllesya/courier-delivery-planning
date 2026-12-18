import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { api } from '@/services/api';
import { addDaysIso, todayIso } from '@/shared/format/date';
import { AppError } from '@/shared/lib/errors';
import { ToastProvider } from '@/shared/ui/ToastProvider';
import { PARAMS, makeCourier } from '@/domain/fixtures';
import CouriersPage from './CouriersPage';
import { depotRefetchInterval } from './useDepot';

vi.mock('@/services/api', () => ({
  api: {
    listCouriers: vi.fn(),
    listCourierTypes: vi.fn(),
    updateCourier: vi.fn(),
    setCourierAvailability: vi.fn(),
    createCourier: vi.fn(),
    deleteCourier: vi.fn(),
    updateCourierType: vi.fn(),
    getDepot: vi.fn(),
    updateDepot: vi.fn(),
    resetCourierPassword: vi.fn(),
  },
}));

const couriers = [
  makeCourier({ id: 'a', fullName: 'Андрієнко Андрій', type: 'car', available: true }),
  makeCourier({
    id: 'b',
    fullName: 'Борисенко Борис',
    type: 'bike',
    available: false,
    phone: '+380671112233',
  }),
];

const DEPOT = {
  configured: true,
  name: 'Сортувальний центр',
  address: 'вул. Хрещатик, 22',
  coordinate: { lat: 50.4501, lng: 30.5234 },
  graphStatus: 'ready',
  graphError: null,
};

const renderPage = (route = '/couriers') =>
  render(
    <MemoryRouter initialEntries={[route]}>
      <QueryClientProvider
        client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}
      >
        <ToastProvider>
          <CouriersPage />
        </ToastProvider>
      </QueryClientProvider>
    </MemoryRouter>,
  );

beforeEach(() => {
  vi.resetAllMocks();
  api.listCouriers.mockResolvedValue(couriers);
  api.listCourierTypes.mockResolvedValue(PARAMS);
  api.getDepot.mockResolvedValue(DEPOT);
});

describe('сторінка кур’єрів', () => {
  it('показує плитки «X з Y» і таблицю', async () => {
    renderPage();
    expect(await screen.findByText('Андрієнко Андрій')).toBeInTheDocument();
    expect(screen.getByText(/^Доступні на /).parentElement).toHaveTextContent('1 з 2');
    expect(api.listCouriers).toHaveBeenCalledWith(todayIso());
    expect(screen.getByText('Показано 2 з 2')).toBeInTheDocument();
  });

  it('перемикач відкочується і показує повідомлення, якщо запит не вдався', async () => {
    api.setCourierAvailability.mockRejectedValue(
      new AppError('network', 'Не вдалося з’єднатися з сервером'),
    );
    const user = userEvent.setup();
    renderPage();
    await screen.findByText('Андрієнко Андрій');
    const [firstSwitch] = screen.getAllByRole('switch');
    expect(firstSwitch).toBeChecked();
    await user.click(firstSwitch);
    expect(await screen.findByText('Не вдалося з’єднатися з сервером')).toBeInTheDocument();
    await waitFor(() => expect(screen.getAllByRole('switch')[0]).toBeChecked());
  });

  it('форма кур’єра показує помилки біля полів і блокує «Зберегти»', async () => {
    const user = userEvent.setup();
    renderPage();
    await screen.findByText('Андрієнко Андрій');
    await user.click(screen.getByRole('button', { name: 'Додати кур’єра' }));
    const dialog = screen.getByRole('dialog');
    const save = within(dialog).getByRole('button', { name: 'Зберегти' });
    expect(save).toBeDisabled();
    await user.type(within(dialog).getByLabelText('Телефон'), '123');
    await user.tab();
    expect(within(dialog).getByText('Телефон у форматі +380 XX XXX XX XX')).toBeInTheDocument();
    await user.type(within(dialog).getByLabelText('ПІБ'), 'Новий Кур’єр');
    await user.clear(within(dialog).getByLabelText('Телефон'));
    await user.type(within(dialog).getByLabelText('Телефон'), '+380 50 123 45 67');
    expect(save).toBeEnabled();
  });

  it('зберігає нового кур’єра з нормалізованим телефоном', async () => {
    api.createCourier.mockResolvedValue({
      courier: makeCourier({ id: 'n' }),
      credentials: { login: '+380501234567', temporaryPassword: 'K7m-29xQ' },
    });
    const user = userEvent.setup();
    renderPage();
    await screen.findByText('Андрієнко Андрій');
    await user.click(screen.getByRole('button', { name: 'Додати кур’єра' }));
    const dialog = screen.getByRole('dialog');
    await user.type(within(dialog).getByLabelText('ПІБ'), 'Новий Кур’єр');
    await user.type(within(dialog).getByLabelText('Телефон'), '+380 50 123 45 67');
    await user.click(within(dialog).getByRole('button', { name: 'Зберегти' }));
    await waitFor(() =>
      expect(api.createCourier).toHaveBeenCalledWith({
        fullName: 'Новий Кур’єр',
        phone: '+380501234567',
        type: 'car',
      }),
    );
  });

  it('після додавання показує логін і тимчасовий пароль, а після закриття — прибирає їх', async () => {
    api.createCourier.mockResolvedValue({
      courier: makeCourier({ id: 'n', accountStatus: 'pendingFirstLogin' }),
      credentials: { login: '+380501234567', temporaryPassword: 'K7m-29xQ' },
    });
    const user = userEvent.setup();
    renderPage();
    await screen.findByText('Андрієнко Андрій');
    await user.click(screen.getByRole('button', { name: 'Додати кур’єра' }));
    const form = screen.getByRole('dialog');
    await user.type(within(form).getByLabelText('ПІБ'), 'Новий Кур’єр');
    await user.type(within(form).getByLabelText('Телефон'), '+380 50 123 45 67');
    await user.click(within(form).getByRole('button', { name: 'Зберегти' }));
    const credentials = await screen.findByRole('dialog', { name: 'Обліковий запис створено' });
    expect(within(credentials).getByText('K7m-29xQ')).toBeInTheDocument();
    expect(within(credentials).getByText('+380501234567')).toBeInTheDocument();
    expect(
      within(credentials).getByText(/показується лише один раз і діє 7 днів/),
    ).toBeInTheDocument();
    await user.click(within(credentials).getByRole('button', { name: 'Готово' }));
    expect(screen.queryByText('K7m-29xQ')).not.toBeInTheDocument();
  });

  it('форма типу має поля вартості, показує помилки й надсилає їх у запиті', async () => {
    api.updateCourierType.mockResolvedValue(PARAMS[0]);
    const user = userEvent.setup();
    renderPage();
    await screen.findByText('Андрієнко Андрій');
    const panel = screen.getByRole('region', { name: 'Типи кур’єрів' });
    await user.click(within(panel).getByRole('button', { name: 'Редагувати' }));
    const dialog = screen.getByRole('dialog', { name: 'Параметри типу кур’єра' });
    const perCourier = within(dialog).getByLabelText('Вартість кур’єра на день, грн');
    const perHour = within(dialog).getByLabelText('Вартість години роботи, грн');
    expect([perCourier.value, perHour.value]).toEqual(['200', '120']);

    await user.clear(perHour);
    await user.type(perHour, '150,555');
    expect(
      within(dialog).getByText(
        'Введіть число від 0 до 1 000 000, не більше двох знаків після коми',
      ),
    ).toBeInTheDocument();
    expect(within(dialog).getByRole('button', { name: 'Зберегти' })).toBeDisabled();

    await user.clear(perHour);
    await user.type(perHour, '150,5');
    await user.clear(perCourier);
    await user.type(perCourier, '0');
    await user.click(within(dialog).getByRole('button', { name: 'Зберегти' }));
    await waitFor(() => expect(api.updateCourierType).toHaveBeenCalled());
    const [type, payload] = api.updateCourierType.mock.calls[0];
    expect(type).toBe('walk');
    expect(payload).toMatchObject({ costPerCourier: 0, costPerHour: 150.5 });
  });

  it('дубль телефону показується біля поля, а вікно лишається відкритим', async () => {
    api.createCourier.mockRejectedValue(
      new AppError('conflict', 'Кур’єр з таким номером уже існує'),
    );
    const user = userEvent.setup();
    renderPage();
    await screen.findByText('Андрієнко Андрій');
    await user.click(screen.getByRole('button', { name: 'Додати кур’єра' }));
    const form = screen.getByRole('dialog');
    await user.type(within(form).getByLabelText('ПІБ'), 'Новий Кур’єр');
    await user.type(within(form).getByLabelText('Телефон'), '+380 50 123 45 67');
    await user.click(within(form).getByRole('button', { name: 'Зберегти' }));
    expect(await within(form).findByText('Кур’єр з таким номером уже існує')).toBeInTheDocument();
  });

  it('скидання пароля: підтвердження, потім вікно з новим паролем', async () => {
    api.resetCourierPassword.mockResolvedValue({
      login: '+380501234567',
      temporaryPassword: 'Zx9-m4Rtp',
    });
    const user = userEvent.setup();
    renderPage();
    await screen.findByText('Андрієнко Андрій');
    await user.click(screen.getByRole('button', { name: 'Скинути пароль: Андрієнко Андрій' }));
    const confirm = screen.getByRole('dialog', { name: 'Скинути пароль?' });
    expect(within(confirm).getByText(/перестане діяти/)).toBeInTheDocument();
    await user.click(within(confirm).getByRole('button', { name: 'Скинути пароль' }));
    expect(await screen.findByText('Zx9-m4Rtp')).toBeInTheDocument();
    expect(api.resetCourierPassword).toHaveBeenCalledWith('a');
  });

  it('показує мітки стану облікового запису лише для неактивних', async () => {
    api.listCouriers.mockResolvedValue([
      makeCourier({ id: 'a', fullName: 'Перший', accountStatus: 'pendingFirstLogin' }),
      makeCourier({
        id: 'b',
        fullName: 'Другий',
        accountStatus: 'expired',
        phone: '+380671112233',
      }),
      makeCourier({ id: 'c', fullName: 'Третій', accountStatus: 'active', phone: '+380672223344' }),
    ]);
    renderPage();
    await screen.findByText('Перший');
    expect(screen.getByText('Очікує першого входу')).toBeInTheDocument();
    expect(screen.getByText('Пароль застарів')).toHaveAttribute('title', 'Скиньте пароль');
    expect(screen.getAllByText(/Очікує першого входу|Пароль застарів/)).toHaveLength(2);
  });

  it('фільтрує за типом', async () => {
    const user = userEvent.setup();
    renderPage();
    await screen.findByText('Андрієнко Андрій');
    await user.selectOptions(screen.getByLabelText('Тип'), 'bike');
    expect(screen.queryByText('Андрієнко Андрій')).not.toBeInTheDocument();
    expect(screen.getByText('Борисенко Борис')).toBeInTheDocument();
  });

  it('«Позначити всіх доступними» оновлює лише тих, хто недоступний', async () => {
    api.setCourierAvailability.mockResolvedValue([]);
    const user = userEvent.setup();
    renderPage();
    await screen.findByText('Андрієнко Андрій');
    await user.click(screen.getByRole('button', { name: 'Позначити всіх доступними' }));
    await waitFor(() => expect(api.setCourierAvailability).toHaveBeenCalledTimes(1));
    expect(api.setCourierAvailability).toHaveBeenCalledWith({
      date: todayIso(),
      courierIds: ['b'],
      available: true,
    });
  });

  it('доступність ставиться на дату з адреси, а не на сьогодні', async () => {
    const tomorrow = addDaysIso(todayIso(), 1);
    api.setCourierAvailability.mockResolvedValue([]);
    const user = userEvent.setup();
    renderPage(`/couriers?date=${tomorrow}`);
    await screen.findByText('Андрієнко Андрій');
    expect(api.listCouriers).toHaveBeenCalledWith(tomorrow);
    await user.click(screen.getAllByRole('switch')[1]);
    await waitFor(() => expect(api.setCourierAvailability).toHaveBeenCalled());
    expect(api.setCourierAvailability.mock.calls[0][0]).toMatchObject({
      date: tomorrow,
      courierIds: ['b'],
    });
  });

  it('минула дата — лише перегляд: перемикачі й масові кнопки неактивні', async () => {
    renderPage(`/couriers?date=${addDaysIso(todayIso(), -1)}`);
    await screen.findByText('Андрієнко Андрій');
    for (const toggle of screen.getAllByRole('switch')) expect(toggle).toBeDisabled();
    expect(screen.getByRole('button', { name: 'Позначити всіх доступними' })).toBeDisabled();
    expect(screen.getByRole('button', { name: 'Зняти позначки' })).toBeDisabled();
  });
});

describe('сортувальний центр', () => {
  const panel = () => screen.getByRole('region', { name: 'Сортувальний центр' });

  it('показує назву, адресу, координати і стан карти доріг', async () => {
    renderPage();
    expect(
      await within(await screen.findByRole('region', { name: 'Сортувальний центр' })).findByText(
        'вул. Хрещатик, 22',
      ),
    ).toBeInTheDocument();
    expect(
      within(panel()).getByText('Сортувальний центр', { selector: 'strong' }),
    ).toBeInTheDocument();
    expect(within(panel()).getByText(/Координати: 50,45010, 30,52340/)).toBeInTheDocument();
    expect(within(panel()).getByText('Карта доріг готова')).toBeInTheDocument();
  });

  it('без адреси центр не налаштовано: повідомлення й кнопка, жодних координат', async () => {
    api.getDepot.mockResolvedValue({ configured: false });
    renderPage();
    expect(
      await screen.findByText(
        'Вкажіть адресу сортувального центру — без неї не можна розрахувати план',
      ),
    ).toBeInTheDocument();
    expect(within(panel()).queryByText(/Координати/)).not.toBeInTheDocument();
    expect(within(panel()).queryByText('Карта доріг готова')).not.toBeInTheDocument();
    expect(within(panel()).getByRole('button', { name: 'Вказати адресу' })).toBeInTheDocument();
  });

  it('«Вказати адресу» відкриває ту саму форму', async () => {
    api.getDepot.mockResolvedValue({ configured: false });
    const user = userEvent.setup();
    renderPage();
    await user.click(await screen.findByRole('button', { name: 'Вказати адресу' }));
    expect(screen.getByRole('dialog')).toBeInTheDocument();
  });

  it('показує, що карта оновлюється, і текст помилки, якщо не вдалося', async () => {
    api.getDepot.mockResolvedValue({ ...DEPOT, graphStatus: 'updating' });
    const first = renderPage();
    expect(await screen.findByText('Оновлюється карта доріг…')).toBeInTheDocument();
    first.unmount();

    api.getDepot.mockResolvedValue({
      ...DEPOT,
      graphStatus: 'failed',
      graphError: 'Не вдалося завантажити карту доріг (OSError)',
    });
    renderPage();
    expect(await screen.findByText('Не вдалося оновити карту доріг')).toBeInTheDocument();
    expect(screen.getByText('Не вдалося завантажити карту доріг (OSError)')).toBeInTheDocument();
  });

  it('форма: зберігає назву й адресу, потім показує координати і точку на карті', async () => {
    api.updateDepot.mockResolvedValue({
      ...DEPOT,
      name: 'Новий центр',
      address: 'просп. Перемоги, 18',
      coordinate: { lat: 50.454549, lng: 30.465289 },
    });
    const user = userEvent.setup();
    renderPage();
    await user.click(
      await within(await screen.findByRole('region', { name: 'Сортувальний центр' })).findByRole(
        'button',
        { name: 'Змінити' },
      ),
    );
    const dialog = screen.getByRole('dialog', { name: 'Сортувальний центр' });
    const name = within(dialog).getByLabelText('Назва');
    const address = within(dialog).getByLabelText('Адреса');
    expect([name.value, address.value]).toEqual(['Сортувальний центр', 'вул. Хрещатик, 22']);
    await user.clear(name);
    await user.type(name, 'Новий центр');
    await user.clear(address);
    await user.type(address, 'просп. Перемоги, 18');
    await user.click(within(dialog).getByRole('button', { name: 'Зберегти' }));
    expect(api.updateDepot).toHaveBeenCalledWith({
      name: 'Новий центр',
      address: 'просп. Перемоги, 18',
    });
    const found = await screen.findByRole('dialog', { name: 'Адресу знайдено' });
    expect(within(found).getByText(/50,45455, 30,46529/)).toBeInTheDocument();
    expect(within(found).getByRole('img', { name: 'Новий центр' })).toBeInTheDocument();
    await user.click(within(found).getByRole('button', { name: 'Готово' }));
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
  });

  it('нерозпізнана адреса: помилка біля поля, вікно лишається відкритим', async () => {
    api.updateDepot.mockRejectedValue(
      new AppError(
        'depotAddressNotFound',
        'Не вдалося знайти координати цієї адреси. Перевірте адресу',
      ),
    );
    const user = userEvent.setup();
    renderPage();
    await user.click(
      await within(await screen.findByRole('region', { name: 'Сортувальний центр' })).findByRole(
        'button',
        { name: 'Змінити' },
      ),
    );
    const dialog = screen.getByRole('dialog', { name: 'Сортувальний центр' });
    await user.click(within(dialog).getByRole('button', { name: 'Зберегти' }));
    expect(
      await within(dialog).findByText('Не вдалося знайти координати цієї адреси. Перевірте адресу'),
    ).toBeInTheDocument();
    expect(screen.getByRole('dialog', { name: 'Сортувальний центр' })).toBeInTheDocument();
  });

  it('порожня адреса або задовга назва блокують «Зберегти»', async () => {
    const user = userEvent.setup();
    renderPage();
    await user.click(
      await within(await screen.findByRole('region', { name: 'Сортувальний центр' })).findByRole(
        'button',
        { name: 'Змінити' },
      ),
    );
    const dialog = screen.getByRole('dialog', { name: 'Сортувальний центр' });
    await user.clear(within(dialog).getByLabelText('Адреса'));
    expect(within(dialog).getByText('Вкажіть адресу (до 200 символів)')).toBeInTheDocument();
    expect(within(dialog).getByRole('button', { name: 'Зберегти' })).toBeDisabled();
    await user.type(within(dialog).getByLabelText('Адреса'), 'вул. Саксаганського, 41');
    expect(within(dialog).getByRole('button', { name: 'Зберегти' })).toBeEnabled();
    fireEvent.change(within(dialog).getByLabelText('Назва'), {
      target: { value: 'Н'.repeat(121) },
    });
    expect(within(dialog).getByRole('button', { name: 'Зберегти' })).toBeDisabled();
  });
});

describe('опитування стану графа', () => {
  const query = (graphStatus) => ({ state: { data: graphStatus ? { graphStatus } : undefined } });

  it('раз на 10 с лише поки карта оновлюється', () => {
    expect(depotRefetchInterval(query('updating'))).toBe(10_000);
    expect(depotRefetchInterval(query('ready'))).toBe(false);
    expect(depotRefetchInterval(query('failed'))).toBe(false);
    expect(depotRefetchInterval(query(null))).toBe(false);
  });
});
