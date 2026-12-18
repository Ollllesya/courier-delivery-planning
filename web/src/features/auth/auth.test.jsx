import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { RequireAuth } from '@/app/RequireAuth';
import { api } from '@/services/api';
import { AppError } from '@/shared/lib/errors';
import { getInitials } from '@/shared/format/name';
import LoginPage from './LoginPage';
import { getToken } from './session';

vi.mock('@/services/api', () => ({ api: { login: vi.fn() } }));

const renderApp = (initialEntries) =>
  render(
    <QueryClientProvider
      client={new QueryClient({ defaultOptions: { mutations: { retry: false } } })}
    >
      <MemoryRouter initialEntries={initialEntries}>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route element={<RequireAuth />}>
            <Route path="/couriers" element={<div>Сторінка кур’єрів</div>} />
            <Route path="/parcels" element={<div>Сторінка посилок</div>} />
          </Route>
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  );

beforeEach(() => {
  sessionStorage.clear();
  vi.clearAllMocks();
});

describe('вхід', () => {
  it('кнопка неактивна, поки поля порожні', async () => {
    const user = userEvent.setup();
    renderApp(['/login']);
    const button = screen.getByRole('button', { name: 'Увійти' });
    expect(button).toBeDisabled();
    await user.type(screen.getByLabelText('Логін'), 'dispatcher');
    expect(button).toBeDisabled();
    await user.type(screen.getByLabelText('Пароль'), 'x');
    expect(button).toBeEnabled();
  });

  it('показує помилку невірного пароля', async () => {
    api.login.mockRejectedValue(new AppError('invalidCredentials', 'Невірний логін або пароль'));
    const user = userEvent.setup();
    renderApp(['/login']);
    await user.type(screen.getByLabelText('Логін'), 'a');
    await user.type(screen.getByLabelText('Пароль'), 'b');
    await user.click(screen.getByRole('button', { name: 'Увійти' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('Невірний логін або пароль');
    expect(getToken()).toBeNull();
  });

  it('перемикає видимість пароля', async () => {
    const user = userEvent.setup();
    renderApp(['/login']);
    expect(screen.getByLabelText('Пароль')).toHaveAttribute('type', 'password');
    await user.click(screen.getByRole('button', { name: 'Показати пароль' }));
    expect(screen.getByLabelText('Пароль')).toHaveAttribute('type', 'text');
  });

  it('після входу повертає на сторінку, з якої перенаправили', async () => {
    api.login.mockResolvedValue({
      accessToken: 't',
      user: { fullName: 'Олена Диспетчер', role: 'dispatcher' },
    });
    const user = userEvent.setup();
    renderApp(['/couriers']);
    await user.type(await screen.findByLabelText('Логін'), 'dispatcher');
    await user.type(screen.getByLabelText('Пароль'), 'dispatcher123');
    await user.click(screen.getByRole('button', { name: 'Увійти' }));
    await waitFor(() => expect(screen.getByText('Сторінка кур’єрів')).toBeInTheDocument());
    expect(getToken()).toBe('t');
  });
});

describe('RequireAuth', () => {
  it('пропускає з токеном', () => {
    sessionStorage.setItem('marshrut-token', 't');
    renderApp(['/parcels']);
    expect(screen.getByText('Сторінка посилок')).toBeInTheDocument();
  });
});

describe('getInitials', () => {
  it('бере перші літери імені й прізвища', () => {
    expect(getInitials('Олена Диспетчер')).toBe('ОД');
  });
});
