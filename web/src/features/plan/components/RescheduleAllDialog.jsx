import { useState } from 'react';
import { addDaysIso, todayIso } from '@/shared/format/date';
import { uk } from '@/shared/i18n/uk';
import { Button } from '@/shared/ui/Button';
import { Input } from '@/shared/ui/Input';
import { Modal } from '@/shared/ui/Modal';

const FORM_ID = 'reschedule-all-form';
const t = uk.plan.rescheduleAll;

export function RescheduleAllDialog({ count, isSaving, onConfirm, onClose }) {
  const tomorrow = addDaysIso(todayIso(), 1);
  const [date, setDate] = useState(tomorrow);
  const error = date < tomorrow ? t.tooEarly : null;

  const handleSubmit = (event) => {
    event.preventDefault();
    if (!error) onConfirm(date);
  };

  return (
    <Modal
      title={t.title}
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
            disabled={Boolean(error)}
            isLoading={isSaving}
          >
            {t.confirm}
          </Button>
        </>
      }
    >
      <form id={FORM_ID} onSubmit={handleSubmit} noValidate>
        <p>{t.text(count)}</p>
        <Input
          id="reschedule-all-date"
          type="date"
          label={t.date}
          min={tomorrow}
          value={date}
          error={error}
          onChange={(event) => setDate(event.target.value)}
        />
      </form>
    </Modal>
  );
}
