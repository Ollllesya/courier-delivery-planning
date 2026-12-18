export const SINGLE_POINT_ZOOM = 15;
export const MAX_FIT_ZOOM = 16;
export const CLOSE_POINTS_M = 200;

const EARTH_RADIUS_M = 6_371_000;
const toRad = (deg) => (deg * Math.PI) / 180;

export function distanceMeters(a, b) {
  const dLat = toRad(b.lat - a.lat);
  const dLng = toRad(b.lng - a.lng);
  const h =
    Math.sin(dLat / 2) ** 2 +
    Math.cos(toRad(a.lat)) * Math.cos(toRad(b.lat)) * Math.sin(dLng / 2) ** 2;
  return 2 * EARTH_RADIUS_M * Math.asin(Math.sqrt(h));
}

export function singleView(coordinates) {
  if (coordinates.length === 0) return null;
  const lats = coordinates.map((c) => c.lat);
  const lngs = coordinates.map((c) => c.lng);
  const corner = { lat: Math.min(...lats), lng: Math.min(...lngs) };
  const opposite = { lat: Math.max(...lats), lng: Math.max(...lngs) };
  if (distanceMeters(corner, opposite) > CLOSE_POINTS_M) return null;
  return {
    center: { lat: (corner.lat + opposite.lat) / 2, lng: (corner.lng + opposite.lng) / 2 },
    zoom: SINGLE_POINT_ZOOM,
  };
}
