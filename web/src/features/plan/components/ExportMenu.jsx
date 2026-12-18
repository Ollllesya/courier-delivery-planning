import { useEffect, useRef, useState } from 'react';
import { uk } from '@/shared/i18n/uk';
import { Button } from '@/shared/ui/Button';
import styles from './ExportMenu.module.css';

export function ExportMenu({ planExport }) {
  const [isOpen, setIsOpen] = useState(false);
  const rootRef = useRef(null);

  useEffect(() => {
    if (!isOpen) return undefined;
    const close = (event) => {
      if (event.type === 'keydown' && event.key !== 'Escape') return;
      if (event.type === 'mousedown' && rootRef.current?.contains(event.target)) return;
      setIsOpen(false);
    };
    document.addEventListener('mousedown', close);
    document.addEventListener('keydown', close);
    return () => {
      document.removeEventListener('mousedown', close);
      document.removeEventListener('keydown', close);
    };
  }, [isOpen]);

  const choose = (action) => {
    setIsOpen(false);
    action();
  };
  const isBusy = planExport.isExportingExcel || planExport.isExportingPdf;

  return (
    <div className={styles.root} ref={rootRef}>
      <Button
        icon="download"
        aria-haspopup="menu"
        aria-expanded={isOpen}
        isLoading={isBusy}
        disabled={planExport.isExportDisabled}
        onClick={() => setIsOpen((value) => !value)}
      >
        {uk.export.menu}
      </Button>
      {isOpen ? (
        <div className={styles.menu} role="menu">
          <button
            type="button"
            role="menuitem"
            className={styles.item}
            onClick={() => choose(planExport.onExportExcel)}
          >
            {uk.export.excel}
          </button>
          <button
            type="button"
            role="menuitem"
            className={styles.item}
            onClick={() => choose(planExport.onExportPdf)}
          >
            {uk.export.pdf}
          </button>
        </div>
      ) : null}
    </div>
  );
}
