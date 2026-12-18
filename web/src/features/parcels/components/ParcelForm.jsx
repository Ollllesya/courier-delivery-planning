import { PRIORITIES } from '@/domain/models';
import { priorityLabel } from '@/shared/format/parcelLabels';
import { uk } from '@/shared/i18n/uk';
import { Banner } from '@/shared/ui/Banner';
import { Button } from '@/shared/ui/Button';
import { Input } from '@/shared/ui/Input';
import { Modal } from '@/shared/ui/Modal';
import { Select } from '@/shared/ui/Select';
import { useParcelForm } from '../useParcelForm';
import styles from './ParcelForm.module.css';

const PRIORITY_OPTIONS = PRIORITIES.map((value) => ({ value, label: priorityLabel(value) }));
const FORM_ID = 'parcel-form';
const f = uk.parcels.form;

export function ParcelForm({
  parcel,
  courierTypes,
  isSaving,
  savedWarnings = [],
  title,
  initial,
  hint,
  errorMessages = [],
  onSave,
  onClose,
}) {
  const form = useParcelForm(parcel, courierTypes, initial);
  const handleSubmit = (event) => {
    event.preventDefault();
    if (!form.isSaveDisabled) onSave(form.getPayload());
  };
  const field = (key, label, extra = {}) => (
    <Input
      id={`parcel-${key}`}
      label={label}
      value={form.values[key]}
      error={form.errors[key]}
      onChange={(event) => form.onChange(key, event.target.value)}
      onBlur={() => form.onBlur(key)}
      {...extra}
    />
  );

  if (savedWarnings.length > 0) {
    return (
      <Modal
        title={f.savedTitle}
        onClose={onClose}
        footer={
          <Button variant="primary" onClick={onClose}>
            {uk.depot.done}
          </Button>
        }
      >
        <p>{form.values.address}</p>
        {savedWarnings.map((warning) => (
          <Banner key={warning}>{warning}</Banner>
        ))}
      </Modal>
    );
  }

  return (
    <Modal
      title={title ?? (parcel ? f.editTitle : f.createTitle)}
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
        <div className={styles.wide}>{field('address', f.address, { autoComplete: 'off' })}</div>
        {field('weight', f.weight, { inputMode: 'decimal' })}
        <Select
          id="parcel-priority-field"
          label={f.priority}
          options={PRIORITY_OPTIONS}
          value={form.values.priority}
          error={form.errors.priority}
          onChange={(event) => form.onChange('priority', event.target.value)}
        />
        {field('length', f.length, { inputMode: 'decimal' })}
        {field('width', f.width, { inputMode: 'decimal' })}
        {field('height', f.height, { inputMode: 'decimal' })}
        {hint ? (
          <div className={styles.wide}>
            <Banner>{hint}</Banner>
          </div>
        ) : null}
        {errorMessages.map((message) => (
          <div key={message} className={styles.wide}>
            <Banner tone="danger">{message}</Banner>
          </div>
        ))}
        {form.warnings.map((warning) => (
          <div key={warning} className={styles.wide}>
            <Banner>{warning}</Banner>
          </div>
        ))}
      </form>
    </Modal>
  );
}
