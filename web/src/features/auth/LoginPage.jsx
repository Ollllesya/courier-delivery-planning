import { uk } from '@/shared/i18n/uk';
import { LogoMark } from '@/shared/ui/LogoMark';
import { LoginForm } from './components/LoginForm';
import { useLogin } from './useLogin';
import styles from './LoginPage.module.css';

export default function LoginPage() {
  const state = useLogin();
  return (
    <main className={styles.page}>
      <section className={styles.hero}>
        <LogoMark size={72} />
        <p className={styles.brand}>{uk.appName}</p>
        <p className={styles.heroText}>{uk.auth.heroSubtitle}</p>
      </section>
      <section className={styles.formSide}>
        <div className={styles.card}>
          <h1 className={styles.title}>{uk.pages.login.title}</h1>
          <p className={styles.subtitle}>{uk.auth.subtitle}</p>
          <LoginForm state={state} />
        </div>
      </section>
    </main>
  );
}
