import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { PARAMS, makeParcel } from '@/domain/fixtures';
import { api } from '@/services/api';
import { addDaysIso, todayIso } from '@/shared/format/date';
import { ToastProvider } from '@/shared/ui/ToastProvider';
import ParcelsPage from './ParcelsPage';

vi.mock('@/services/api', () => ({
  api: {
    listParcels: vi.fn(),
    listCourierTypes: vi.fn(),
    getPlan: vi.fn(),
    getDepot: vi.fn(),
    createParcel: vi.fn(),
    updateParcel: vi.fn(),
    deleteParcel: vi.fn(),
    rescheduleParcel: vi.fn(),
  },
}));

const parcels = [
  makeParcel({ id: '101', address: 'вул. Хрещатик, 1', priority: 'high' }),
  makeParcel({ id: '102', address: 'вул. Саксаганського, 5', weightKg: 12.5 }),
  makeParcel({ id: '103', address: 'вул. Сагайдачн, 4а', coordinate: null }),
  makeParcel({ id: '104', address: 'вул. Лаврська, 2', status: 'delivered' }),
];

const renderPage = () =>
  render(
    <QueryClientProvider
      client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}
    >
      <ToastProvider>
        <MemoryRouter initialEntries={['/parcels?date=2026-10-07']}>
          <ParcelsPage />
        </MemoryRouter>
      </ToastProvider>
    </QueryClientProvider>,
  );

beforeEach(() => {
  vi.resetAllMocks();
  api.listParcels.mockResolvedValue(parcels);
  api.listCourierTypes.mockResolvedValue(PARAMS);
  api.getPlan.mockResolvedValue(null);
  api.getDepot.mockResolvedValue({
    configured: true,
    name: 'Центр із сервера',
    address: 'вул. Хрещатик, 22',
    coordinate: { lat: 50.44, lng: 30.52 },
    graphStatus: 'ready',
    graphError: null,
  });
});

describe('сторінка посилок', () => {
  it('показує плитки з підсумками й форматовану вагу', async () => {
    renderPage();
    expect(await screen.findByText('101')).toBeInTheDocument();
    expect(screen.getByText('Посилок на день').parentElement).toHaveTextContent('4');
    expect(screen.getByText('Адреса не розпізнана').closest('button')).toHaveTextContent('1');
    expect(screen.getByText('12,5 кг')).toBeInTheDocument();
  });

  it('пошук за адресою працює із затримкою', async () => {
    const user = userEvent.setup();
    renderPage();
    await screen.findByText('101');
    await user.type(screen.getByLabelText('Пошук посилки'), 'саксаган');
    await waitFor(() => expect(screen.queryByText('101')).not.toBeInTheDocument());
    expect(screen.getByText('102')).toBeInTheDocument();
  });

  it('фільтрує за статусом і за плиткою нерозпізнаних адрес', async () => {
    const user = userEvent.setup();
    renderPage();
    await screen.findByText('101');
    await user.selectOptions(screen.getByLabelText('Статус'), 'delivered');
    expect(screen.getAllByRole('row')).toHaveLength(2);
    await user.selectOptions(screen.getByLabelText('Статус'), '');
    await user.click(screen.getByText('Адреса не розпізнана'));
    expect(screen.getByText('103')).toBeInTheDocument();
    expect(screen.queryByText('101')).not.toBeInTheDocument();
    expect(screen.getByText(/уточніть адресу/)).toBeInTheDocument();
  });

  it('кнопка видалення неактивна для посилки не зі статусом «нова»', async () => {
    renderPage();
    await screen.findByText('104');
    expect(screen.getByRole('button', { name: 'Видалити посилку 104' })).toBeDisabled();
    expect(screen.getByRole('button', { name: 'Видалити посилку 101' })).toBeEnabled();
  });

  it('форма показує помилки валідації і блокує «Зберегти»', async () => {
    const user = userEvent.setup();
    renderPage();
    await screen.findByText('101');
    await user.click(screen.getByRole('button', { name: 'Додати посилку' }));
    const dialog = screen.getByRole('dialog');
    const save = within(dialog).getByRole('button', { name: 'Зберегти' });
    expect(save).toBeDisabled();
    await user.type(within(dialog).getByLabelText('Вага, кг'), '1500');
    await user.tab();
    expect(within(dialog).getByText(/не більшою за 1000 кг/)).toBeInTheDocument();
  });

  it('зберігає нову посилку з датою зі сторінки', async () => {
    api.createParcel.mockResolvedValue({});
    const user = userEvent.setup();
    renderPage();
    await screen.findByText('101');
    await user.click(screen.getByRole('button', { name: 'Додати посилку' }));
    const dialog = screen.getByRole('dialog');
    await user.type(within(dialog).getByLabelText('Адреса'), 'вул. Лаврська, 15');
    await user.type(within(dialog).getByLabelText('Вага, кг'), '2,5');
    await user.type(within(dialog).getByLabelText('Довжина, см'), '20');
    await user.type(within(dialog).getByLabelText('Ширина, см'), '15');
    await user.type(within(dialog).getByLabelText('Висота, см'), '10');
    await user.click(within(dialog).getByRole('button', { name: 'Зберегти' }));
    await waitFor(() =>
      expect(api.createParcel).toHaveBeenCalledWith({
        address: 'вул. Лаврська, 15',
        weightKg: 2.5,
        dimensionsCm: { length: 20, width: 15, height: 10 },
        priority: 'medium',
        date: '2026-10-07',
      }),
    );
  });

  it('показує банер, якщо план застарів', async () => {
    api.getPlan.mockResolvedValue({
      routes: [],
      unassigned: [{ parcelId: '101', reason: 'notEnoughCouriers' }],
    });
    renderPage();
    expect(await screen.findByText(/Дані змінилися після розрахунку плану/)).toBeInTheDocument();
  });

  it('показує схематичну карту без ключа і вибирає рядок по натисканню на точку', async () => {
    const user = userEvent.setup();
    renderPage();
    await screen.findByText('101');
    expect(await screen.findByText(/Схематична карта/)).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: /Посилка 102/ }));
    expect(screen.getByText('102').closest('tr').className).toMatch(/selected/);
    expect(screen.queryByRole('button', { name: /Посилка 103/ })).not.toBeInTheDocument();
  });
});

