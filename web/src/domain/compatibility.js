
const sortedDescending = ({ length, width, height }) =>
  [length, width, height].sort((a, b) => b - a);

export function fitsDimensions(parcelDims, maxDims) {
  const parcel = sortedDescending(parcelDims);
  const limit = sortedDescending(maxDims);
  return parcel.every((value, index) => value <= limit[index]);
}

export function isCompatible(parcel, params) {
  return (
    parcel.weightKg <= params.maxParcelWeightKg &&
    fitsDimensions(parcel.dimensionsCm, params.maxParcelDimsCm)
  );
}

export function compatibleTypes(parcel, paramsList) {
  return paramsList.filter((params) => isCompatible(parcel, params)).map((params) => params.type);
}
