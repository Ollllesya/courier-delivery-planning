import { NavLink, Outlet, useSearchParams } from 'react-router-dom';
import { addDaysIso } from '@/shared/format/date';
import { uk } from '@/shared/i18n/uk';
import { useSelectedDate } from '@/shared/lib/useSelectedDate';
import { DateSwitcher } from '@/shared/ui/DateSwitcher';
import { LogoMark } from '@/shared/ui/LogoMark';
import { UserMenu } from './UserMenu';
import { useUserMenu } from './useUserMenu';
import styles from './Layout.module.css';

const NAV_ITEMS = [
  { to: '/parcels', label: uk.nav.parcels },
  { to: '/couriers', label: uk.nav.couriers },
  { to: '/plan', label: uk.nav.plan },
];

export function Layout() {
  const userMenu = useUserMenu();
  const [searchParams] = useSearchParams();
  const date = searchParams.get('date');
  const search = date ? `?date=${date}` : '';
  const selected = useSelectedDate();

  return (
    <>
      <header className={`${styles.header} no-print`}>
        <div className={styles.row}>
          <div className={styles.logo}>
            <LogoMark size={38} />
            <span className={styles.logoText}>{uk.appName}</span>
          </div>
          <nav className={styles.nav} aria-label={uk.nav.main}>
            {NAV_ITEMS.map((item) => (
              <NavLink
                key={item.to}
                to={{ pathname: item.to, search }}
                className={({ isActive }) => `${styles.link} ${isActive ? styles.active : ''}`}
              >
                {item.label}
              </NavLink>
            ))}
          </nav>
          <div className={styles.right}>
            <DateSwitcher
              date={selected.date}
              minDate={selected.today}
              isToday={selected.isToday}
              isPast={selected.isPast}
              onChange={selected.setDate}
              onPrev={() => selected.setDate(addDaysIso(selected.date, -1))}
              onNext={() => selected.setDate(addDaysIso(selected.date, 1))}
              onToday={() => selected.setDate(selected.today)}
            />
            <UserMenu {...userMenu} />
          </div>
        </div>
      </header>
      <main className={styles.main}>
        <Outlet />
      </main>
    </>
  );
}
