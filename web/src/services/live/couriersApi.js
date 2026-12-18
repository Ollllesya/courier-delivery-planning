import { request } from '../http';

function typeFromServer({ maxParcelLengthCm, maxParcelWidthCm, maxParcelHeightCm, ...rest }) {
  return {
    ...rest,
    maxParcelDimsCm: {
      length: maxParcelLengthCm,
      width: maxParcelWidthCm,
      height: maxParcelHeightCm,
    },
  };
}

function typePatchToServer(patch) {
  const { maxParcelDimsCm, ...rest } = patch;
  delete rest.type;
  if (!maxParcelDimsCm) return rest;
  return {
    ...rest,
    maxParcelLengthCm: maxParcelDimsCm.length,
    maxParcelWidthCm: maxParcelDimsCm.width,
    maxParcelHeightCm: maxParcelDimsCm.height,
  };
}

export const couriersApi = {
  listCouriers: (date) => request(date ? `/couriers?date=${date}` : '/couriers'),
  setCourierAvailability: ({ date, courierIds, available }) =>
    request('/couriers/availability', { method: 'POST', body: { date, courierIds, available } }),
  createCourier: (input) => request('/couriers', { method: 'POST', body: input }),
  updateCourier: (id, patch) => request(`/couriers/${id}`, { method: 'PATCH', body: patch }),
  deleteCourier: (id) => request(`/couriers/${id}`, { method: 'DELETE' }),
  resetCourierPassword: (id) => request(`/couriers/${id}/reset-password`, { method: 'POST' }),
  listCourierTypes: async () => (await request('/courier-types')).map(typeFromServer),
  updateCourierType: async (type, patch) =>
    typeFromServer(
      await request(`/courier-types/${type}`, { method: 'PATCH', body: typePatchToServer(patch) }),
    ),
};
