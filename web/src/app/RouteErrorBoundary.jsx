import { useRouteError } from 'react-router-dom';
import { uk } from '@/shared/i18n/uk';
import { logger } from '@/shared/lib/logger';
import { ErrorState } from '@/shared/ui/ErrorState';

export function RouteErrorBoundary() {
  const error = useRouteError();
  logger.error(error);
  return <ErrorState message={uk.errors.generic} onRetry={() => window.location.reload()} />;
}
