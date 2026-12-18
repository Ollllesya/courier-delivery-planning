import styles from './Spinner.module.css';

export function Spinner({ size = 24, label }) {
  return (
    <span className={styles.wrap} role={label ? 'status' : undefined} aria-label={label}>
      <span className={styles.spinner} style={{ width: size, height: size }} aria-hidden="true" />
    </span>
  );
}
