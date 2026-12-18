import styles from './StateBlock.module.css';

export function EmptyState({ title, text, action }) {
  return (
    <div className={styles.block}>
      <strong>{title}</strong>
      {text ? <p>{text}</p> : null}
      {action}
    </div>
  );
}
