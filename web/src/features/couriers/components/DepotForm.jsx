import { useState } from 'react';
import { uk } from '@/shared/i18n/uk';
import { MapCanvas } from '@/shared/map/MapCanvas';
import { Button } from '@/shared/ui/Button';
import { Input } from '@/shared/ui/Input';
import { Modal } from '@/shared/ui/Modal';
import { depotMarker, formatCoordinate, validateDepot } from '../depotView';
import styles from './Form.module.css';

const FORM_ID = 'depot-form';

export function DepotForm({ depot, isSaving, saved, error, onSave, onClose }) {
  const [name, setName] = useState(depot.name ?? uk.depot.title);
  const [address, setAddress] = useState(depot.address ?? '');
  const { errors, isValid } = validateDepot({ name, address });

  if (saved) {
    const { lat, lng } = saved.coordinate;
    return (
      <Modal
        title={uk.depot.foundTitle}
        onClose={onClose}
        footer={
          <Button variant="primary" onClick={onClose}>
            {uk.depot.done}
          </Button>
        }
      >
        <p>{uk.depot.foundText(formatCoordinate(lat), formatCoordinate(lng))}</p>
        <div className={styles.mapBox} role="group" aria-label={uk.depot.mapLabel}>
          <MapCanvas compact markers={[depotMarker(saved)]} />
        </div>
      </Modal>
    );
  }

  const handleSubmit = (event) => {
    event.preventDefault();
    if (isValid) onSave({ name: name.trim(), address: address.trim() });
  };

  return (
    <Modal
      title={uk.depot.editTitle}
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
            disabled={!isValid}
            isLoading={isSaving}
          >
            {uk.depot.save}
          </Button>
        </>
      }
    >
      <form id={FORM_ID} className={styles.form} onSubmit={handleSubmit} noValidate>
        <Input
          id="depot-form-name"
          label={uk.depot.name}
          value={name}
          error={errors.name}
          onChange={(event) => setName(event.target.value)}
        />
        <Input
          id="depot-form-address"
          label={uk.depot.address}
          hint={uk.depot.addressHint}
          value={address}
          error={error?.message ?? errors.address}
          onChange={(event) => setAddress(event.target.value)}
        />
      </form>
    </Modal>
  );
}
