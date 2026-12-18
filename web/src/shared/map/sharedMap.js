import { logger } from '@/shared/lib/logger';
import { MAP_STYLES } from './mapStyles';

const DEFAULT_CENTER = { lat: 50.4501, lng: 30.5234 };
const DEFAULT_ZOOM = 11;

let mapNode = null;
let holder = null;
let map = null;
let owner = null;
let createCount = 0;

export const getMapCreateCount = () => createCount;

export function resetSharedMap() {
  mapNode = null;
  holder = null;
  map = null;
  owner = null;
  createCount = 0;
}

function ensureHolder() {
  if (holder) return holder;
  holder = document.createElement('div');
  holder.setAttribute('aria-hidden', 'true');
  holder.style.cssText = 'position:absolute;width:0;height:0;overflow:hidden;visibility:hidden';
  document.body.appendChild(holder);
  return holder;
}

function createMap() {
  mapNode = document.createElement('div');
  mapNode.style.cssText = 'position:absolute;inset:0';
  ensureHolder().appendChild(mapNode);
  map = new google.maps.Map(mapNode, {
    styles: MAP_STYLES,
    backgroundColor: '#dce6d9',
    center: DEFAULT_CENTER,
    zoom: DEFAULT_ZOOM,
    disableDefaultUI: true,
    zoomControl: true,
    gestureHandling: 'greedy',
  });
  createCount += 1;
  logger.debug(`Google Maps: new google.maps.Map №${createCount}`);
  return map;
}

export function claimSharedMap(ownerId, container) {
  if (owner !== null && owner !== ownerId) return null;
  const instance = map ?? createMap();
  owner = ownerId;
  container.appendChild(mapNode);
  google.maps.event.trigger(instance, 'resize');
  return instance;
}

export function releaseSharedMap(ownerId) {
  if (owner !== ownerId || !map) return;
  owner = null;
  ensureHolder().appendChild(mapNode);
  map.setCenter(DEFAULT_CENTER);
  map.setZoom(DEFAULT_ZOOM);
}
