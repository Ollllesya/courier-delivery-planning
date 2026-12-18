import { uk } from '@/shared/i18n/uk';
import { Button } from './Button';
import styles from './StateBlock.module.css';

export function ErrorState({ message = uk.errors.generic, onRetry }) {
  return (
    <div className={`${styles.block} ${styles.error}`} role="alert">
      <strong>{message}</strong>
      {onRetry ? <Button onClick={onRetry}>{uk.common.retry}</Button> : null}
    </div>
  );
}
