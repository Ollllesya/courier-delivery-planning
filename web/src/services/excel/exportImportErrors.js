import { uk } from '@/shared/i18n/uk';

const XLSX_MIME = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet';
const HEADERS = [
  'Адреса',
  'Вага, кг',
  'Довжина, см',
  'Ширина, см',
  'Висота, см',
  'Пріоритет',
  uk.importExcel.errorColumn,
];
const KEYS = ['address', 'weight', 'length', 'width', 'height', 'priority'];

export async function buildImportErrorsBlob(rows) {
  const { default: ExcelJS } = await import('exceljs');
  const workbook = new ExcelJS.Workbook();
  const sheet = workbook.addWorksheet('Посилки');
  sheet.columns = HEADERS.map((header) => ({ header, width: header === 'Адреса' ? 40 : 16 }));
  sheet.getRow(1).font = { bold: true };
  for (const row of rows) {
    const cells = KEYS.map((key) => {
      const text = row.raw?.[key] ?? '';
      return text !== '' && /^-?\d+(\.\d+)?$/.test(text) && key !== 'address' ? Number(text) : text;
    });
    sheet.addRow([...cells, row.errors.join('; ')]);
  }
  const buffer = await workbook.xlsx.writeBuffer();
  return new Blob([buffer], { type: XLSX_MIME });
}
