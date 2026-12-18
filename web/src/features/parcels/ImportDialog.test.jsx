import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { fireEvent, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { api } from '@/services/api';
import { ToastProvider } from '@/shared/ui/ToastProvider';
import { ImportDialog } from './components/ImportDialog';

vi.mock('@/services/api', () => ({
  api: { parseParcelsFile: vi.fn(), importParcels: vi.fn(), validateParcelFields: vi.fn() },
}));

const rows = [
  {
    row: 2,
    rawAddress: 'вул. Хрещатик',
    rawWeight: '2',
    values: { address: 'вул. Хрещатик' },
    errors: [],
  },
];

const renderDialog = () =>
  render(
    <QueryClientProvider
      client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}
    >
      <ToastProvider>
        <ImportDialog date="2026-10-07" onClose={() => {}} />
      </ToastProvider>
    </QueryClientProvider>,
  );

async function importFile() {
  const user = userEvent.setup();
  const { container } = renderDialog();
  const file = new File(['x'], 'p.xlsx');
  fireEvent.change(container.ownerDocument.querySelector('input[type="file"]'), {
    target: { files: [file] },
  });
  await user.click(await screen.findByRole('button', { name: 'Імпортувати 1 посилок' }));
}

beforeEach(() => {
  vi.resetAllMocks();
  api.parseParcelsFile.mockResolvedValue(rows);
});

describe('попередній перегляд', () => {
  it('помилка рядка — без префікса «рядок N:», а номер рядка є в окремому стовпці', async () => {
    api.parseParcelsFile.mockResolvedValue([
      {
        row: 17,
        rawAddress: 'вул. Лаврська, 15',
        rawWeight: 'два кг',
        values: null,
        errors: ['вага має бути числом'],
      },
    ]);
    const { container } = renderDialog();
    fireEvent.change(container.ownerDocument.querySelector('input[type="file"]'), {
      target: { files: [new File(['x'], 'p.xlsx')] },
    });
    expect(await screen.findByText('вага має бути числом')).toBeInTheDocument();
    expect(screen.queryByText(/рядок 17:/)).not.toBeInTheDocument();
    expect(screen.getByText('17')).toBeInTheDocument();
  });
});

describe('підсумок імпорту', () => {
  it('показує рядки з неточною адресою окремо від кількості пропущених', async () => {
    api.importParcels.mockResolvedValue({
      imported: 1,
      errors: [],
      warnings: [
        { row: 2, message: 'Адресу знайдено неточно — перевірте', code: 'addressApproximate' },
      ],
    });
    await importFile();
    expect(
      await screen.findByText(/Імпортовано посилок: 1. Не імпортовано рядків з помилками: 0./),
    ).toBeInTheDocument();
    expect(screen.getByText('Адресу знайдено неточно — перевірте:')).toBeInTheDocument();
    expect(screen.getByText('рядок 2: Адресу знайдено неточно — перевірте')).toBeInTheDocument();
  });

  it('ділить попередження на два списки: не знайдено (без координат) і неточно', async () => {
    api.importParcels.mockResolvedValue({
      imported: 3,
      errors: [],
      warnings: [
        { row: 3, message: 'Адресу знайдено неточно — перевірте', code: 'addressApproximate' },
        {
          row: 4,
          message: 'Адресу не знайдено — посилку додано без координат, у план не ввійде',
          code: 'addressNotFound',
        },
        {
          row: 5,
          message:
            'Адресу не вдалося визначити точно — виправте адресу (вкажіть вулицю й номер будинку)',
          code: 'addressNotFound',
        },
      ],
    });
    await importFile();
    expect(
      await screen.findByText(
        'Адресу не знайдено — посилку додано без координат, у план не ввійде:',
      ),
    ).toBeInTheDocument();
    expect(screen.getByText('Адресу знайдено неточно — перевірте:')).toBeInTheDocument();
    expect(screen.getByText(/^рядок 4: Адресу не знайдено/)).toBeInTheDocument();
    expect(screen.getByText(/^рядок 5: Адресу не вдалося визначити точно/)).toBeInTheDocument();
    expect(screen.getByText('рядок 3: Адресу знайдено неточно — перевірте')).toBeInTheDocument();
  });

  it('без попереджень блоку з перевіркою адрес немає', async () => {
    api.importParcels.mockResolvedValue({ imported: 1, errors: [], warnings: [] });
    await importFile();
    await screen.findByText(/Імпортовано посилок: 1/);
    expect(screen.queryByText(/Адресу знайдено неточно/)).not.toBeInTheDocument();
    expect(screen.queryByText(/Адресу не знайдено/)).not.toBeInTheDocument();
  });

  it('старий сервер без поля warnings не ламає підсумок', async () => {
    api.importParcels.mockResolvedValue({ imported: 1, errors: [] });
    await importFile();
    expect(await screen.findByText(/Імпортовано посилок: 1/)).toBeInTheDocument();
  });
});

