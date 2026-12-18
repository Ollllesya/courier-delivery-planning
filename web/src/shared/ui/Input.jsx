import { Field } from './Field';
import styles from './Input.module.css';

export function Input({ id, label, error, hint, ...rest }) {
  return (
    <Field id={id} label={label} error={error} hint={hint}>
      <input
        id={id}
        className={`${styles.input} ${error ? styles.invalid : ''}`}
        aria-invalid={error ? true : undefined}
        aria-describedby={error ? `${id}-error` : undefined}
        {...rest}
      />
    </Field>
  );
}
