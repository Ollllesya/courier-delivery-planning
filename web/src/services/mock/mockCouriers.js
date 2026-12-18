import { validateCourier, validateCourierTypeParams } from '@/domain/validation';
import { todayIso } from '@/shared/format/date';
import { AppError } from '@/shared/lib/errors';
import { uk } from '@/shared/i18n/uk';
import { getState, updateState } from './db';
import { simulateRequest } from './mockNetwork';
import { generateTemporaryPassword } from './mockPassword';

export function couriersOn(date) {
  const marked = new Set(getState().availability[date] ?? []);
  return getState().couriers.map((c) => ({ ...c, available: marked.has(c.id) }));
}

function findIndex(id) {
  const index = getState().couriers.findIndex((c) => c.id === id);
  if (index === -1) throw new AppError('notFound', uk.errors.courierNotFound);
  return index;
}

function assertPhoneFree(phone, exceptId) {
  if (getState().couriers.some((c) => c.phone === phone && c.id !== exceptId))
    throw new AppError('conflict', uk.errors.courierPhoneTaken);
}

export const mockCouriers = {
  listCouriers: (date = todayIso()) => simulateRequest(() => couriersOn(date)),

  setCourierAvailability: ({ date, courierIds, available }) =>
    simulateRequest(() => {
      if (date < todayIso()) throw new AppError('dateInPast', uk.errors.availabilityInPast);
      const known = new Set(getState().couriers.map((c) => c.id));
      if (courierIds.some((id) => !known.has(id)))
        throw new AppError('notFound', uk.errors.courierNotFound);
      updateState((state) => {
        const marked = new Set(state.availability[date] ?? []);
        for (const id of courierIds) {
          if (available) marked.add(id);
          else marked.delete(id);
        }
        state.availability[date] = [...marked];
      });
      return couriersOn(date).filter((c) => courierIds.includes(c.id));
    }),

  createCourier: (input) =>
    simulateRequest(() => {
      if (!validateCourier(input).isValid) throw new AppError('validation', uk.errors.invalidData);
      assertPhoneFree(input.phone);
      const courier = {
        id: `c${String(getState().nextCourierNumber).padStart(2, '0')}`,
        fullName: input.fullName.trim(),
        phone: input.phone,
        type: input.type,
        accountStatus: 'pendingFirstLogin',
      };
      updateState((state) => {
        state.couriers.push(courier);
        state.nextCourierNumber += 1;
      });
      return {
        courier,
        credentials: { login: courier.phone, temporaryPassword: generateTemporaryPassword() },
      };
    }),

  resetCourierPassword: (id) =>
    simulateRequest(() => {
      const index = findIndex(id);
      updateState((state) => {
        state.couriers[index].accountStatus = 'pendingFirstLogin';
      });
      return {
        login: getState().couriers[index].phone,
        temporaryPassword: generateTemporaryPassword(),
      };
    }),

  updateCourier: (id, patch) =>
    simulateRequest(() => {
      const index = findIndex(id);
      const next = { ...getState().couriers[index], ...patch };
      if (!validateCourier(next).isValid) throw new AppError('validation', uk.errors.invalidData);
      assertPhoneFree(next.phone, id);
      updateState((state) => {
        state.couriers[index] = next;
      });
      return next;
    }),

  deleteCourier: (id) =>
    simulateRequest(() => {
      findIndex(id);
      updateState((state) => {
        state.couriers = state.couriers.filter((c) => c.id !== id);
      });
    }),

  listCourierTypes: () => simulateRequest(() => getState().courierTypes),

  updateCourierType: (type, patch) =>
    simulateRequest(() => {
      const index = getState().courierTypes.findIndex((t) => t.type === type);
      if (index === -1) throw new AppError('notFound', uk.errors.courierTypeNotFound);
      const next = { ...getState().courierTypes[index], ...patch, type };
      if (!validateCourierTypeParams(next).isValid)
        throw new AppError('validation', uk.errors.invalidData);
      updateState((state) => {
        state.courierTypes[index] = next;
      });
      return next;
    }),
};
