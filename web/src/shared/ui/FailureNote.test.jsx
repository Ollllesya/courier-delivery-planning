import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { FailureNote } from './FailureNote';

describe('FailureNote', () => {
  it('показує причину й короткий коментар без кнопки', () => {
    render(<FailureNote reason="Отримувач відмовився" comment="Не замовляв" />);
    expect(screen.getByText('Отримувач відмовився')).toBeVisible();
    expect(screen.getByText('Не замовляв')).toBeVisible();
    expect(screen.queryByRole('button')).not.toBeInTheDocument();
  });

  it('без коментаря показує лише причину', () => {
    render(<FailureNote reason="Адресу не знайдено" />);
    expect(screen.getByText('Адресу не знайдено')).toBeVisible();
  });

  it('довгий коментар розгортається кнопкою «Показати повністю»', async () => {
    const comment =
      'Дуже довгий коментар кур’єра про те, що сталося під час спроби доставки. '.repeat(2);
    const user = userEvent.setup();
    render(<FailureNote reason="Інша причина" comment={comment} />);
    const button = screen.getByRole('button', { name: 'Показати повністю' });
    expect(button).toHaveAttribute('aria-expanded', 'false');
    await user.click(button);
    expect(screen.getByRole('button', { name: 'Згорнути' })).toHaveAttribute(
      'aria-expanded',
      'true',
    );
    expect(screen.getByText(comment.trim())).toBeVisible();
  });
});
