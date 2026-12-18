import { Icon } from './icons/Icon';
import styles from './Banner.module.css';

export function Banner({ tone = 'warning', children, action }) {
  return (
    <div className={`${styles.banner} ${styles[tone]}`} role="status">
      <Icon name="alert" size={18} />
      <span className={styles.text}>{children}</span>
      {action}
    </div>
  );
}
