import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { makeCourier, makeParcel } from '@/domain/fixtures';
import { api } from '@/services/api';
import PlanPrintPage from './PlanPrintPage';

vi.mock('@/services/api', () => ({
  api: { getPlan: vi.fn(), listParcels: vi.fn(), listCouriers: vi.fn() },
}));

const plan = {
  id: 'p',
  date: '2026-10-07',
  createdAt: '2026-10-07T08:12:00',
  depot: { name: 'СЦ', coordinate: { lat: 50.45, lng: 30.52 } },
  couriersUsed: { walk: 0, bike: 0, car: 1 },
  availableCount: 3,
  routes: [
    {
      courierId: 'c1',
      finishTime: '12:00',
      trips: [{ number: 1, start: '09:00', end: '12:00', stops: [{ order: 1, parcelId: '1' }] }],
    },
  ],
  unassigned: [],
  shortage: null,
};

const renderPage = (url) =>
  render(
    <QueryClientProvider
      client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}
    >
      <MemoryRouter initialEntries={[url]}>
        <PlanPrintPage />
      </MemoryRouter>
    </QueryClientProvider>,
  );

beforeEach(() => {
  vi.resetAllMocks();
  window.print = vi.fn();
  api.getPlan.mockResolvedValue(plan);
  api.listParcels.mockResolvedValue([makeParcel({ id: '1', address: 'вул. Хрещатик, 1' })]);
  api.listCouriers.mockResolvedValue([makeCourier({ id: 'c1', fullName: 'Андрієнко Андрій' })]);
});

describe('сторінка друку', () => {
  it('показує зведення і таблицю кур’єра без друку, якщо немає ?print=1', async () => {
    renderPage('/plan/print?date=2026-10-07');
    expect(await screen.findByText('вул. Хрещатик, 1')).toBeInTheDocument();
    expect(screen.getByText(/Андрієнко Андрій/)).toBeInTheDocument();
    expect(screen.getByText('План доставки на 7 жовтня')).toBeInTheDocument();
    expect(window.print).not.toHaveBeenCalled();
  });

  it('викликає друк один раз за ?print=1', async () => {
    renderPage('/plan/print?date=2026-10-07&print=1');
    await screen.findByText('вул. Хрещатик, 1');
    await waitFor(() => expect(window.print).toHaveBeenCalledTimes(1));
  });
});
