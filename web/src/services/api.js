import { API_MODE, MOCK_LIVE_UPDATES } from '@/shared/config';
import { parseParcelsFile } from './excel/importParcels';
import { authApi } from './live/authApi';
import { couriersApi } from './live/couriersApi';
import { depotApi } from './live/depotApi';
import { parcelsApi } from './live/parcelsApi';
import { plansApi } from './live/plansApi';
import { mockAuth } from './mock/mockAuth';
import { mockCouriers } from './mock/mockCouriers';
import { mockDepot } from './mock/mockDepot';
import { mockImport } from './mock/mockImport';
import { mockParcels } from './mock/mockParcels';
import { mockPlans } from './mock/mockPlans';
import { resetState } from './mock/db';
import { startCourierActivity } from './mock/mockCourierActivity';

const isMock = API_MODE === 'mock';

const mockApi = {
  ...mockAuth,
  ...mockParcels,
  ...mockImport,
  ...mockCouriers,
  ...mockPlans,
  ...mockDepot,
};
const liveApi = { ...authApi, ...parcelsApi, ...couriersApi, ...plansApi, ...depotApi };

const implementation = isMock ? mockApi : liveApi;

export const api = {
  ...implementation,
  parseParcelsFile,
  capabilities: {
    canResetDemo: isMock,
    pdfViaPrintPage: isMock,
  },
  startLiveUpdates: () => (isMock && MOCK_LIVE_UPDATES ? startCourierActivity() : () => {}),
  resetDemo: async () => {
    if (isMock) resetState();
  },
};
