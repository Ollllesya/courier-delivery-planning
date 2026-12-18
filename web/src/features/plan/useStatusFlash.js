import { useEffect, useRef, useState } from 'react';
import { STATUS_FLASH_MS } from '@/shared/config';
import { statusLabel } from '@/shared/format/parcelLabels';
import { uk } from '@/shared/i18n/uk';

export function useStatusFlash(statusById) {
  const previous = useRef(null);
  const [flashing, setFlashing] = useState(() => new Set());
  const [announcement, setAnnouncement] = useState('');

  useEffect(() => {
    const before = previous.current;
    previous.current = new Map(statusById);
    if (!before) return undefined;
    const changed = [...statusById].filter(
      ([id, status]) => before.has(id) && before.get(id) !== status,
    );
    if (changed.length === 0) return undefined;

    setFlashing(new Set(changed.map(([id]) => id)));
    setAnnouncement(
      changed.map(([id, status]) => uk.plan.statusChanged(id, statusLabel(status))).join('. '),
    );
    const timer = setTimeout(() => setFlashing(new Set()), STATUS_FLASH_MS);
    return () => clearTimeout(timer);
  }, [statusById]);

  return { flashing, announcement };
}
