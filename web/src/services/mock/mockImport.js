import { validateParcel } from '@/domain/validation';
import { parseParcelsFile } from '../excel/importParcels';
import { insertParcel } from './mockParcels';
import { simulateRequest } from './mockNetwork';

const FIELD_KEYS = ['address', 'weightKg', 'length', 'width', 'height'];

export const mockImport = {
  validateParcelFields: (input) =>
    simulateRequest(() => {
      const { errors } = validateParcel(input);
      const list = FIELD_KEYS.filter((key) => errors[key]).map((key) => ({
        field: key,
        message: errors[key],
      }));
      return { valid: list.length === 0, errors: list };
    }),
  importParcels: async (file, date, fixes = []) => {
    const rows = await parseParcelsFile(file);
    return simulateRequest(() => {
      const fixed = new Map(fixes.map((fix) => [fix.row, fix]));
      const merged = rows.map((row) => {
        const fix = fixed.get(row.row);
        return fix && validateParcel(fix).isValid ? { ...row, values: fix, errors: [] } : row;
      });
      const valid = merged.filter((row) => row.values);
      valid.forEach(({ values }) =>
        insertParcel({
          address: values.address,
          weightKg: values.weightKg,
          dimensionsCm: values.dimensionsCm,
          priority: values.priority,
          date,
        }),
      );
      return {
        imported: valid.length,
        errors: merged
          .filter((row) => !row.values)
          .map((row) => ({ row: row.row, message: row.errors.join('; ') })),
        warnings: [],
      };
    });
  },
};
