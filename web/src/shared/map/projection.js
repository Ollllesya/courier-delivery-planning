const DEFAULT_PADDING = 8;
const CENTER = 50;

export function createProjector(coordinates, padding = DEFAULT_PADDING) {
  const lats = coordinates.map((c) => c.lat);
  const lngs = coordinates.map((c) => c.lng);
  const minLat = Math.min(...lats);
  const maxLat = Math.max(...lats);
  const minLng = Math.min(...lngs);
  const maxLng = Math.max(...lngs);
  const size = 100 - padding * 2;
  const scale = (value, min, max) =>
    max === min ? CENTER : padding + ((value - min) / (max - min)) * size;

  return ({ lat, lng }) => ({
    x: scale(lng, minLng, maxLng),
    y: 100 - scale(lat, minLat, maxLat),
  });
}
