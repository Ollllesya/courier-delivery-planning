import { COURIER_TYPES } from '@/domain/models';
import { uk } from '@/shared/i18n/uk';
import { Button } from '@/shared/ui/Button';
import { Input } from '@/shared/ui/Input';
import { Modal } from '@/shared/ui/Modal';
import { Select } from '@/shared/ui/Select';
import { useCourierForm } from '../useCourierForm';
import styles from './Form.module.css';

const TYPE_OPTIONS = COURIER_TYPES.map((type) => ({ value: type, label: uk.courierTypes[type] }));
const FORM_ID = 'courier-form';

export function CourierForm({ courier, isSaving, phoneError, onSave, onClose }) {
  const form = useCourierForm(courier);
  const handleSubmit = (event) => {
    event.preventDefault();
    if (!form.isSaveDisabled) onSave(form.getPayload());
  };

  return (
    <Modal
      title={courier ? uk.couriers.form.editTitle : uk.couriers.form.createTitle}
      onClose={onClose}
      footer={
        <>
          <Button onClick={onClose} disabled={isSaving}>
            {uk.common.cancel}
          </Button>
          <Button
            type="submit"
            form={FORM_ID}
            variant="primary"
            disabled={form.isSaveDisabled}
            isLoading={isSaving}
          >
            {uk.common.save}
          </Button>
        </>
      }
    >
      <form id={FORM_ID} className={styles.form} onSubmit={handleSubmit} noValidate>
        <Input
          id="courier-full-name"
          label={uk.couriers.form.fullName}
          value={form.values.fullName}
          error={form.errors.fullName}
          onChange={(event) => form.onChange('fullName', event.target.value)}
          onBlur={() => form.onBlur('fullName')}
        />
        <Input
          id="courier-phone"
          label={uk.couriers.form.phone}
          hint={uk.couriers.form.phoneHint}
          value={form.values.phone}
          error={form.errors.phone ?? phoneError}
          inputMode="tel"
          onChange={(event) => form.onChange('phone', event.target.value)}
          onBlur={() => form.onBlur('phone')}
        />
        <Select
          id="courier-type"
          label={uk.couriers.form.type}
          options={TYPE_OPTIONS}
          value={form.values.type}
          error={form.errors.type}
          onChange={(event) => form.onChange('type', event.target.value)}
        />
      </form>
    </Modal>
  );
}
