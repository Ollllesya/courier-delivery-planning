import { useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '@/services/api';
import { formatDayMonth } from '@/shared/format/date';
import { uk } from '@/shared/i18n/uk';
import { useToast } from '@/shared/ui/toastContext';

export function useParcelMutations({ date, onSaved, onWarnings, onDeleted, onRescheduled }) {
  const queryClient = useQueryClient();
  const toast = useToast();
  const refresh = () => queryClient.invalidateQueries({ queryKey: ['parcels', date] });
  const fail = (error) => toast.error(error.message);

  const save = useMutation({
    mutationFn: ({ id, values }) =>
      id ? api.updateParcel(id, values) : api.createParcel({ ...values, date }),
    onSuccess: (result, { id }) => {
      toast.success(id ? uk.parcels.toast.updated : uk.parcels.toast.created);
      if (result?.warnings?.length) onWarnings(result.warnings);
      else onSaved();
      refresh();
    },
    onError: fail,
  });

  const remove = useMutation({
    mutationFn: (id) => api.deleteParcel(id),
    onSuccess: () => {
      toast.success(uk.parcels.toast.deleted);
      onDeleted();
      refresh();
    },
    onError: fail,
  });

  const reschedule = useMutation({
    mutationFn: ({ id, newDate }) => api.rescheduleParcel(id, newDate),
    onSuccess: (_, { newDate }) => {
      toast.success(uk.parcels.toast.rescheduled(formatDayMonth(newDate)));
      onRescheduled();
      queryClient.invalidateQueries({ queryKey: ['parcels'] });
      queryClient.invalidateQueries({ queryKey: ['plan', date] });
    },
    onError: fail,
  });

  return { save, remove, reschedule };
}
