import { formatCoefficient } from '@/shared/format/number';
import { uk } from '@/shared/i18n/uk';
import styles from './CostWeightSlider.module.css';

export function CostWeightSlider({ id = 'cost-weight', value, onChange, disabled = false }) {
  const weights = uk.plan.weights.summary(
    formatCoefficient(value),
    formatCoefficient(Math.round((1 - value) * 10) / 10),
  );
  return (
    <div className={styles.slider}>
      <label htmlFor={id} className={styles.title}>
        {uk.plan.weights.title}
      </label>
      <div className={styles.row}>
        <span className={styles.end}>{uk.plan.weights.low}</span>
        <input
          id={id}
          className={styles.range}
          type="range"
          min="0"
          max="1"
          step="0.1"
          value={value}
          disabled={disabled}
          aria-valuetext={weights}
          onChange={(event) => onChange(event.target.value)}
        />
        <span className={styles.end}>{uk.plan.weights.fast}</span>
      </div>
      <p className={styles.value} aria-live="polite">
        {weights}
      </p>
    </div>
  );
}
