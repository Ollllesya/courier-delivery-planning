import { request } from '../http';

export const parcelsApi = {
  listParcels: (date) => request(`/parcels?date=${encodeURIComponent(date)}`),
  createParcel: (input) => request('/parcels', { method: 'POST', body: input }),
  updateParcel: (id, patch) => request(`/parcels/${id}`, { method: 'PATCH', body: patch }),
  deleteParcel: (id) => request(`/parcels/${id}`, { method: 'DELETE' }),
  rescheduleParcel: (id, date) =>
    request(`/parcels/${id}/reschedule`, { method: 'POST', body: { date } }),
  validateParcelFields: (input) => request('/parcels/validate', { method: 'POST', body: input }),
  importParcels: (file, date, fixes = []) => {
    const formData = new FormData();
    formData.append('file', file);
    if (fixes.length > 0) formData.append('fixes', JSON.stringify(fixes));
    return request(`/parcels/import?date=${encodeURIComponent(date)}`, {
      method: 'POST',
      formData,
    });
  },
};
