import { describe, expect, it } from 'vitest';
import { makeCourier, makeParcel } from '@/domain/fixtures';
import { buildPlanWorkbook } from './exportPlan';

const plan = {
  id: 'p',
  date: '2026-10-07',
  createdAt: '2026-10-07T08:12:00',
  depot: { name: 'СЦ', coordinate: { lat: 50.45, lng: 30.52 } },
  couriersUsed: { walk: 0, bike: 0, car: 2 },
  availableCount: 5,
  routes: [
    {
      courierId: 'a',
      finishTime: '12:00',
      trips: [
        {
          number: 1,
          start: '09:00',
          end: '12:00',
          stops: [
            { order: 1, parcelId: '1' },
            { order: 2, parcelId: '2' },
          ],
        },
      ],
    },
    {
      courierId: 'b',
      finishTime: '13:00',
      trips: [{ number: 1, start: '09:00', end: '13:00', stops: [{ order: 1, parcelId: '3' }] }],
    },
  ],
  unassigned: [{ parcelId: '4', reason: 'addressNotRecognized' }],
  shortage: null,
};
const parcels = ['1', '2', '3', '4'].map((id) =>
  makeParcel({ id, address: `вул. ${id}, 1`, priority: id === '1' ? 'high' : 'medium' }),
);
const couriers = [
  makeCourier({ id: 'a', fullName: 'Андрієнко А.' }),
  makeCourier({ id: 'b', fullName: 'Андрієнко А.' }),
];

describe('buildPlanWorkbook', () => {
  it('створює «Зведення» і аркуш на кожного кур’єра з унікальними назвами', async () => {
    const workbook = await buildPlanWorkbook({ plan, parcels, couriers });
    expect(workbook.worksheets.map((w) => w.name)).toEqual([
      'Зведення',
      'Андрієнко А.',
      'Андрієнко А. 2',
    ]);
  });

  it('записує рейс, зупинку, посилку, адресу, вагу й пріоритет', async () => {
    const workbook = await buildPlanWorkbook({ plan, parcels, couriers });
    const sheet = workbook.getWorksheet('Андрієнко А.');
    expect(sheet.getRow(1).values.slice(1)).toEqual([
      'Рейс',
      'Зупинка',
      'Посилка',
      'Адреса',
      'Вага, кг',
      'Пріоритет',
      'Причина невдачі',
    ]);
    expect(sheet.getRow(2).values.slice(1)).toEqual([1, 1, '1', 'вул. 1, 1', 2, 'Високий', '']);
    expect(sheet.rowCount).toBe(3);
  });

  it('для невдалої посилки в рядку є причина й коментар кур’єра', async () => {
    const failed = parcels.map((p) =>
      p.id === '1'
        ? { ...p, status: 'failed', failureReason: 'refused', failureComment: 'Не замовляв' }
        : p,
    );
    const workbook = await buildPlanWorkbook({ plan, parcels: failed, couriers });
    const sheet = workbook.getWorksheet('Андрієнко А.');
    expect(sheet.getRow(2).values[7]).toBe('Отримувач відмовився: Не замовляв');
  });

  it('у зведенні є кількість посилок і не включені', async () => {
    const workbook = await buildPlanWorkbook({ plan, parcels, couriers });
    const text = workbook.getWorksheet('Зведення').getSheetValues().flat().join('|');
    expect(text).toContain('3 з 4');
    expect(text).toContain('Адресу не розпізнано');
  });

  it('у зведенні є вартість, середній час і коефіцієнти важливості', async () => {
    const withMetrics = {
      ...plan,
      totalCost: 10580,
      avgDeliveryMinutes: 239.7,
      costWeight: 0.5,
      timeWeight: 0.5,
    };
    const workbook = await buildPlanWorkbook({ plan: withMetrics, parcels, couriers });
    const rows = new Map();
    workbook
      .getWorksheet('Зведення')
      .eachRow((row) => rows.set(row.getCell(1).value, row.getCell(2).value));
    expect(rows.get('Вартість плану, грн')).toBe('10\u00a0580,00');
    expect(rows.get('Середній час доставки, хв')).toBe('239,7');
    expect(rows.get('Коефіцієнт важливості')).toBe('вартості 0,5 · часу 0,5');
  });
});
