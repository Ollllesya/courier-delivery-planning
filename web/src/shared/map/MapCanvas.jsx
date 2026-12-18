import { lazy, Suspense, useState } from 'react';
import { hasGoogleMapsKey } from '@/services/maps/config';
import { uk } from '@/shared/i18n/uk';
import { Spinner } from '@/shared/ui/Spinner';
import { MapLegend } from './MapLegend';
import { SchematicMap } from './SchematicMap';
import styles from './MapCanvas.module.css';

const GoogleMapCanvas = lazy(() => import('./GoogleMapCanvas'));

export function MapCanvas({ markers, lines = [], legend = [], compact = false }) {
  const [googleFailed, setGoogleFailed] = useState(false);
  const [googleBusy, setGoogleBusy] = useState(false);
  const useGoogle = hasGoogleMapsKey && !googleFailed && !googleBusy;
  return (
    <div className={`${styles.frame} ${compact ? styles.compact : ''}`}>
      {useGoogle ? (
        <Suspense
          fallback={
            <div className={styles.loading}>
              <Spinner label={uk.common.loading} />
            </div>
          }
        >
          <GoogleMapCanvas
            markers={markers}
            lines={lines}
            onFail={() => setGoogleFailed(true)}
            onBusy={() => setGoogleBusy(true)}
          />
        </Suspense>
      ) : (
        <SchematicMap markers={markers} lines={lines} showCaption={!googleFailed && !googleBusy} />
      )}
      {googleFailed ? (
        <div className={styles.alert} role="alert">
          {uk.map.loadError}
        </div>
      ) : null}
      {legend.length > 0 ? <MapLegend items={legend} /> : null}
    </div>
  );
}
