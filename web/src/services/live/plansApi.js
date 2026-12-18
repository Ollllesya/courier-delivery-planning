import { AppError } from '@/shared/lib/errors';
import { request } from '../http';

export function fileNameFromDisposition(header) {
  const match = /filename\*?=(?:UTF-8'')?"?([^";]+)"?/i.exec(header ?? '');
  return match ? decodeURIComponent(match[1]) : null;
}

const NO_PLAN_CODES = ['notFound', 'planNotFound'];

export const plansApi = {
  getPlan: async (date) => {
    try {
      return await request(`/plans?date=${encodeURIComponent(date)}`);
    } catch (error) {
      if (error instanceof AppError && NO_PLAN_CODES.includes(error.code)) return null;
      throw error;
    }
  },
  createPlan: (date, costWeight) =>
    request('/plans', {
      method: 'POST',
      body: costWeight === undefined ? { date } : { date, costWeight },
    }),
  exportPlan: async (planId, format) => {
    const response = await request(`/plans/${planId}/export?format=${format}`, { raw: true });
    return {
      blob: await response.blob(),
      fileName: fileNameFromDisposition(response.headers.get('Content-Disposition')),
    };
  },
};
