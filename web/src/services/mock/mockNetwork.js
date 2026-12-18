import { MOCK_DELAY_MAX_MS, MOCK_DELAY_MIN_MS, MOCK_FAILURE_RATE } from '@/shared/config';
import { AppError } from '@/shared/lib/errors';
import { uk } from '@/shared/i18n/uk';

const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

export async function simulateRequest(action, { clone = true } = {}) {
  await wait(MOCK_DELAY_MIN_MS + Math.random() * (MOCK_DELAY_MAX_MS - MOCK_DELAY_MIN_MS));
  if (Math.random() < MOCK_FAILURE_RATE) throw new AppError('network', uk.errors.network);
  const result = action();
  return result === undefined || !clone ? result : JSON.parse(JSON.stringify(result));
}
