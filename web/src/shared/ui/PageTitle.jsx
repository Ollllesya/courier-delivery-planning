import styles from './PageTitle.module.css';

export function PageTitle({ title, accent, subtitle, actions }) {
  return (
    <div className={styles.row}>
      <div className={styles.text}>
        <h1 className={styles.title}>
          {title}
          {accent ? <> <span className={styles.accent}>{accent}</span></> : null}
        </h1>
        {subtitle ? <p>{subtitle}</p> : null}
      </div>
      {actions ? <div className={styles.actions}>{actions}</div> : null}
    </div>
  );
}
