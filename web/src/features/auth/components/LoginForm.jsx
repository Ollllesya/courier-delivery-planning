import { uk } from '@/shared/i18n/uk';
import { Button } from '@/shared/ui/Button';
import { Input } from '@/shared/ui/Input';
import { PasswordInput } from './PasswordInput';
import styles from './LoginForm.module.css';

export function LoginForm({ state }) {
  return (
    <form className={styles.form} onSubmit={state.onSubmit} noValidate>
      <Input
        id="login"
        label={uk.auth.login}
        value={state.login}
        autoComplete="username"
        autoFocus
        onChange={(event) => state.onLoginChange(event.target.value)}
      />
      <PasswordInput
        id="password"
        label={uk.auth.password}
        value={state.password}
        onChange={state.onPasswordChange}
        isVisible={state.isPasswordVisible}
        onToggle={state.onTogglePassword}
      />
      {state.errorMessage ? (
        <p className={styles.error} role="alert">
          {state.errorMessage}
        </p>
      ) : null}
      <Button
        type="submit"
        variant="primary"
        disabled={state.isSubmitDisabled}
        isLoading={state.isLoading}
      >
        {uk.auth.submit}
      </Button>
    </form>
  );
}
