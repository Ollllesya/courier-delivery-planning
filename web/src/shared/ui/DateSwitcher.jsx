import { formatWeekdayDayMonth } from '@/shared/format/date';
import { uk } from '@/shared/i18n/uk';
import styles from './DateSwitcher.module.css';

export function DateSwitcher({
  date,
  minDate,
  isToday,
  isPast,
  onChange,
  onPrev,
  onNext,
  onToday,
}) {
  return (
    <div className={styles.root}>
      <div className={styles.switcher} role="group" aria-label={uk.dateSwitcher.label}>
        <button
          type="button"
          className={styles.arrow}
          onClick={onPrev}
          disabled={date <= minDate}
          aria-label={uk.dateSwitcher.prev}
        >
          ‹
        </button>
        <label className={styles.date}>
          <span aria-hidden="true">{formatWeekdayDayMonth(date)}</span>
          <input
            type="date"
            className={styles.input}
            value={date}
            min={minDate}
            aria-label={uk.dateSwitcher.pick}
            title={uk.dateSwitcher.pick}
            onChange={(event) => event.target.value && onChange(event.target.value)}
          />
        </label>
        <button
          type="button"
          className={styles.arrow}
          onClick={onNext}
          aria-label={uk.dateSwitcher.next}
        >
          ›
        </button>
      </div>
      <button type="button" className={styles.today} onClick={onToday} disabled={isToday}>
        {uk.dateSwitcher.today}
      </button>
      {isPast ? <span className={styles.past}>{uk.dateSwitcher.pastReadOnly}</span> : null}
    </div>
  );
}
