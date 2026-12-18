import { useState } from 'react';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '@/services/api';
import { uk } from '@/shared/i18n/uk';
import { useToast } from '@/shared/ui/toastContext';
import { DEPOT_KEY } from './useDepot';

export function useDepotEditing() {
  const queryClient = useQueryClient();
  const toast = useToast();
  const [isOpen, setIsOpen] = useState(false);
  const save = useMutation({
    mutationFn: api.updateDepot,
    onSuccess: (depot) => {
      queryClient.setQueryData(DEPOT_KEY, depot);
      queryClient.invalidateQueries({ queryKey: DEPOT_KEY });
      toast.success(uk.depot.saved);
    },
  });
  return {
    isOpen,
    open: () => setIsOpen(true),
    close: () => {
      save.reset();
      setIsOpen(false);
    },
    save: save.mutate,
    isSaving: save.isPending,
    saved: save.isSuccess ? save.data : null,
    error: save.error,
  };
}
