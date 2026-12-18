import { MapCanvas } from '@/shared/map/MapCanvas';
import styles from './RouteMap.module.css';

export function RouteMap({ name, summary, map }) {
  return (
    <div className={styles.body}>
      <MapCanvas markers={map.markers} lines={map.lines} legend={map.legend} />
      <div className={styles.label} title={`${name} · ${summary}`}>
        <strong>{name}</strong>
        <span>{summary}</span>
      </div>
    </div>
  );
}
