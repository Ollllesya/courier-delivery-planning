import { describe, expect, it } from 'vitest';
import { buildRouteMap, buildStopRows } from './planPresenter';

const depot = { name: 'Склад', coordinate: { lat: 50.45, lng: 30.52 } };
const parcelsById = new Map([
  [
    '1',
    { id: '1', address: 'вул. А, 1', status: 'assigned', coordinate: { lat: 50.46, lng: 30.53 } },
  ],
  [
    '2',
    { id: '2', address: 'вул. Б, 2', status: 'assigned', coordinate: { lat: 50.47, lng: 30.54 } },
  ],
]);
const road = [
  { lat: 50.45, lng: 30.52 },
  { lat: 50.455, lng: 30.525 },
  { lat: 50.46, lng: 30.53 },
  { lat: 50.455, lng: 30.525 },
  { lat: 50.45, lng: 30.52 },
];
const trip = (number, path, parcels = ['1']) => ({
  number,
  start: '09:00',
  end: '10:00',
  stops: parcels.map((parcelId, index) => ({ order: index + 1, parcelId })),
  ...(path === undefined ? {} : { path }),
});

describe('buildRouteMap: лінії рейсів', () => {
  it('без path (старий сервер, геометрія ще не готова, null) малює прямі відрізки', () => {
    for (const path of [undefined, null, []]) {
      const { lines } = buildRouteMap({ trips: [trip(1, path)] }, depot, parcelsById);
      expect(lines[0].coordinates).toEqual([
        depot.coordinate,
        parcelsById.get('1').coordinate,
        depot.coordinate,
      ]);
    }
  });

  it('з path малює по ньому', () => {
    const { lines } = buildRouteMap({ trips: [trip(1, road)] }, depot, parcelsById);
    expect(lines[0].coordinates).toBe(road);
  });

  it('стиль не змінюється: колір рейсу, перший суцільний, наступні пунктиром', () => {
    const route = { trips: [trip(1, road), trip(2, undefined, ['2'])] };
    const { lines } = buildRouteMap(route, depot, parcelsById);
    expect(lines.map((line) => [line.id, line.isDashed])).toEqual([
      ['trip-1', false],
      ['trip-2', true],
    ]);
    expect(lines[0].color).not.toBe(lines[1].color);
    expect(lines[1].coordinates).toHaveLength(3);
  });

  it('маркери центру й зупинок не залежать від path', () => {
    const withPath = buildRouteMap({ trips: [trip(1, road)] }, depot, parcelsById);
    const without = buildRouteMap({ trips: [trip(1, undefined)] }, depot, parcelsById);
    expect(withPath.markers.map((m) => m.id)).toEqual(['depot', 'stop-1']);
    expect(withPath.markers).toEqual(without.markers);
  });
});

describe('невдала посилка: причина й коментар', () => {
  const failed = new Map([
    [
      '1',
      {
        id: '1',
        address: 'вул. А, 1',
        status: 'failed',
        failureReason: 'recipientAbsent',
        failureComment: 'Не відповідає на дзвінки',
        coordinate: { lat: 50.46, lng: 30.53 },
      },
    ],
  ]);

  it('рядок зупинки має причину й коментар окремо', () => {
    const [row] = buildStopRows({ trips: [trip(1, undefined)] }, failed);
    expect(row.failure).toEqual({
      reason: 'Отримувача немає на місці',
      comment: 'Не відповідає на дзвінки',
    });
  });

  it('підказка маркера на карті містить причину й коментар', () => {
    const { markers } = buildRouteMap({ trips: [trip(1, undefined)] }, depot, failed);
    const stop = markers.find((m) => m.id === 'stop-1');
    expect(stop.title).toContain('Отримувача немає на місці: Не відповідає на дзвінки');
  });
});
