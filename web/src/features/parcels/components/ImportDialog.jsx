import { uk } from '@/shared/i18n/uk';
import { Banner } from '@/shared/ui/Banner';
import { Button } from '@/shared/ui/Button';
import { FileDrop } from '@/shared/ui/FileDrop';
import { Modal } from '@/shared/ui/Modal';
import { Spinner } from '@/shared/ui/Spinner';
import { Table } from '@/shared/ui/Table';
import { useImportDialog } from '../useImportDialog';
import { ParcelForm } from './ParcelForm';
import styles from './ImportDialog.module.css';

const TEMPLATE_URL = `${import.meta.env.BASE_URL}templates/parcels-template.xlsx`;
const t = uk.importExcel;

const getColumns = (onFix) => [
  { key: 'row', header: t.columns.row },
  { key: 'address', header: t.columns.address, wrap: true },
  { key: 'weight', header: t.columns.weight },
  {
    key: 'result',
    header: t.columns.result,
    wrap: true,
    render: (row) => <span className={row.isOk ? styles.ok : styles.bad}>{row.resultText}</span>,
  },
  {
    key: 'actions',
    header: <span className="visually-hidden">{uk.common.actions}</span>,
    render: (row) =>
      row.canFix ? (
        <Button size="sm" aria-label={t.fixAction(row.row)} onClick={() => onFix(row.row)}>
          {t.fix}
        </Button>
      ) : null,
  },
];

function WarningList({ title, items }) {
  if (items.length === 0) return null;
  return (
    <>
      <Banner>{title}</Banner>
      <ul className={styles.warnings}>
        {items.map((text) => (
          <li key={text}>{text}</li>
        ))}
      </ul>
    </>
  );
}

export function ImportDialog({ date, onClose }) {
  const dialog = useImportDialog({ date, onClose });

  if (dialog.fixing) {
    return (
      <ParcelForm
        title={t.fixTitle(dialog.fixing.row)}
        initial={dialog.fixing.initial}
        hint={t.fixHint}
        errorMessages={dialog.fixing.errors}
        isSaving={dialog.isChecking}
        onSave={dialog.onSaveFix}
        onClose={dialog.onCancelFix}
      />
    );
  }

  const footer =
    dialog.step === 'preview' ? (
      <>
        <Button onClick={dialog.onChooseAnother} disabled={dialog.isImporting}>
          {t.chooseAnother}
        </Button>
        <Button
          variant="primary"
          onClick={dialog.onImport}
          disabled={dialog.isImportDisabled}
          isLoading={dialog.isImporting}
        >
          {t.importButton(dialog.okCount)}
        </Button>
      </>
    ) : (
      <Button onClick={onClose}>{uk.common.close}</Button>
    );

  return (
    <Modal title={t.title} onClose={onClose} footer={footer}>
      <div className={styles.body}>
        {dialog.step === 'select' ? (
          <>
            <FileDrop accept=".xlsx" onFile={dialog.onFile} />
            {dialog.isParsing ? <Spinner label={t.parsing} /> : null}
            {dialog.parseError ? <Banner tone="danger">{dialog.parseError}</Banner> : null}
            <p className={styles.hint}>{t.columnsHint}</p>
            <a href={TEMPLATE_URL} download>
              {t.downloadTemplate}
            </a>
          </>
        ) : null}
        {dialog.step === 'preview' ? (
          <>
            <p className={styles.hint}>{t.summary(dialog.okCount, dialog.badCount)}</p>
            {dialog.badCount > 0 ? (
              <div>
                <Button size="sm" icon="download" onClick={dialog.onDownloadErrors}>
                  {t.downloadErrors}
                </Button>
              </div>
            ) : null}
            <div className={styles.preview}>
              <Table
                caption={t.previewTitle}
                columns={getColumns(dialog.onFixRow)}
                rows={dialog.rows}
                getRowKey={(row) => row.row}
              />
            </div>
          </>
        ) : null}
        {dialog.step === 'done' ? (
          <>
            <p>{dialog.doneText}</p>
            {dialog.badCount > 0 ? (
              <div>
                <Button size="sm" icon="download" onClick={dialog.onDownloadErrors}>
                  {t.downloadErrors}
                </Button>
              </div>
            ) : null}
            <WarningList title={t.warningsNotFoundTitle} items={dialog.notFoundWarnings} />
            <WarningList title={t.warningsApproximateTitle} items={dialog.approximateWarnings} />
          </>
        ) : null}
      </div>
    </Modal>
  );
}
