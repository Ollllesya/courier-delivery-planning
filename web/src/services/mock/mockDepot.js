import { AppError } from '@/shared/lib/errors';
import { uk } from '@/shared/i18n/uk';
import { getState, updateState } from './db';
import { geocode } from './geocode';
import { simulateRequest } from './mockNetwork';

const MAX_NAME = 120;
const MAX_ADDRESS = 200;

const view = (depot) =>
  depot?.address
    ? {
        configured: true,
        name: depot.name,
        address: depot.address,
        coordinate: depot.coordinate,
        graphStatus: 'ready',
        graphError: null,
      }
    : { configured: false };

export const mockDepot = {
  getDepot: () => simulateRequest(() => view(getState().depot)),

  updateDepot: ({ name, address }) =>
    simulateRequest(() => {
      const cleanName = name.trim();
      const cleanAddress = address.trim();
      if (
        !cleanName ||
        cleanName.length > MAX_NAME ||
        !cleanAddress ||
        cleanAddress.length > MAX_ADDRESS
      )
        throw new AppError('validation', uk.errors.invalidData);
      const coordinate = geocode(cleanAddress);
      if (!coordinate) throw new AppError('depotAddressNotFound', uk.depot.addressNotFound);
      updateState((state) => {
        state.depot = { name: cleanName, address: cleanAddress, coordinate };
      });
      return view(getState().depot);
    }),
};
