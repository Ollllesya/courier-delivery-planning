export const PAGE_SIZE = 20;
export const SEARCH_DEBOUNCE_MS = 300;
export const PLAN_POLL_INTERVAL_MS = 10_000;
export const DEPOT_POLL_INTERVAL_MS = 10_000;
export const TOAST_DURATION_MS = 4000;
export const WORK_DAY_START = '09:00';
export const WORK_DAY_END = '18:00';
export const SHIFT_MINUTES = 540;
export const MOCK_DELAY_MIN_MS = 300;
export const MOCK_DELAY_MAX_MS = 800;

export const API_MODE = import.meta.env.VITE_API_MODE === 'live' ? 'live' : 'mock';
export const API_URL = import.meta.env.VITE_API_URL ?? '';
export const GOOGLE_MAPS_API_KEY = import.meta.env.VITE_GOOGLE_MAPS_API_KEY ?? '';
export const MOCK_FAILURE_RATE = Number(import.meta.env.VITE_MOCK_FAILURE_RATE ?? 0);
export const MOCK_LIVE_UPDATES = import.meta.env.VITE_MOCK_LIVE_UPDATES !== 'false';

export const MOCK_DEPOT_CONFIGURED = import.meta.env.VITE_MOCK_DEPOT_CONFIGURED !== 'false';

export const STATUS_FLASH_MS = 1500;
