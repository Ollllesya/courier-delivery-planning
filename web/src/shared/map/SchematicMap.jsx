import { uk } from '@/shared/i18n/uk';
import { MapMarker } from './MapMarker';
import { createProjector } from './projection';
import styles from './SchematicMap.module.css';

const STREETS = [
  'M0 30 L100 22',
  'M0 62 L100 70',
  'M0 85 L100 80',
  'M22 0 L30 100',
  'M55 0 L48 100',
  'M80 0 L88 100',
  'M0 45 C30 40 60 55 100 48',
];
const RIVER = 'M0 92 C25 80 40 96 65 84 S90 70 100 74';

export function SchematicMap({ markers, lines, showCaption = true }) {
  const all = [...markers.map((m) => m.coordinate), ...lines.flatMap((l) => l.coordinates)];
  const project = createProjector(all.length > 0 ? all : [{ lat: 0, lng: 0 }]);

  return (
    <div className={styles.map} role="group" aria-label={uk.map.ariaLabel}>
      <svg
        className={styles.canvas}
        viewBox="0 0 100 100"
        preserveAspectRatio="none"
        aria-hidden="true"
      >
        <path d={RIVER} className={styles.river} vectorEffect="non-scaling-stroke" />
        {STREETS.map((d) => (
          <path key={d} d={d} className={styles.street} vectorEffect="non-scaling-stroke" />
        ))}
        {lines.map((line) => (
          <polyline
            key={line.id}
            points={line.coordinates.map((c) => `${project(c).x},${project(c).y}`).join(' ')}
            fill="none"
            stroke={`var(${line.color})`}
            strokeWidth="3"
            strokeDasharray={line.isDashed ? '7 5' : undefined}
            strokeLinecap="round"
            strokeLinejoin="round"
            vectorEffect="non-scaling-stroke"
          />
        ))}
      </svg>
      {markers.map((marker) => {
        const { x, y } = project(marker.coordinate);
        return (
          <div
            key={marker.id}
            className={styles.position}
            style={{ left: `${x}%`, top: `${y}%`, zIndex: marker.isSelected ? 2 : 1 }}
          >
            <MapMarker marker={marker} onSelect={marker.onSelect} />
          </div>
        );
      })}
      {showCaption ? <span className={styles.caption}>{uk.map.schematicCaption}</span> : null}
    </div>
  );
}
