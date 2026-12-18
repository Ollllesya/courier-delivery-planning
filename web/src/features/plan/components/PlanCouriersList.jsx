import { uk } from '@/shared/i18n/uk';
import styles from './PlanCouriersList.module.css';

const RING_RADIUS = 20;
const RING_LENGTH = 2 * Math.PI * RING_RADIUS;

function ProgressRing({ done, total, progress, label }) {
  return (
    <span className={styles.ring} role="img" aria-label={label}>
      <svg viewBox="0 0 52 52" width="52" height="52" aria-hidden="true">
        <circle cx="26" cy="26" r={RING_RADIUS} className={styles.ringTrack} />
        <circle
          cx="26"
          cy="26"
          r={RING_RADIUS}
          className={styles.ringValue}
          strokeDasharray={RING_LENGTH}
          strokeDashoffset={RING_LENGTH * (1 - progress)}
          transform="rotate(-90 26 26)"
        />
      </svg>
      <span className={styles.ringText}>
        {done}/{total}
      </span>
    </span>
  );
}

export function PlanCouriersList({ items, onSelect }) {
  return (
    <section aria-label={uk.plan.couriersTitle}>
      <ul className={styles.list}>
        {items.map((item) => (
          <li key={item.id} className={styles.cell}>
            <button
              type="button"
              className={`${styles.card} ${item.isSelected ? styles.selected : ''}`}
              aria-pressed={item.isSelected}
              aria-label={uk.plan.selectCourier(item.name)}
              onClick={() => onSelect(item.id)}
            >
              <span className={`${styles.avatar} ${styles[item.type]}`}>{item.initials}</span>
              <span className={styles.info}>
                <strong className={styles.name} title={item.name}>
                  {item.name}
                </strong>
                <span className={styles.meta} title={`${item.typeText} · ${item.summary}`}>
                  {item.typeText} · {item.summary} · {item.finishText}
                </span>
              </span>
              <ProgressRing
                done={item.done}
                total={item.total}
                progress={item.progress}
                label={item.progressText}
              />
            </button>
          </li>
        ))}
      </ul>
    </section>
  );
}
