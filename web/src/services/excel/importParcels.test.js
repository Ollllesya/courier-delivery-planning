import ExcelJS from 'exceljs';
import { describe, expect, it } from 'vitest';
import { parseParcelsBuffer } from './importParcels';

const HEADER = ['Адреса', 'Вага, кг', 'Довжина, см', 'Ширина, см', 'Висота, см', 'Пріоритет'];

async function makeBuffer(rows, header = HEADER) {
  const workbook = new ExcelJS.Workbook();
  const sheet = workbook.addWorksheet('Посилки');
  sheet.addRow(header);
  rows.forEach((row) => sheet.addRow(row));
  return workbook.xlsx.writeBuffer();
}

describe('parseParcelsBuffer', () => {
  it('розбирає правильний файл', async () => {
    const buffer = await makeBuffer([
      ['вул. Хрещатик, 22', 2.5, 30, 20, 10, 'середній'],
      ['вул. Лаврська, 5', '7,5', 40, 30, 20, 'Високий'],
      ['просп. Перемоги, 40', 1, 20, 15, 8, ''],
    ]);
    const rows = await parseParcelsBuffer(buffer);
    expect(rows).toHaveLength(3);
    expect(rows.every((r) => r.errors.length === 0)).toBe(true);
    expect(rows[0].values).toEqual({
      address: 'вул. Хрещатик, 22',
      weightKg: 2.5,
      dimensionsCm: { length: 30, width: 20, height: 10 },
      priority: 'medium',
    });
    expect(rows[1].values.weightKg).toBe(7.5);
    expect(rows[1].values.priority).toBe('high');
    expect(rows[2].values.priority).toBe('medium');
  });

  it('позначає помилки з номерами рядків і пропускає порожні рядки', async () => {
    const buffer = await makeBuffer([
      ['вул. Хрещатик, 22', 2.5, 30, 20, 10, ''],
      ['вул. Лаврська, 5', 'багато', 40, 30, 20, ''],
      [null, null, null, null, null, null],
      ['', 3, 10, 10, 10, ''],
      ['вул. Інститутська, 1', 1500, 10, 10, 10, 'терміново'],
    ]);
    const rows = await parseParcelsBuffer(buffer);
    expect(rows.map((r) => r.row)).toEqual([2, 3, 5, 6]);
    expect(rows[1].errors).toEqual(['вага має бути числом']);
    expect(rows[2].errors).toEqual(['адреса порожня']);
    expect(rows[3].errors).toEqual([
      'вага поза допустимим діапазоном',
      'пріоритет має бути «середній» або «високий»',
    ]);
    expect(rows.filter((r) => r.values)).toHaveLength(1);
  });

  it('приймає вагу й габарити до 1000 — важчі за авто потраплять у базу, а план дасть tooBigForAnyType', async () => {
    const buffer = await makeBuffer([['вул. Хрещатик, 22', 70, 200, 100, 100, '']]);
    const rows = await parseParcelsBuffer(buffer);
    expect(rows[0].errors).toEqual([]);
    expect(rows[0].values.weightKg).toBe(70);
  });

  it('відхиляє файл без потрібного стовпця', async () => {
    const buffer = await makeBuffer([['вул. Хрещатик, 22', 2]], ['Адреса', 'Вага, кг']);
    await expect(parseParcelsBuffer(buffer)).rejects.toMatchObject({
      message: 'У файлі немає стовпця «Довжина, см»',
    });
  });

  it('відхиляє файл, що не є Excel, і файл без рядків', async () => {
    await expect(
      parseParcelsBuffer(new TextEncoder().encode('не excel').buffer),
    ).rejects.toMatchObject({ code: 'importFormat' });
    await expect(parseParcelsBuffer(await makeBuffer([]))).rejects.toMatchObject({
      message: 'У файлі немає рядків з посилками',
    });
  });
});
