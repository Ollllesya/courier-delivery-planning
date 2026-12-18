import { describe, expect, it } from 'vitest';
import { singleView } from './fitView';

const A = { lat: 50.4501, lng: 30.5234 };

describe('singleView', () => {
  it('без точок — null', () => {
    expect(singleView([])).toBeNull();
  });

  it('одна точка — центр на ній, масштаб 15', () => {
    expect(singleView([A])).toEqual({ center: A, zoom: 15 });
  });

  it('збіжні точки — так само', () => {
    expect(singleView([A, { ...A }, { ...A }])?.zoom).toBe(15);
  });

  it('точки ближче ~200 м — центр між ними, масштаб 15', () => {
    const near = { lat: A.lat + 0.001, lng: A.lng };
    const view = singleView([A, near]);
    expect(view?.zoom).toBe(15);
    expect(view?.center.lat).toBeCloseTo(A.lat + 0.0005, 6);
  });

  it('точки далі ~200 м — null (потрібен fitBounds)', () => {
    expect(singleView([A, { lat: A.lat + 0.01, lng: A.lng }])).toBeNull();
  });
});
