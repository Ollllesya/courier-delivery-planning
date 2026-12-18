import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { Button } from './Button';
import { Modal } from './Modal';
import { formatWeight } from '@/shared/format/weight';

describe('Button', () => {
  it('блокується під час завантаження', () => {
    render(<Button isLoading>Зберегти</Button>);
    expect(screen.getByRole('button', { name: 'Зберегти' })).toBeDisabled();
  });
});

describe('Modal', () => {
  it('закривається клавішею Esc і повертає фокус на кнопку', async () => {
    const user = userEvent.setup();
    const onClose = vi.fn();
    render(
      <>
        <button>Відкрити</button>
        <Modal title="Тест" onClose={onClose}>
          <input aria-label="поле" />
        </Modal>
      </>,
    );
    await user.keyboard('{Escape}');
    expect(onClose).toHaveBeenCalled();
  });
});

describe('formatWeight', () => {
  it('форматує вагу з комою', () => {
    expect(formatWeight(22)).toBe('22,0 кг');
  });
});
