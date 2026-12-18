import { lazy, Suspense } from 'react';
import { createBrowserRouter, Navigate } from 'react-router-dom';
import { Spinner } from '@/shared/ui/Spinner';
import { uk } from '@/shared/i18n/uk';
import { Layout } from './Layout';
import { RouteErrorBoundary } from './RouteErrorBoundary';
import { NotFoundPage } from './NotFoundPage';
import { RedirectIfAuthed } from './RedirectIfAuthed';
import { RequireAuth } from './RequireAuth';

const LoginPage = lazy(() => import('@/features/auth/LoginPage'));
const ParcelsPage = lazy(() => import('@/features/parcels/ParcelsPage'));
const CouriersPage = lazy(() => import('@/features/couriers/CouriersPage'));
const PlanPage = lazy(() => import('@/features/plan/PlanPage'));
const PlanPrintPage = lazy(() => import('@/features/plan/PlanPrintPage'));

const lazyPage = (element) => (
  <Suspense fallback={<Spinner label={uk.common.loading} />}>{element}</Suspense>
);

export const router = createBrowserRouter(
  [
    {
      element: <RedirectIfAuthed />,
      errorElement: <RouteErrorBoundary />,
      children: [{ path: '/login', element: lazyPage(<LoginPage />) }],
    },
    {
      element: <RequireAuth />,
      errorElement: <RouteErrorBoundary />,
      children: [
        { path: '/plan/print', element: lazyPage(<PlanPrintPage />) },
        {
          element: <Layout />,
          children: [
            { index: true, element: <Navigate to="/parcels" replace /> },
            { path: '/parcels', element: lazyPage(<ParcelsPage />) },
            { path: '/couriers', element: lazyPage(<CouriersPage />) },
            { path: '/plan', element: lazyPage(<PlanPage />) },
            { path: '*', element: <NotFoundPage /> },
          ],
        },
      ],
    },
  ],
  {
    future: {
      v7_relativeSplatPath: true,
      v7_fetcherPersist: true,
      v7_normalizeFormMethod: true,
      v7_partialHydration: true,
      v7_skipActionErrorRevalidation: true,
    },
  },
);
