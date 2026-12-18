import { Navigate, Outlet } from 'react-router-dom';
import { getToken } from '@/features/auth/session';

export function RedirectIfAuthed() {
  return getToken() ? <Navigate to="/parcels" replace /> : <Outlet />;
}
