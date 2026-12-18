import { uk } from '@/shared/i18n/uk';
import { Banner } from '@/shared/ui/Banner';
import { Button } from '@/shared/ui/Button';
import { Modal } from '@/shared/ui/Modal';
import { useToast } from '@/shared/ui/toastContext';
import styles from './CredentialsDialog.module.css';

export function CredentialsDialog({ credentials, isReset, onClose }) {
  const toast = useToast();
  const t = uk.couriers.credentials;

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(
        t.copyText(credentials.login, credentials.temporaryPassword),
      );
      toast.success(t.copied);
    } catch {
      toast.error(t.copyFailed);
    }
  };

  return (
    <Modal
      title={isReset ? t.resetTitle : t.title}
      onClose={onClose}
      footer={
        <>
          <Button icon="file" onClick={handleCopy}>
            {t.copy}
          </Button>
          <Button variant="primary" onClick={onClose}>
            {t.done}
          </Button>
        </>
      }
    >
      <dl className={styles.list}>
        <div>
          <dt>{t.login}</dt>
          <dd className={styles.value}>{credentials.login}</dd>
        </div>
        <div>
          <dt>{t.password}</dt>
          <dd className={styles.value}>{credentials.temporaryPassword}</dd>
        </div>
      </dl>
      <Banner tone="warning">{t.warning}</Banner>
    </Modal>
  );
}
