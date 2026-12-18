import { useEffect, useRef, useState } from 'react';
import { uk } from '@/shared/i18n/uk';
import { Icon } from '@/shared/ui/icons/Icon';
import styles from './UserMenu.module.css';

export function UserMenu({ initials, name, fullName, canResetDemo, onLogout, onResetDemo }) {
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

  return (
    <div className={styles.root} ref={rootRef}>
      <button
        type="button"
        className={styles.trigger}
        aria-haspopup="menu"
        aria-expanded={isOpen}
        aria-label={`${uk.userMenu.open}: ${fullName}`}
        onClick={() => setIsOpen((value) => !value)}
      >
        {name}
        <span className={styles.avatar}>{initials}</span>
      </button>
      {isOpen ? (
        <div className={styles.menu} role="menu">
          {canResetDemo ? (
            <button
              type="button"
              role="menuitem"
              className={styles.item}
              onClick={() => {
                setIsOpen(false);
                onResetDemo();
              }}
            >
              <Icon name="refresh" />
              {uk.userMenu.resetDemo}
            </button>
          ) : null}
          <button type="button" role="menuitem" className={styles.item} onClick={onLogout}>
            <Icon name="logout" />
            {uk.userMenu.logout}
          </button>
        </div>
      ) : null}
    </div>
  );
}
