import { COURIER_TYPES } from '@/domain/models';
import { uk } from '@/shared/i18n/uk';

const number = new Intl.NumberFormat('uk-UA');
const detour = new Intl.NumberFormat('uk-UA', { minimumFractionDigits: 2 });
const money = new Intl.NumberFormat('uk-UA', {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});

const ROWS = [
  ['speedKmh', (p) => number.format(p.speedKmh)],
  ['maxParcelWeightKg', (p) => number.format(p.maxParcelWeightKg)],
  [
    'maxParcelDims',
    (p) => `${p.maxParcelDimsCm.length}×${p.maxParcelDimsCm.width}×${p.maxParcelDimsCm.height}`,
  ],
  ['tripMaxWeightKg', (p) => number.format(p.tripMaxWeightKg)],
  ['tripMaxVolumeL', (p) => number.format(p.tripMaxVolumeL)],
  ['maxLegMinutes', (p) => number.format(p.maxLegMinutes)],
  ['loadMinutes', (p) => number.format(p.loadMinutes)],
  ['serviceMinutes', (p) => number.format(p.serviceMinutes)],
  ['detourFactor', (p) => detour.format(p.detourFactor)],
  ['costPerCourier', (p) => money.format(p.costPerCourier)],
  ['costPerHour', (p) => money.format(p.costPerHour)],
];

export function buildTypeParamRows(courierTypes) {
  return ROWS.map(([key, format]) => ({
    key,
    label: uk.couriers.types.params[key],
    values: Object.fromEntries(
      COURIER_TYPES.map((type) => {
        const params = courierTypes.find((t) => t.type === type);
        return [type, params ? format(params) : '—'];
      }),
    ),
  }));
}
