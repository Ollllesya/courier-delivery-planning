import { useState } from 'react';
import { validateParcel } from '@/domain/validation';

const toNumber = (text) => (text.trim() === '' ? Number.NaN : Number(text.replace(',', '.')));

export function useParcelForm(parcel, courierTypes, initial) {
  const [values, setValues] = useState({
    address: parcel?.address ?? '',
    weight: parcel ? String(parcel.weightKg) : '',
    length: parcel ? String(parcel.dimensionsCm.length) : '',
    width: parcel ? String(parcel.dimensionsCm.width) : '',
    height: parcel ? String(parcel.dimensionsCm.height) : '',
    priority: parcel?.priority ?? 'medium',
    ...initial,
  });
  const [touched, setTouched] = useState(
    initial ? { address: true, weight: true, length: true, width: true, height: true } : {},
  );
  const payload = {
    address: values.address.trim(),
    weightKg: toNumber(values.weight),
    dimensionsCm: {
      length: toNumber(values.length),
      width: toNumber(values.width),
      height: toNumber(values.height),
    },
    priority: values.priority,
  };
  const { errors, warnings, isValid } = validateParcel(payload, courierTypes);
  const fieldErrors = { ...errors, weight: errors.weightKg };
  const visibleErrors = Object.fromEntries(
    Object.entries(fieldErrors).filter(([key, message]) => message && touched[key]),
  );

  return {
    values,
    errors: visibleErrors,
    warnings,
    isSaveDisabled: !isValid,
    onChange: (key, value) => {
      setValues((current) => ({ ...current, [key]: value }));
      setTouched((current) => ({ ...current, [key]: true }));
    },
    onBlur: (key) => setTouched((current) => ({ ...current, [key]: true })),
    getPayload: () => payload,
  };
}
