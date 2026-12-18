import styles from './Pill.module.css';

export function Pill({ tone = 'neutral', children, title }) {
  return (
    <span className={`${styles.pill} ${styles[tone]}`} title={title}>
      {children}
    </span>
  );
}
