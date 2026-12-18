import { useQuery } from '@tanstack/react-query';
import { api } from '@/services/api';
import { DEPOT_POLL_INTERVAL_MS } from '@/shared/config';

export const DEPOT_KEY = ['depot'];

export const depotRefetchInterval = (query) =>
  query.state.data?.graphStatus === 'updating' ? DEPOT_POLL_INTERVAL_MS : false;

export function useDepot() {
  return useQuery({
    queryKey: DEPOT_KEY,
    queryFn: api.getDepot,
    refetchInterval: depotRefetchInterval,
  });
}
