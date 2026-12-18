import { beforeEach, describe, expect, it, vi } from 'vitest';
import { claimSharedMap, getMapCreateCount, releaseSharedMap, resetSharedMap } from './sharedMap';

const MapCtor = vi.fn(function FakeMap() {
  this.setCenter = vi.fn();
  this.setZoom = vi.fn();
});

beforeEach(() => {
  resetSharedMap();
  MapCtor.mockClear();
  document.body.innerHTML = '';
  globalThis.google = { maps: { Map: MapCtor, event: { trigger: vi.fn() } } };
});

describe('sharedMap', () => {
  it('створює карту один раз і переносить її DOM-вузол між контейнерами', () => {
    const pageA = document.createElement('div');
    const pageB = document.createElement('div');
    const first = claimSharedMap('a', pageA);
    expect(pageA.childElementCount).toBe(1);
    releaseSharedMap('a');
    expect(pageA.childElementCount).toBe(0);
    const second = claimSharedMap('b', pageB);
    expect(second).toBe(first);
    expect(pageB.childElementCount).toBe(1);
    expect(MapCtor).toHaveBeenCalledTimes(1);
    expect(getMapCreateCount()).toBe(1);
  });

  it('друга карта одночасно не створює нового завантаження', () => {
    expect(claimSharedMap('a', document.createElement('div'))).not.toBeNull();
    expect(claimSharedMap('b', document.createElement('div'))).toBeNull();
    expect(MapCtor).toHaveBeenCalledTimes(1);
  });

  it('повторний виклик того самого власника лишає одну карту', () => {
    const container = document.createElement('div');
    claimSharedMap('a', container);
    claimSharedMap('a', container);
    expect(getMapCreateCount()).toBe(1);
  });
});