describe('виправлення помилкових рядків', () => {
  const badRow = {
    row: 3,
    rawAddress: 'вул. Лаврська, 15',
    rawWeight: 'два кг',
    raw: {
      address: 'вул. Лаврська, 15',
      weight: 'два кг',
      length: '30',
      width: '20',
      height: '10',
      priority: '',
    },
    values: null,
    errors: ['вага має бути числом'],
  };

  async function openFixForm() {
    api.parseParcelsFile.mockResolvedValue([rows[0], badRow]);
    const user = userEvent.setup();
    const { container } = renderDialog();
    fireEvent.change(container.ownerDocument.querySelector('input[type="file"]'), {
      target: { files: [new File(['x'], 'p.xlsx')] },
    });
    await user.click(await screen.findByRole('button', { name: 'Виправити рядок 3' }));
    return user;
  }

  it('кнопка «Виправити» є лише біля рядка з помилкою; «Не імпортувати» немає', async () => {
    await openFixForm();
    expect(screen.queryByRole('button', { name: 'Виправити рядок 2' })).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /Не імпортувати/ })).not.toBeInTheDocument();
  });

  it('у формі поле з помилкою підсвічене, а виправлений рядок стає «виправлено» і йде в імпорт', async () => {
    api.validateParcelFields.mockResolvedValue({ valid: true, errors: [] });
    api.importParcels.mockResolvedValue({ imported: 2, errors: [], warnings: [] });
    const user = await openFixForm();
    const weight = screen.getByLabelText('Вага, кг');
    expect(weight).toHaveAttribute('aria-invalid', 'true');
    await user.clear(weight);
    await user.type(weight, '2');
    await user.click(screen.getByRole('button', { name: 'Зберегти' }));
    expect(await screen.findByText('виправлено')).toBeInTheDocument();
    expect(api.validateParcelFields).toHaveBeenCalledWith(
      expect.objectContaining({ address: 'вул. Лаврська, 15', weightKg: 2 }),
    );
    await user.click(screen.getByRole('button', { name: 'Імпортувати 2 посилок' }));
    await screen.findByText(/Імпортовано посилок: 2/);
    expect(api.importParcels).toHaveBeenCalledWith(expect.any(File), '2026-10-07', [
      expect.objectContaining({ row: 3, weightKg: 2 }),
    ]);
  });

  it('якщо сервер не прийняв виправлення, рядок лишається з помилкою', async () => {
    api.validateParcelFields.mockResolvedValue({
      valid: false,
      errors: [{ field: 'weightKg', message: 'Вага має бути більшою за нуль' }],
    });
    const user = await openFixForm();
    const weight = screen.getByLabelText('Вага, кг');
    await user.clear(weight);
    await user.type(weight, '2');
    await user.click(screen.getByRole('button', { name: 'Зберегти' }));
    expect(await screen.findByText('Вага має бути більшою за нуль')).toBeInTheDocument();
  });
});
