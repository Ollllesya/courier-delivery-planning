import { Field } from './Field';
import styles from './Input.module.css';

export function Select({ id, label, error, options, ...rest }) {
  return (
    <Field id={id} label={label} error={error}>
      <select
        id={id}
        className={`${styles.input} ${error ? styles.invalid : ''}`}
        aria-invalid={error ? true : undefined}
        aria-describedby={error ? `${id}-error` : undefined}
        {...rest}
      >
        {options.map((option) => (
          <option key={option.value} value={option.value}>
            {option.label}
          </option>
        ))}
      </select>
    </Field>
  );
}
