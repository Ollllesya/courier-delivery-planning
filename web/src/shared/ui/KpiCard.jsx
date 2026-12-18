import styles from './KpiCard.module.css';

export function KpiCard({ label, value, total, note, tone = 'white', onClick }) {
  const content = (
    <>
      <span className={styles.label}>{label}</span>
      <span className={styles.value}>
        {value}
        {total !== undefined ? <small> з {total}</small> : null}
      </span>
      <span className={styles.note}>{note || ''}</span>
    </>
  );
  const className = `${styles.card} ${styles[tone]}`;
  return onClick ? (
    <button type="button" className={`${className} ${styles.clickable}`} onClick={onClick}>
      {content}
    </button>
  ) : (
    <div className={className}>{content}</div>
  );
}
