import { useMutation } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { api } from '@/services/api';
import { downloadBlob } from '@/shared/lib/downloadBlob';
import { useToast } from '@/shared/ui/toastContext';

export function usePlanExport(plan, date) {
  const navigate = useNavigate();
  const toast = useToast();

  const download = useMutation({
    mutationFn: async (format) => {
      const { blob, fileName } = await api.exportPlan(plan.id, format);
      downloadBlob(blob, fileName ?? `plan-${date}.${format}`);
    },
    onError: (error) => toast.error(error.message),
  });

  const exportExcel = () => download.mutate('xlsx');
  const exportPdf = () => {
    if (api.capabilities.pdfViaPrintPage) navigate(`/plan/print?date=${date}&print=1`);
    else download.mutate('pdf');
  };

  return {
    onExportExcel: exportExcel,
    onExportPdf: exportPdf,
    isExportingExcel: download.isPending && download.variables === 'xlsx',
    isExportingPdf: download.isPending && download.variables === 'pdf',
    isExportDisabled: !plan || download.isPending,
  };
}
