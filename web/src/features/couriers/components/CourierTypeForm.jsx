import { COURIER_TYPES } from '@/domain/models';
import { uk } from '@/shared/i18n/uk';
import { Button } from '@/shared/ui/Button';
import { Input } from '@/shared/ui/Input';
import { Modal } from '@/shared/ui/Modal';
import { Select } from '@/shared/ui/Select';
import { useCourierTypeForm } from '../useCourierTypeForm';
import styles from './Form.module.css';

const TYPE_OPTIONS = COURIER_TYPES.map((type) => ({ value: type, label: uk.courierTypes[type] }));
const FIELD_KEYS = [
  'speedKmh',
  'maxParcelWeightKg',
  'length',
  'width',
  'height',
  'tripMaxWeightKg',
  'tripMaxVolumeL',
  'maxLegMinutes',
  'loadMinutes',
  'serviceMinutes',
  'detourFactor',
  'costPerCourier',
  'costPerHour',
];
const FORM_ID = 'courier-type-form';

export function CourierTypeForm({ courierTypes, isSaving, onSave, onClose }) {
  const form = useCourierTypeForm(courierTypes);
  const handleSubmit = (event) => {
    event.preventDefault();
    if (!form.isSaveDisabled) onSave(form.type, form.getPayload());
  };

  return (
    <Modal
      title={uk.couriers.types.editTitle}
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
        <Select
          id="type-form-type"
          label={uk.couriers.types.type}
          options={TYPE_OPTIONS}
          value={form.type}
          onChange={(event) => form.onTypeChange(event.target.value)}
        />
        {FIELD_KEYS.map((key) => (
          <Input
            key={key}
            id={`type-form-${key}`}
            label={uk.couriers.types.params[key]}
            value={form.text[key]}
            error={form.errors[key]}
            inputMode="decimal"
            onChange={(event) => form.onChange(key, event.target.value)}
          />
        ))}
      </form>
    </Modal>
  );
}
