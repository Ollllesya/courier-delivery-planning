import { useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '@/services/api';
import { uk } from '@/shared/i18n/uk';
import { useToast } from '@/shared/ui/toastContext';

const COURIERS_KEY = ['couriers'];
const TYPES_KEY = ['courierTypes'];

export function useCourierMutations({
  date,
  couriers,
  onSaved,
  onDeleted,
  onTypeSaved,
  onCredentials,
  onPasswordReset,
}) {
  const queryClient = useQueryClient();
  const toast = useToast();
  const refresh = (key) => queryClient.invalidateQueries({ queryKey: key });
  const fail = (error) => toast.error(error.message);

  const listKey = ['couriers', date];
  const setRowAvailability = (id, available) =>
    queryClient.setQueryData(listKey, (list) =>
      list?.map((c) => (c.id === id ? { ...c, available } : c)),
    );

  const toggle = useMutation({
    mutationFn: ({ id, available }) =>
      api.setCourierAvailability({ date, courierIds: [id], available }),
    onMutate: ({ id, available }) => setRowAvailability(id, available),
    onError: (error, { id, available }) => {
      setRowAvailability(id, !available);
      fail(error);
    },
    onSettled: () => refresh(COURIERS_KEY),
  });

  const setAll = useMutation({
    mutationFn: (available) => {
      const courierIds = couriers.filter((c) => c.available !== available).map((c) => c.id);
      return courierIds.length > 0
        ? api.setCourierAvailability({ date, courierIds, available })
        : Promise.resolve([]);
    },
    onSuccess: (_, available) =>
      toast.success(available ? uk.couriers.toast.allMarked : uk.couriers.toast.allUnmarked),
    onError: fail,
    onSettled: () => refresh(COURIERS_KEY),
  });

  const save = useMutation({
    mutationFn: ({ id, values }) =>
      id ? api.updateCourier(id, values) : api.createCourier(values),
    onSuccess: (result, { id }) => {
      toast.success(id ? uk.couriers.toast.updated : uk.couriers.toast.created);
      onSaved();
      if (!id) onCredentials(result.credentials);
      refresh(COURIERS_KEY);
    },
    onError: (error) => error.code !== 'conflict' && fail(error),
  });

  const resetPassword = useMutation({
    mutationFn: (id) => api.resetCourierPassword(id),
    onSuccess: (credentials) => {
      toast.success(uk.couriers.toast.passwordReset);
      onPasswordReset(credentials);
      refresh(COURIERS_KEY);
    },
    onError: fail,
  });

  const remove = useMutation({
    mutationFn: (id) => api.deleteCourier(id),
    onSuccess: () => {
      toast.success(uk.couriers.toast.deleted);
      onDeleted();
      refresh(COURIERS_KEY);
    },
    onError: fail,
  });

  const saveType = useMutation({
    mutationFn: ({ type, values }) => api.updateCourierType(type, values),
    onSuccess: () => {
      toast.success(uk.couriers.toast.typeSaved);
      onTypeSaved();
      refresh(TYPES_KEY);
    },
    onError: fail,
  });

  return { toggle, setAll, save, resetPassword, remove, saveType };
}
