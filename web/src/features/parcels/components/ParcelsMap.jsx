import { uk } from '@/shared/i18n/uk';
import { MapCanvas } from '@/shared/map/MapCanvas';
import { PARCEL_LEGEND } from '../parcelMapData';
import styles from './ParcelsMap.module.css';

export function ParcelsMap({ markers }) {
  const hasDepot = markers.some((marker) => marker.kind === 'depot');
  const legend = hasDepot ? PARCEL_LEGEND : PARCEL_LEGEND.filter((item) => item.kind !== 'depot');
  return (
    <section className={styles.card} aria-label={uk.map.parcelsTitle}>
      <div className={styles.body}>
        <MapCanvas markers={markers} legend={legend} />
        <div className={styles.label}>{uk.map.parcelsTitle}</div>
      </div>
    </section>
  );
}
