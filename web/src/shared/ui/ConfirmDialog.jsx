import { uk } from '@/shared/i18n/uk';
import { Button } from './Button';
import { Modal } from './Modal';

export function ConfirmDialog({
  title,
  text,
  confirmLabel = uk.common.confirm,
  isDanger = false,
  isLoading = false,
  onConfirm,
  onCancel,
  children,
}) {
  return (
    <Modal
      title={title}
      onClose={onCancel}
      footer={
        <>
          <Button onClick={onCancel} disabled={isLoading}>
            {uk.common.cancel}
          </Button>
          <Button
            variant={isDanger ? 'danger' : 'primary'}
            onClick={onConfirm}
            isLoading={isLoading}
          >
            {confirmLabel}
          </Button>
        </>
      }
    >
      <p>{text}</p>
      {children}
    </Modal>
  );
}
