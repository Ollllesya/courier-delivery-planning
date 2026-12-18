import { getState } from './db';

const KYIV_BOUNDS = { latMin: 50.37, latMax: 50.52, lngMin: 30.4, lngMax: 30.64 };
const MIN_ADDRESS_LENGTH = 8;

const normalize = (address) => address.trim().toLowerCase().replace(/\s+/g, ' ');

function hash(text) {
  let h = 2166136261;
  for (let i = 0; i < text.length; i += 1) {
    h = Math.imul(h ^ text.charCodeAt(i), 16777619);
  }
  return h >>> 0;
}

export function geocode(address) {
  const key = normalize(address);
  const known = getState().parcels.find((p) => p.coordinate && normalize(p.address) === key);
  if (known) return { ...known.coordinate };
  if (key.length < MIN_ADDRESS_LENGTH || !/\d/.test(key)) return null;

  const h = hash(key);
  const lat =
    KYIV_BOUNDS.latMin + ((h % 10000) / 10000) * (KYIV_BOUNDS.latMax - KYIV_BOUNDS.latMin);
  const lng =
    KYIV_BOUNDS.lngMin + (((h >>> 14) % 10000) / 10000) * (KYIV_BOUNDS.lngMax - KYIV_BOUNDS.lngMin);
  return { lat: Number(lat.toFixed(5)), lng: Number(lng.toFixed(5)) };
}
