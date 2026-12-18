import { useState } from 'react';
import { validateCourierTypeParams } from '@/domain/validation';

const FIELDS = [
  'speedKmh',
  'maxParcelWeightKg',
  'tripMaxWeightKg',
  'tripMaxVolumeL',
  'maxLegMinutes',
  'loadMinutes',
  'serviceMinutes',
  'detourFactor',
  'costPerCourier',
  'costPerHour',
];
const DIMS = ['length', 'width', 'height'];

const toText = (params) => ({
  ...Object.fromEntries(FIELDS.map((key) => [key, String(params[key])])),
  ...Object.fromEntries(DIMS.map((key) => [key, String(params.maxParcelDimsCm[key])])),
});

const toNumber = (text) => (text.trim() === '' ? Number.NaN : Number(text.replace(',', '.')));

const toParams = (type, text) => ({
  type,
  ...Object.fromEntries(FIELDS.map((key) => [key, toNumber(text[key])])),
  maxParcelDimsCm: Object.fromEntries(DIMS.map((key) => [key, toNumber(text[key])])),
});

export function useCourierTypeForm(courierTypes) {
  const [type, setType] = useState(courierTypes[0]?.type ?? 'car');
  const [drafts, setDrafts] = useState({});

  const current = courierTypes.find((t) => t.type === type);
  const text = drafts[type] ?? toText(current);
  const { errors, isValid } = validateCourierTypeParams(toParams(type, text));

  return {
    type,
    text,
    errors,
    isSaveDisabled: !isValid,
    onTypeChange: setType,
    onChange: (key, value) => setDrafts((all) => ({ ...all, [type]: { ...text, [key]: value } })),
    getPayload: () => {
      const params = toParams(type, text);
      delete params.type;
      return params;
    },
  };
}
