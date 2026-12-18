import { uk } from '@/shared/i18n/uk';
import { COURIER_TYPES, MAX_PARCEL_DIMENSION_CM, MAX_PARCEL_WEIGHT_KG, PRIORITIES } from './models';
import { compatibleTypes } from './compatibility';

const isPositiveNumber = (value) =>
  typeof value === 'number' && Number.isFinite(value) && value > 0;

export function validateParcel(input, paramsList = []) {
  const errors = {};
  if (!input.address || input.address.trim() === '') errors.address = uk.validation.addressRequired;
  if (!isPositiveNumber(input.weightKg) || input.weightKg > MAX_PARCEL_WEIGHT_KG) {
    errors.weightKg = uk.validation.weightInvalid;
  }
  for (const key of ['length', 'width', 'height']) {
    const value = input.dimensionsCm?.[key];
    if (!isPositiveNumber(value) || value > MAX_PARCEL_DIMENSION_CM)
      errors[key] = uk.validation.dimensionInvalid;
  }
  if (!PRIORITIES.includes(input.priority)) errors.priority = uk.validation.priorityInvalid;

  const isValid = Object.keys(errors).length === 0;
  const warnings = [];
  if (isValid && paramsList.length > 0 && compatibleTypes(input, paramsList).length === 0) {
    warnings.push(uk.validation.noCourierFits);
  }
  return { errors, warnings, isValid };
}

const PARAM_FIELDS = [
  'speedKmh',
  'maxParcelWeightKg',
  'tripMaxWeightKg',
  'tripMaxVolumeL',
  'maxLegMinutes',
  'loadMinutes',
  'serviceMinutes',
];
const DIM_FIELDS = ['length', 'width', 'height'];
export const MIN_DETOUR_FACTOR = 1;
export const MAX_DETOUR_FACTOR = 3;
export const MAX_COST = 1_000_000;
const COST_FIELDS = ['costPerCourier', 'costPerHour'];

const isValidCost = (value) =>
  Number.isFinite(value) &&
  value >= 0 &&
  value <= MAX_COST &&
  Math.abs(value * 100 - Math.round(value * 100)) < 1e-6;

export function validateCourierTypeParams(params) {
  const errors = {};
  for (const key of PARAM_FIELDS) {
    if (!isPositiveNumber(params[key])) errors[key] = uk.validation.paramInvalid;
  }
  for (const key of DIM_FIELDS) {
    if (!isPositiveNumber(params.maxParcelDimsCm?.[key])) errors[key] = uk.validation.paramInvalid;
  }
  const detour = params.detourFactor;
  if (!(Number.isFinite(detour) && detour >= MIN_DETOUR_FACTOR && detour <= MAX_DETOUR_FACTOR)) {
    errors.detourFactor = uk.validation.detourInvalid;
  }
  for (const key of COST_FIELDS) {
    if (!isValidCost(params[key])) errors[key] = uk.validation.costInvalid;
  }
  return { errors, isValid: Object.keys(errors).length === 0 };
}

const PHONE_DIGITS = /^380\d{9}$/;

export function validateCourier(input) {
  const errors = {};
  if (!input.fullName || input.fullName.trim() === '')
    errors.fullName = uk.validation.fullNameRequired;
  if (!PHONE_DIGITS.test(String(input.phone ?? '').replace(/\D/g, '')))
    errors.phone = uk.validation.phoneInvalid;
  if (!COURIER_TYPES.includes(input.type)) errors.type = uk.validation.courierTypeInvalid;
  return { errors, isValid: Object.keys(errors).length === 0 };
}
