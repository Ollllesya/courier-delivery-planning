import { useState } from 'react';
import { addDaysIso, todayIso } from '@/shared/format/date';
import { uk } from '@/shared/i18n/uk';
import { failureReasonLabel } from '@/shared/format/parcelLabels';
import { Button } from '@/shared/ui/Button';
import { FailureNote } from '@/shared/ui/FailureNote';
import { Input } from '@/shared/ui/Input';
import { Modal } from '@/shared/ui/Modal';

const FORM_ID = 'reschedule-form';
const t = uk.parcels.reschedule;

export function RescheduleDialog({ parcel, isSaving, onConfirm, onClose }) {
  const today = todayIso();
  const [date, setDate] = useState(addDaysIso(today, 1));
  const error = date < today ? t.pastDate : date === parcel.date ? t.sameDate : null;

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
        <p>{t.text(parcel.id)}</p>
        {parcel.status === 'failed' ? (
          <FailureNote
            reason={failureReasonLabel(parcel.failureReason)}
            comment={parcel.failureComment}
          />
        ) : null}
        <Input
          id="reschedule-date"
          type="date"
          label={t.date}
          min={today}
          value={date}
          error={error}
          onChange={(event) => setDate(event.target.value)}
        />
      </form>
    </Modal>
  );
}
