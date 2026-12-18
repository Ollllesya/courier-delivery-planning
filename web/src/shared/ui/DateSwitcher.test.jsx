import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import { DateSwitcher } from './DateSwitcher';

const setup = (props = {}) => {
  const handlers = {
    onChange: vi.fn(),
    onPrev: vi.fn(),
    onNext: vi.fn(),
    onToday: vi.fn(),
  };
  render(
    <DateSwitcher
      date="2026-12-05"
      minDate="2026-12-04"
      isToday={false}
      isPast={false}
      {...handlers}
      {...props}
    />,
  );
  return handlers;
};

describe('DateSwitcher', () => {
  it('показує дату з днем тижня й перемикає на попередній/наступний день та сьогодні', async () => {
    const user = userEvent.setup();
    const handlers = setup();
    expect(screen.getByText('пт, 5 грудня')).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Наступний день' }));
    await user.click(screen.getByRole('button', { name: 'Попередній день' }));
    await user.click(screen.getByRole('button', { name: 'Сьогодні' }));
    expect(handlers.onNext).toHaveBeenCalledTimes(1);
    expect(handlers.onPrev).toHaveBeenCalledTimes(1);
    expect(handlers.onToday).toHaveBeenCalledTimes(1);
  });

  it('на сьогодні стрілка «назад» і кнопка «Сьогодні» неактивні, календар має мінімум', () => {
    setup({ date: '2026-12-04', isToday: true });
    expect(screen.getByRole('button', { name: 'Попередній день' })).toBeDisabled();
    expect(screen.getByRole('button', { name: 'Сьогодні' })).toBeDisabled();
    expect(screen.getByLabelText('Обрати дату')).toHaveAttribute('min', '2026-12-04');
  });

  it('для минулої дати показує мітку «лише перегляд»', () => {
    setup({ date: '2026-12-01', isPast: true });
    expect(screen.getByText('Минула дата — лише перегляд')).toBeInTheDocument();
  });

  it('майбутню дату можна обрати в календарі', () => {
    const handlers = setup();
    const input = screen.getByLabelText('Обрати дату');
    input.value = '2026-12-10';
    input.dispatchEvent(new Event('input', { bubbles: true }));
    expect(handlers.onChange).toHaveBeenCalledWith('2026-12-10');
  });
});