describe('попередження геокодера після збереження', () => {
  it('неточну адресу збережено, форма лишається з попередженням і закривається по «Готово»', async () => {
    api.createParcel.mockResolvedValue({
      id: '200',
      warnings: ['Адресу знайдено неточно — перевірте'],
    });
    const user = userEvent.setup();
    renderPage();
    await screen.findByText('101');
    await user.click(screen.getByRole('button', { name: 'Додати посилку' }));
    const dialog = screen.getByRole('dialog');
    await user.type(within(dialog).getByLabelText('Адреса'), 'вул. Хрещатик');
    await user.type(within(dialog).getByLabelText('Вага, кг'), '2,5');
    await user.type(within(dialog).getByLabelText('Довжина, см'), '20');
    await user.type(within(dialog).getByLabelText('Ширина, см'), '15');
    await user.type(within(dialog).getByLabelText('Висота, см'), '10');
    await user.click(within(dialog).getByRole('button', { name: 'Зберегти' }));
    const saved = await screen.findByRole('dialog', { name: 'Посилку збережено' });
    expect(within(saved).getByText('Адресу знайдено неточно — перевірте')).toBeInTheDocument();
    expect(within(saved).getByText('вул. Хрещатик')).toBeInTheDocument();
    await user.click(within(saved).getByRole('button', { name: 'Готово' }));
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
  });

  it('без попереджень форма закривається одразу', async () => {
    api.createParcel.mockResolvedValue({ id: '201', warnings: [] });
    const user = userEvent.setup();
    renderPage();
    await screen.findByText('101');
    await user.click(screen.getByRole('button', { name: 'Додати посилку' }));
    const dialog = screen.getByRole('dialog');
    await user.type(within(dialog).getByLabelText('Адреса'), 'вул. Лаврська, 15');
    await user.type(within(dialog).getByLabelText('Вага, кг'), '2,5');
    await user.type(within(dialog).getByLabelText('Довжина, см'), '20');
    await user.type(within(dialog).getByLabelText('Ширина, см'), '15');
    await user.type(within(dialog).getByLabelText('Висота, см'), '10');
    await user.click(within(dialog).getByRole('button', { name: 'Зберегти' }));
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());
  });
});

describe('без розрахунку плану', () => {
  it('на сторінці «Посилки» немає кнопки «Розрахувати план»', async () => {
    renderPage();
    await screen.findByText('101');
    expect(screen.queryByRole('button', { name: 'Розрахувати план' })).not.toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Додати посилку' })).toBeInTheDocument();
  });
});

describe('карта без плану', () => {
  it('центрується на сортувальному центрі з GET /depot', async () => {
    renderPage();
    await screen.findByText('101');
    expect(await screen.findByRole('img', { name: 'Центр із сервера' })).toBeInTheDocument();
  });

  it('якщо центр не налаштовано, маркера центру на карті немає', async () => {
    api.getDepot.mockResolvedValue({ configured: false });
    renderPage();
    await screen.findByText('101');
    expect(screen.queryByRole('img', { name: 'Центр із сервера' })).not.toBeInTheDocument();
    expect(screen.queryByRole('img', { name: 'Сортувальний центр' })).not.toBeInTheDocument();
  });

  it('якщо запит центру не вдався, підставного центру на карті немає', async () => {
    api.getDepot.mockRejectedValue(new Error('немає зв’язку'));
    renderPage();
    await screen.findByText('101');
    expect(screen.queryByRole('img', { name: 'Сортувальний центр' })).not.toBeInTheDocument();
  });
});

describe('невдалі посилки', () => {
  const failed = makeParcel({
    id: '105',
    address: 'вул. Дарницька, 9',
    status: 'failed',
    failureReason: 'other',
    failureComment: 'Двері зачинені',
  });

  it('показує причину і коментар кур’єра у таблиці', async () => {
    api.listParcels.mockResolvedValue([...parcels, failed]);
    renderPage();
    expect(await screen.findByText('Інша причина')).toBeVisible();
    expect(screen.getByText('Двері зачинені')).toBeVisible();
  });

  it('переносить невдалу посилку на вибрану дату', async () => {
    api.listParcels.mockResolvedValue([...parcels, failed]);
    api.rescheduleParcel.mockResolvedValue({ ...failed, status: 'new' });
    const user = userEvent.setup();
    renderPage();
    await user.click(
      await screen.findByRole('button', { name: 'Перенести посилку 105 на іншу дату' }),
    );
    const dialog = screen.getByRole('dialog', { name: 'Перенести на іншу дату' });
    expect(within(dialog).getByLabelText('Нова дата')).toHaveValue(addDaysIso(todayIso(), 1));
    await user.click(within(dialog).getByRole('button', { name: 'Перенести' }));
    await waitFor(() =>
      expect(api.rescheduleParcel).toHaveBeenCalledWith('105', addDaysIso(todayIso(), 1)),
    );
  });

  it('кнопки перенесення немає для доставлених посилок', async () => {
    renderPage();
    await screen.findByText('104');
    expect(
      screen.queryByRole('button', { name: 'Перенести посилку 104 на іншу дату' }),
    ).not.toBeInTheDocument();
  });
});
