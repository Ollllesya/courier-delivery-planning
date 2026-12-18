import { useState } from 'react';
import { validateCourier } from '@/domain/validation';
import { formatPhone, normalizePhone } from '@/shared/format/phone';

export function useCourierForm(courier) {
  const [values, setValues] = useState({
    fullName: courier?.fullName ?? '',
    phone: courier ? formatPhone(courier.phone) : '',
    type: courier?.type ?? 'car',
  });
  const [touched, setTouched] = useState({});

  const { errors, isValid } = validateCourier(values);
  const visibleErrors = Object.fromEntries(Object.entries(errors).filter(([key]) => touched[key]));

  return {
    values,
    errors: visibleErrors,
    isSaveDisabled: !isValid,
    onChange: (key, value) => {
      setValues((current) => ({ ...current, [key]: value }));
      setTouched((current) => ({ ...current, [key]: true }));
    },
    onBlur: (key) => setTouched((current) => ({ ...current, [key]: true })),
    getPayload: () => ({
      fullName: values.fullName.trim(),
      phone: normalizePhone(values.phone),
      type: values.type,
    }),
  };
}
