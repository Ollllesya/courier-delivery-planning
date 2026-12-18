import { AppError } from '@/shared/lib/errors';
import { uk } from '@/shared/i18n/uk';
import { simulateRequest } from './mockNetwork';

export const mockAuth = {
  login: ({ login, password }) =>
    simulateRequest(() => {
      if (login !== 'dispatcher' || password !== 'dispatcher123') {
        throw new AppError('invalidCredentials', uk.auth.invalidCredentials);
      }
      return {
        accessToken: 'mock-access-token',
        mustChangePassword: false,
        user: { fullName: 'Олена Диспетчер', role: 'dispatcher' },
      };
    }),

  logout: () => simulateRequest(() => undefined),
};
