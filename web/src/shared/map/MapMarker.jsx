import { uk } from '@/shared/i18n/uk';
import { Icon } from '@/shared/ui/icons/Icon';
import styles from './MapMarker.module.css';

const DARK_TEXT_COLORS = ['--trip-2', '--trip-4', '--color-yellow'];

export function MapMarker({ marker, onSelect }) {
  const { kind, color, label, status, isSelected, title } = marker;
  const className = [styles.marker, styles[kind], isSelected ? styles.selected : ''].join(' ');
  const markerStyle = (variable) => ({
    '--marker-color': `var(${variable})`,
    '--marker-text': DARK_TEXT_COLORS.includes(variable) ? 'var(--color-primary)' : '#fff',
  });
  const content =
    kind === 'depot' ? (
      <Icon name="home" size={18} />
    ) : kind === 'numbered' ? (
      <>
        {label}
        {status === 'delivered' ? (
          <span className={`${styles.badge} ${styles.ok}`} title={uk.map.delivered}>
            <Icon name="check" size={9} />
          </span>
        ) : null}
        {status === 'failed' ? (
          <span className={`${styles.badge} ${styles.fail}`} title={uk.map.failed}>
            !
          </span>
        ) : null}
      </>
    ) : null;

  return onSelect ? (
    <button
      type="button"
      className={className}
      style={markerStyle(color)}
      aria-label={title}
      title={title}
      onClick={onSelect}
    >
      {content}
    </button>
  ) : (
    <span
      className={className}
      style={markerStyle(color)}
      role="img"
      aria-label={title}
      title={title}
    >
      {content}
    </span>
  );
}
