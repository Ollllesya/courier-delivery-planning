const DIGITS = 6;

const round = (value) => value.toFixed(DIGITS);

export function coordinatesSignature(coordinates) {
  return coordinates
    .map((c) => `${round(c.lat)},${round(c.lng)}`)
    .sort()
    .join('|');
}

export function lineSignature(line) {
  const path = line.coordinates.map((c) => `${round(c.lat)},${round(c.lng)}`).join(';');
  return `${line.color}|${line.isDashed ? 'dashed' : 'solid'}|${path}`;
}
