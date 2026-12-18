import styles from './Card.module.css';

export function Card({ title, actions, children }) {
  return (
    <section className={styles.card}>
      {title || actions ? (
        <div className={styles.header}>
          {title ? <h2>{title}</h2> : <span />}
          {actions}
        </div>
      ) : null}
      {children}
    </section>
  );
}
