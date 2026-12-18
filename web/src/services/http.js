import { API_URL } from '@/shared/config';
import { AppError } from '@/shared/lib/errors';
import { uk } from '@/shared/i18n/uk';
import { clearToken, getToken } from '@/features/auth/session';

const UNAUTHORIZED = 401;
const NOT_FOUND = 404;

async function readError(response) {
  try {
    const body = await response.json();
    if (typeof body?.message === 'string') {
      return { code: typeof body.code === 'string' ? body.code : null, message: body.message };
    }
  } catch {
  }
  return { code: null, message: uk.errors.server };
}

export async function request(path, { method = 'GET', body, formData, raw = false } = {}) {
  const headers = {};
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;
  if (body !== undefined) headers['Content-Type'] = 'application/json';

  let response;
  try {
    response = await fetch(`${API_URL}${path}`, {
      method,
      headers,
      body: formData ?? (body !== undefined ? JSON.stringify(body) : undefined),
    });
  } catch {
    throw new AppError('network', uk.errors.network);
  }

  if (response.status === UNAUTHORIZED && path !== '/auth/login') {
    clearToken();
    window.location.assign('/login');
    throw new AppError('unauthorized', uk.auth.sessionExpired);
  }
  if (!response.ok) {
    const error = await readError(response);
    const fallbackCode = response.status === NOT_FOUND ? 'notFound' : 'server';
    throw new AppError(error.code ?? fallbackCode, error.message);
  }
  if (raw) return response;
  return response.status === 204 ? undefined : response.json();
}
