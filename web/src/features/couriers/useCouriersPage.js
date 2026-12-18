import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { filterCouriers, summarizeCouriers } from '@/domain/courier';
import { api } from '@/services/api';
import { SEARCH_DEBOUNCE_MS } from '@/shared/config';
import { formatWeekdayDayMonth } from '@/shared/format/date';
import { formatPhone } from '@/shared/format/phone';
import { uk } from '@/shared/i18n/uk';
import { useDebouncedValue } from '@/shared/lib/useDebouncedValue';
import { useSelectedDate } from '@/shared/lib/useSelectedDate';
import { buildTypeParamRows } from './typeParamRows';
import { useDepot } from './useDepot';
import { useDepotEditing } from './useDepotEditing';
import { useCourierMutations } from './useCourierMutations';

const NO_ITEMS = [];

function describeAccount(status) {
  if (status === 'pendingFirstLogin')
    return { label: uk.couriers.accountStatus.pendingFirstLogin, tone: 'priority', hint: '' };
  if (status === 'expired')
    return {
      label: uk.couriers.accountStatus.expired,
      tone: 'danger',
      hint: uk.couriers.accountStatus.expiredHint,
    };
  return null;
}

export function useCouriersPage() {
  const { date, isPast } = useSelectedDate();
  const couriersQuery = useQuery({
    queryKey: ['couriers', date],
    queryFn: () => api.listCouriers(date),
  });
  const typesQuery = useQuery({ queryKey: ['courierTypes'], queryFn: api.listCourierTypes });
  const depotQuery = useDepot();
  const depotEditing = useDepotEditing();
  const [search, setSearch] = useState('');
  const [typeFilter, setTypeFilter] = useState('');
  const [courierForm, setCourierForm] = useState(null);
  const [courierToDelete, setCourierToDelete] = useState(null);
  const [courierToReset, setCourierToReset] = useState(null);
  const [credentials, setCredentials] = useState(null);
  const [isTypeFormOpen, setIsTypeFormOpen] = useState(false);
  const debouncedSearch = useDebouncedValue(search, SEARCH_DEBOUNCE_MS);

  const couriers = couriersQuery.data ?? NO_ITEMS;
  const courierTypes = typesQuery.data ?? NO_ITEMS;

  const mutations = useCourierMutations({
    date,
    couriers,
    onSaved: () => setCourierForm(null),
    onDeleted: () => setCourierToDelete(null),
    onTypeSaved: () => setIsTypeFormOpen(false),
    onCredentials: (value) => setCredentials({ value, isReset: false }),
    onPasswordReset: (value) => {
      setCourierToReset(null);
      setCredentials({ value, isReset: true });
    },
  });

  const summary = summarizeCouriers(couriers);
  const visible = filterCouriers(couriers, { query: debouncedSearch, type: typeFilter });
  const rows = visible.map((courier) => ({
    id: courier.id,
    fullName: courier.fullName,
    type: courier.type,
    phone: formatPhone(courier.phone),
    available: courier.available,
    availabilityLabel: courier.available ? uk.couriers.available : uk.couriers.unavailable,
    account: describeAccount(courier.accountStatus),
  }));
  const byId = (id) => couriers.find((c) => c.id === id) ?? null;

  return {
    couriersStatus: {
      isLoading: couriersQuery.isLoading,
      isError: couriersQuery.isError,
      retry: couriersQuery.refetch,
    },
    typesStatus: {
      isLoading: typesQuery.isLoading,
      isError: typesQuery.isError,
      retry: typesQuery.refetch,
    },
    summary,
    isReady: couriersQuery.isSuccess,
    rows,
    shownLabel: uk.couriers.shown(rows.length, couriers.length),
    isEmpty: couriers.length === 0,
    search,
    typeFilter,
    onSearchChange: setSearch,
    onTypeFilterChange: setTypeFilter,
    onToggleAvailability: (id, available) => mutations.toggle.mutate({ id, available }),
    onMarkAll: () => mutations.setAll.mutate(true),
    onUnmarkAll: () => mutations.setAll.mutate(false),
    isMarkAllLoading: mutations.setAll.isPending && mutations.setAll.variables === true,
    isUnmarkAllLoading: mutations.setAll.isPending && mutations.setAll.variables === false,
    isBulkDisabled: isPast || couriers.length === 0 || mutations.setAll.isPending,
    isReadOnly: isPast,
    subtitle: isPast ? uk.couriers.pastSubtitle : uk.couriers.subtitle(formatWeekdayDayMonth(date)),
    dayLabel: formatWeekdayDayMonth(date),
    courierForm,
    onAdd: () => setCourierForm({ courier: null }),
    onEdit: (id) => setCourierForm({ courier: byId(id) }),
    onCloseCourierForm: () => {
      mutations.save.reset();
      setCourierForm(null);
    },
    onSaveCourier: (values) => mutations.save.mutate({ id: courierForm?.courier?.id, values }),
    isSavingCourier: mutations.save.isPending,
    phoneError: mutations.save.error?.code === 'conflict' ? mutations.save.error.message : null,
    courierToDelete,
    onAskDelete: (id) => setCourierToDelete(byId(id)),
    onCancelDelete: () => setCourierToDelete(null),
    onConfirmDelete: () => mutations.remove.mutate(courierToDelete.id),
    isDeleting: mutations.remove.isPending,
    courierToReset,
    onAskReset: (id) => setCourierToReset(byId(id)),
    onCancelReset: () => setCourierToReset(null),
    onConfirmReset: () => mutations.resetPassword.mutate(courierToReset.id),
    isResetting: mutations.resetPassword.isPending,
    credentials,
    onCloseCredentials: () => {
      mutations.save.reset();
      mutations.resetPassword.reset();
      setCredentials(null);
    },
    depot: depotQuery.data ?? null,
    depotStatus: {
      isLoading: depotQuery.isLoading,
      isError: depotQuery.isError,
      retry: depotQuery.refetch,
    },
    depotEditing,
    typeParamRows: buildTypeParamRows(courierTypes),
    courierTypes,
    isTypeFormOpen,
    onEditTypes: () => setIsTypeFormOpen(true),
    onCloseTypeForm: () => setIsTypeFormOpen(false),
    onSaveType: (type, values) => mutations.saveType.mutate({ type, values }),
    isSavingType: mutations.saveType.isPending,
  };
}
