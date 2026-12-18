import { Link } from 'react-router-dom';
import { uk } from '@/shared/i18n/uk';
import { EmptyState } from '@/shared/ui/EmptyState';

export function NotFoundPage() {
  return (
    <EmptyState
      title={uk.errors.notFoundTitle}
      text={uk.errors.notFoundText}
      action={<Link to="/parcels">{uk.errors.toParcels}</Link>}
    />
  );
}
