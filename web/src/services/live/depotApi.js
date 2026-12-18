import { request } from '../http';

export const depotApi = {
  getDepot: () => request('/depot'),
  updateDepot: ({ name, address }) => request('/depot', { method: 'PUT', body: { name, address } }),
};
