import { Navigate, Outlet, useLocation } from 'react-router-dom';
import { getToken } from '@/features/auth/session';

export function RequireAuth() {
  const location = useLocation();
  if (!getToken()) return <Navigate to="/login" replace state={{ from: location }} />;
  return <Outlet />;
}
