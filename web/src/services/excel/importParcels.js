import { validateParcel } from '@/domain/validation';
import { MAX_PARCEL_DIMENSION_CM, MAX_PARCEL_WEIGHT_KG } from '@/domain/models';
import { uk } from '@/shared/i18n/uk';
import { AppError } from '@/shared/lib/errors';

export const MAX_FILE_BYTES = 5 * 1024 * 1024;
export const MAX_ROWS = 1000;
const MAX_ADDRESS_LENGTH = 200;

const HEADERS = {
  address: 'Адреса',
  weight: 'Вага, кг',
  length: 'Довжина, см',
  width: 'Ширина, см',
  height: 'Висота, см',
  priority: 'Пріоритет',
};
const PRIORITY_BY_TEXT = { середній: 'medium', високий: 'high', '': 'medium' };
const e = uk.importExcel.errors;

function cellText(value) {
  if (value === null || value === undefined) return '';
  if (typeof value === 'object') {
    if ('result' in value) return cellText(value.result);
    if ('richText' in value) return value.richText.map((part) => part.text).join('');
    if ('text' in value) return String(value.text);
    return '';
  }
  return String(value).trim();
}

function toNumber(raw) {
  const text = cellText(raw).replace(',', '.');
  return text === '' || !/^-?\d+(\.\d+)?$/.test(text) ? Number.NaN : Number(text);
}

function readRow(sheet, rowNumber, columns) {
  const get = (key) => sheet.getRow(rowNumber).getCell(columns[key]).value;
  const texts = Object.keys(columns).map((key) => cellText(get(key)));
  if (texts.every((text) => text === '')) return null;

  const errors = [];
  const address = cellText(get('address'));
  if (address === '') errors.push(e.addressEmpty);
  if (address.length > MAX_ADDRESS_LENGTH) errors.push(e.addressTooLong);

  const numbers = {};
  for (const key of ['weight', 'length', 'width', 'height']) {
    const value = toNumber(get(key));
    const label = uk.importExcel.fields[key];
    if (Number.isNaN(value)) errors.push(e.numberRequired(label));
    else if (
      value <= 0 ||
      value > (key === 'weight' ? MAX_PARCEL_WEIGHT_KG : MAX_PARCEL_DIMENSION_CM)
    ) {
      errors.push(e.outOfRange(label));
    }
    numbers[key] = value;
  }

  const priority = PRIORITY_BY_TEXT[cellText(get('priority')).toLowerCase()];
  if (priority === undefined) errors.push(e.priorityInvalid);

  const values = {
    address,
    weightKg: numbers.weight,
    dimensionsCm: { length: numbers.length, width: numbers.width, height: numbers.height },
    priority,
  };
  if (errors.length === 0 && !validateParcel(values).isValid) errors.push(uk.errors.invalidData);
  return {
    row: rowNumber,
    values: errors.length === 0 ? values : null,
    rawAddress: address,
    rawWeight: cellText(get('weight')),
    raw: Object.fromEntries(Object.keys(columns).map((key) => [key, cellText(get(key))])),
    errors,
  };
}

function findColumns(headerRow) {
  const byName = new Map();
  headerRow.eachCell((cell, index) => byName.set(cellText(cell.value).toLowerCase(), index));
  const columns = {};
  for (const [key, title] of Object.entries(HEADERS)) {
    const index = byName.get(title.toLowerCase());
    if (!index) throw new AppError('importFormat', e.missingColumn(title));
    columns[key] = index;
  }
  return columns;
}

export async function parseParcelsBuffer(buffer) {
  const { default: ExcelJS } = await import('exceljs');
  const workbook = new ExcelJS.Workbook();
  try {
    await workbook.xlsx.load(buffer);
  } catch {
    throw new AppError('importFormat', e.unreadable);
  }
  const sheet = workbook.worksheets[0];
  if (!sheet) throw new AppError('importFormat', e.noSheet);
  if (sheet.rowCount - 1 > MAX_ROWS) throw new AppError('importFormat', e.tooManyRows(MAX_ROWS));

  const columns = findColumns(sheet.getRow(1));
  const rows = [];
  for (let rowNumber = 2; rowNumber <= sheet.rowCount; rowNumber += 1) {
    const row = readRow(sheet, rowNumber, columns);
    if (row) rows.push(row);
  }
  if (rows.length === 0) throw new AppError('importFormat', e.noRows);
  return rows;
}

export async function parseParcelsFile(file) {
  if (!file.name.toLowerCase().endsWith('.xlsx')) throw new AppError('importFormat', e.notXlsx);
  if (file.size > MAX_FILE_BYTES) throw new AppError('importFormat', e.tooLarge);
  return parseParcelsBuffer(await file.arrayBuffer());
}
