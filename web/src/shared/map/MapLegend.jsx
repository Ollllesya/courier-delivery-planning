import styles from './MapLegend.module.css';

export function MapLegend({ items }) {
  return (
    <ul className={styles.legend}>
      {items.map((item) => (
        <li key={item.label} className={styles.item}>
          <i
            className={`${styles.swatch} ${styles[item.kind]}`}
            style={{ '--legend-color': `var(${item.color})` }}
            aria-hidden="true"
          />
          {item.label}
        </li>
      ))}
    </ul>
  );
}
