import { uk } from '@/shared/i18n/uk';
import { Field } from '@/shared/ui/Field';
import { Icon } from '@/shared/ui/icons/Icon';
import styles from './PasswordInput.module.css';

export function PasswordInput({ id, label, value, onChange, isVisible, onToggle }) {
  return (
    <Field id={id} label={label}>
      <div className={styles.wrap}>
        <input
          id={id}
          className={styles.input}
          type={isVisible ? 'text' : 'password'}
          value={value}
          autoComplete="current-password"
          onChange={(event) => onChange(event.target.value)}
        />
        <button
          type="button"
          className={styles.toggle}
          onClick={onToggle}
          aria-label={isVisible ? uk.auth.hidePassword : uk.auth.showPassword}
          aria-pressed={isVisible}
        >
          <Icon name={isVisible ? 'eyeOff' : 'eye'} />
        </button>
      </div>
    </Field>
  );
}
