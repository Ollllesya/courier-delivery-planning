import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { filterParcels, sortParcels, summarizeParcels } from '@/domain/parcel';
import { isPlanStale } from '@/domain/plan';
import { api } from '@/services/api';
import { useDepot } from '@/features/couriers/useDepot';
import { PAGE_SIZE, SEARCH_DEBOUNCE_MS } from '@/shared/config';
import { formatWeight } from '@/shared/format/weight';
import { paginate } from '@/shared/lib/paginate';
import { useDebouncedValue } from '@/shared/lib/useDebouncedValue';
import { useSelectedDate } from '@/shared/lib/useSelectedDate';
import { buildParcelMarkers } from './parcelMapData';
import { toParcelRow } from './parcelRows';
import { useParcelMutations } from './useParcelMutations';

const NO_ITEMS = [];

export function useParcelsPage() {
  const { date, isPast } = useSelectedDate();
  const parcelsQuery = useQuery({
    queryKey: ['parcels', date],
    queryFn: () => api.listParcels(date),
  });
  const typesQuery = useQuery({ queryKey: ['courierTypes'], queryFn: api.listCourierTypes });
  const planQuery = useQuery({ queryKey: ['plan', date], queryFn: () => api.getPlan(date) });
  const depotQuery = useDepot();

  const [search, setSearch] = useState('');
  const [priority, setPriority] = useState('');
  const [status, setStatus] = useState('');
  const [onlyUnrecognized, setOnlyUnrecognized] = useState(false);
  const [sort, setSort] = useState({ key: 'id', direction: 'asc' });
  const [page, setPage] = useState(1);
  const [pageDate, setPageDate] = useState(date);
  if (pageDate !== date) {
    setPageDate(date);
    setPage(1);
  }
  const [parcelForm, setParcelForm] = useState(null);
  const [savedWarnings, setSavedWarnings] = useState([]);
  const [parcelToDelete, setParcelToDelete] = useState(null);
  const [parcelToReschedule, setParcelToReschedule] = useState(null);
  const [selectedId, setSelectedId] = useState(null);
  const [isImportOpen, setIsImportOpen] = useState(false);
  const debouncedSearch = useDebouncedValue(search, SEARCH_DEBOUNCE_MS);

  const parcels = parcelsQuery.data ?? NO_ITEMS;
  const byId = (id) => parcels.find((p) => p.id === id) ?? null;
  const mutations = useParcelMutations({
    date,
    onSaved: () => setParcelForm(null),
    onWarnings: setSavedWarnings,
    onDeleted: () => setParcelToDelete(null),
    onRescheduled: () => setParcelToReschedule(null),
  });

  const summary = summarizeParcels(parcels);
  const filtered = filterParcels(parcels, {
    query: debouncedSearch,
    priority,
    status,
    onlyUnrecognized,
  });
  const sorted = sortParcels(filtered, sort.key, sort.direction);
  const pageData = paginate(sorted, page, PAGE_SIZE);
  const resetPage = (setter) => (value) => {
    setter(value);
    setPage(1);
  };
  const plan = planQuery.data;
  const selectParcel = (id) => {
    setSelectedId(id);
    const index = sorted.findIndex((p) => p.id === id);
    if (index !== -1) setPage(Math.floor(index / PAGE_SIZE) + 1);
  };

  return {
    date,
    isReadOnly: isPast,
    status: {
      isLoading: parcelsQuery.isLoading,
      isError: parcelsQuery.isError,
      retry: parcelsQuery.refetch,
    },
    summary: { ...summary, weightText: formatWeight(summary.totalWeightKg) },
    isEmpty: parcels.length === 0,
    rows: pageData.items.map((parcel) => ({
      ...toParcelRow(parcel),
      isSelected: parcel.id === selectedId,
    })),
    mapMarkers: buildParcelMarkers(
      filtered,
      plan?.depot ?? (depotQuery.data?.configured ? depotQuery.data : null),
      selectedId,
      selectParcel,
    ),
    onSelectParcel: selectParcel,
    pagination: pageData,
    isStaleBanner: Boolean(plan) && isPlanStale(plan, parcels),
    search,
    priority,
    statusFilter: status,
    onlyUnrecognized,
    sort,
    onSearchChange: resetPage(setSearch),
    onPriorityChange: resetPage(setPriority),
    onStatusChange: resetPage(setStatus),
    onToggleUnrecognized: () => resetPage(setOnlyUnrecognized)(!onlyUnrecognized),
    onSortChange: (key) =>
      setSort((current) => ({
        key,
        direction: current.key === key && current.direction === 'asc' ? 'desc' : 'asc',
      })),
    onPageChange: setPage,
    planPath: `/plan?date=${date}`,
    courierTypes: typesQuery.data ?? NO_ITEMS,
    isImportOpen,
    onImport: () => setIsImportOpen(true),
    onCloseImport: () => setIsImportOpen(false),
    parcelForm,
    onAdd: () => setParcelForm({ parcel: null }),
    onEdit: (id) => setParcelForm({ parcel: byId(id) }),
    savedWarnings,
    onCloseForm: () => {
      setParcelForm(null);
      setSavedWarnings([]);
    },
    onSave: (values) => mutations.save.mutate({ id: parcelForm?.parcel?.id, values }),
    isSaving: mutations.save.isPending,
    parcelToDelete,
    onAskDelete: (id) => setParcelToDelete(byId(id)),
    onCancelDelete: () => setParcelToDelete(null),
    onConfirmDelete: () => mutations.remove.mutate(parcelToDelete.id),
    isDeleting: mutations.remove.isPending,
    parcelToReschedule,
    onAskReschedule: (id) => setParcelToReschedule(byId(id)),
    onCancelReschedule: () => setParcelToReschedule(null),
    onConfirmReschedule: (newDate) =>
      mutations.reschedule.mutate({ id: parcelToReschedule.id, newDate }),
    isRescheduling: mutations.reschedule.isPending,
  };
}
