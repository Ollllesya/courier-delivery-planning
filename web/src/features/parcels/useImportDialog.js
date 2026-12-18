import { useState } from 'react';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '@/services/api';
import { buildImportErrorsBlob } from '@/services/excel/exportImportErrors';
import { downloadBlob } from '@/shared/lib/downloadBlob';
import { uk } from '@/shared/i18n/uk';
import { useToast } from '@/shared/ui/toastContext';

const warningTexts = (warnings = [], filter) =>
  warnings.filter(filter).map((w) => uk.importExcel.rowError(w.row, w.message));

const toInitial = (raw = {}) => ({
  address: raw.address ?? '',
  weight: raw.weight ?? '',
  length: raw.length ?? '',
  width: raw.width ?? '',
  height: raw.height ?? '',
  priority: (raw.priority ?? '').toLowerCase() === 'високий' ? 'high' : 'medium',
});

export function useImportDialog({ date, onClose }) {
  const queryClient = useQueryClient();
  const toast = useToast();
  const [file, setFile] = useState(null);
  const [fixes, setFixes] = useState({});
  const [fixingRow, setFixingRow] = useState(null);
  const [fixErrors, setFixErrors] = useState([]);

  const parse = useMutation({ mutationFn: api.parseParcelsFile });
  const commit = useMutation({
    mutationFn: () =>
      api.importParcels(
        file,
        date,
        Object.entries(fixes).map(([row, values]) => ({ row: Number(row), ...values })),
      ),
    onSuccess: (result) => {
      toast.success(uk.importExcel.toast(result.imported));
      queryClient.invalidateQueries({ queryKey: ['parcels', date] });
    },
    onError: (error) => toast.error(error.message),
  });
  const check = useMutation({ mutationFn: api.validateParcelFields });

  const parsed = parse.data ?? [];
  const rows = parsed.map((row) => (fixes[row.row] ? { ...row, values: fixes[row.row] } : row));
  const badRows = rows.filter((row) => !row.values);
  const okCount = rows.length - badRows.length;
  const step = commit.isSuccess ? 'done' : parse.isSuccess ? 'preview' : 'select';
  const fixingSource = parsed.find((row) => row.row === fixingRow);

  const reset = () => {
    setFixes({});
    setFixingRow(null);
    setFixErrors([]);
  };

  return {
    step,
    isParsing: parse.isPending,
    parseError: parse.error?.message ?? null,
    rows: rows.map((row) => ({
      row: row.row,
      address: fixes[row.row] ? fixes[row.row].address : row.rawAddress,
      weight: fixes[row.row] ? String(fixes[row.row].weightKg) : row.rawWeight,
      isOk: Boolean(row.values),
      canFix: !row.values && step === 'preview',
      resultText: fixes[row.row]
        ? uk.importExcel.fixed
        : row.values
          ? uk.importExcel.ok
          : row.errors.join('; '),
    })),
    okCount,
    badCount: badRows.length,
    isImportDisabled: okCount === 0 || commit.isPending,
    isImporting: commit.isPending,
    doneText: commit.data
      ? uk.importExcel.doneText(commit.data.imported, commit.data.errors.length)
      : '',
    onFile: (selected) => {
      setFile(selected);
      commit.reset();
      reset();
      parse.mutate(selected);
    },
    onChooseAnother: () => {
      setFile(null);
      parse.reset();
      commit.reset();
      reset();
    },
    onImport: () => commit.mutate(),
    fixing: fixingSource
      ? { row: fixingSource.row, initial: toInitial(fixingSource.raw), errors: fixErrors }
      : null,
    isChecking: check.isPending,
    onFixRow: (row) => {
      setFixErrors([]);
      setFixingRow(row);
    },
    onCancelFix: () => setFixingRow(null),
    onSaveFix: async (payload) => {
      try {
        const result = await check.mutateAsync(payload);
        if (!result.valid) {
          setFixErrors(result.errors.map((issue) => issue.message));
          return;
        }
        setFixes((current) => ({ ...current, [fixingRow]: payload }));
        setFixingRow(null);
      } catch (error) {
        setFixErrors([error.message]);
      }
    },
    onDownloadErrors: async () => {
      const blob = await buildImportErrorsBlob(badRows);
      downloadBlob(blob, uk.importExcel.errorsFileName);
    },
    notFoundWarnings: warningTexts(
      commit.data?.warnings,
      (w) => w.code !== 'addressApproximate' && w.code,
    ),
    approximateWarnings: warningTexts(
      commit.data?.warnings,
      (w) => !w.code || w.code === 'addressApproximate',
    ),
    onClose,
  };
}
