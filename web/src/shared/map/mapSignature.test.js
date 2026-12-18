import { describe, expect, it } from 'vitest';
import { coordinatesSignature, lineSignature } from './mapSignature';

const A = { lat: 50.4501, lng: 30.5234 };
const B = { lat: 50.44407, lng: 30.520203 };
const C = { lat: 50.4545, lng: 30.4653 };

describe('coordinatesSignature', () => {
  it('однаковий для того самого набору точок, навіть якщо масив новий або порядок інший', () => {
    expect(coordinatesSignature([A, B, C])).toBe(
      coordinatesSignature([{ ...A }, { ...B }, { ...C }]),
    );
    expect(coordinatesSignature([A, B, C])).toBe(coordinatesSignature([C, A, B]));
  });

  it('не змінюється, коли оновились лише статуси (координати ті самі)', () => {
    const first = [A, B].map((c) => ({ ...c, status: 'assigned' }));
    const later = [A, B].map((c) => ({ ...c, status: 'delivered' }));
    expect(coordinatesSignature(first)).toBe(coordinatesSignature(later));
  });

  it('змінюється, коли додалась, зникла чи зсунулась точка', () => {
    const base = coordinatesSignature([A, B]);
    expect(coordinatesSignature([A, B, C])).not.toBe(base);
    expect(coordinatesSignature([A])).not.toBe(base);
    expect(coordinatesSignature([A, { ...B, lng: B.lng + 0.001 }])).not.toBe(base);
  });

  it('дрібниці нижче шостого знака не вважаються зміною', () => {
    expect(coordinatesSignature([A])).toBe(
      coordinatesSignature([{ lat: A.lat + 1e-9, lng: A.lng }]),
    );
  });
});

describe('lineSignature', () => {
  const line = { id: 'trip-1', color: '--trip-1', isDashed: false, coordinates: [A, B, A] };

  it('той самий вміст у новому об’єкті дає той самий відбиток', () => {
    expect(lineSignature(line)).toBe(
      lineSignature({ ...line, coordinates: [A, B, A].map((c) => ({ ...c })) }),
    );
  });

  it('змінюється разом із шляхом, кольором і стилем', () => {
    const base = lineSignature(line);
    expect(lineSignature({ ...line, coordinates: [A, C, A] })).not.toBe(base);
    expect(lineSignature({ ...line, color: '--trip-2' })).not.toBe(base);
    expect(lineSignature({ ...line, isDashed: true })).not.toBe(base);
  });
});
