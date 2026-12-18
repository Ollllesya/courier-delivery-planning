import { Icon } from './icons/Icon';
import { Spinner } from './Spinner';
import styles from './Button.module.css';

export function Button({
  variant = 'secondary',
  size = 'md',
  icon,
  isLoading = false,
  disabled = false,
  type = 'button',
  children,
  ...rest
}) {
  const className = [
    styles.button,
    styles[variant],
    size === 'sm' ? styles.sm : '',
    children ? '' : styles.iconOnly,
  ].join(' ');
  return (
    <button
      type={type}
      className={className}
      disabled={disabled || isLoading}
      aria-busy={isLoading || undefined}
      {...rest}
    >
      {isLoading ? <Spinner size={16} /> : icon ? <Icon name={icon} /> : null}
      {children}
    </button>
  );
}
