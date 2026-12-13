import React, { useEffect, useState } from 'react';
import { UploadCloud } from 'lucide-react';
import { studentsApi } from '../../api/students';
import { useToast } from '../../context/ToastContext';
import type { CsvImportReport, ImportJobItem } from '../../types/student';
import { Modal } from '../common/Modal';

interface CsvImportModalProps {
  open: boolean;
  onClose: () => void;
  onImported: () => void;
}

export const CsvImportModal: React.FC<CsvImportModalProps> = ({
  open,
  onClose,
  onImported,
}) => {
  const { showToast } = useToast();
  const [file, setFile] = useState<File | null>(null);
  const [mode, setMode] = useState<'direct' | 'queue'>('direct');
  const [submitting, setSubmitting] = useState(false);
  const [report, setReport] = useState<CsvImportReport | null>(null);
  const [queueJobs, setQueueJobs] = useState<ImportJobItem[]>([]);

  const loadQueue = async () => {
    try {
      const jobs = await studentsApi.listImportQueue();
      setQueueJobs(jobs);
    } catch {
      // ignore
    }
  };

  useEffect(() => {
    if (open) {
      setReport(null);
      setFile(null);
      void loadQueue();
    }
  }, [open]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) return;
    setSubmitting(true);
    try {
      if (mode === 'direct') {
        const res = await studentsApi.importCsv(file);
        setReport(res);
        showToast(
          `Imported ${res.imported_count} of ${res.total_rows} rows.`,
          res.failed_count > 0 ? 'info' : 'success'
        );
        onImported();
      } else {
        await studentsApi.enqueueImport(file);
        showToast('Enqueued import job into FIFO Queue.', 'success');
        await loadQueue();
      }
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Import failed.', 'error');
    } finally {
      setSubmitting(false);
    }
  };

  const handleProcessQueue = async () => {
    setSubmitting(true);
    try {
      await studentsApi.processImportQueue();
      showToast('Processed pending import jobs in FIFO order.', 'success');
      await loadQueue();
      onImported();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Queue processing failed.', 'error');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Modal open={open} title="Import Students via CSV" onClose={onClose}>
      <div className="space-y-5">
        <p className="text-xs text-slate-600 dark:text-slate-400">
          Required CSV columns:{' '}
          <code className="font-mono text-slate-800 dark:text-slate-200">
            student_code, registration_number, full_name, father_name, email, phone,
            department_code, semester, section, date_of_birth, address, enrollment_date, status
          </code>
        </p>

        <form onSubmit={(e) => void handleSubmit(e)} className="space-y-4">
          <div className="flex gap-2">
            <button
              type="button"
              onClick={() => setMode('direct')}
              className={`rounded-lg px-3 py-1.5 text-xs font-medium ${
                mode === 'direct'
                  ? 'bg-[#0F2547] text-white'
                  : 'border border-slate-200 text-slate-700 dark:border-slate-700 dark:text-slate-300'
              }`}
            >
              Immediate Import
            </button>
            <button
              type="button"
              onClick={() => setMode('queue')}
              className={`rounded-lg px-3 py-1.5 text-xs font-medium ${
                mode === 'queue'
                  ? 'bg-[#0F2547] text-white'
                  : 'border border-slate-200 text-slate-700 dark:border-slate-700 dark:text-slate-300'
              }`}
            >
              Enqueue to FIFO Queue
            </button>
          </div>

          <label className="flex cursor-pointer flex-col items-center justify-center rounded-xl border border-dashed border-slate-300 bg-slate-50 px-4 py-6 text-center hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-800/50">
            <UploadCloud className="h-6 w-6 text-[#1D4ED8]" aria-hidden="true" />
            <span className="mt-2 text-sm font-medium text-slate-800 dark:text-slate-200">
              {file ? file.name : 'Choose a CSV file'}
            </span>
            <input
              type="file"
              accept=".csv,text/csv"
              className="sr-only"
              onChange={(e) => setFile(e.target.files?.[0] || null)}
            />
          </label>

          <div className="flex justify-end gap-3">
            <button
              type="submit"
              disabled={!file || submitting}
              className="rounded-lg bg-[#1D4ED8] px-4 py-2 text-sm font-medium text-white hover:bg-[#1E40AF] disabled:opacity-50"
            >
              {submitting ? 'Working...' : mode === 'direct' ? 'Upload & Import' : 'Enqueue Job'}
            </button>
          </div>
        </form>

        {report && (
          <div className="rounded-lg border border-slate-200 p-4 text-sm dark:border-slate-800">
            <div className="font-semibold text-slate-900 dark:text-slate-100">
              Import Summary: {report.imported_count} imported · {report.failed_count} failed
            </div>
            {report.errors.length > 0 && (
              <ul className="mt-2 max-h-40 space-y-1 overflow-y-auto text-xs text-red-700 dark:text-red-300">
                {report.errors.map((e, i) => (
                  <li key={i} className="font-mono">
                    Row {e.row_number} ({e.student_code || 'N/A'}): {e.error}
                  </li>
                ))}
              </ul>
            )}
          </div>
        )}

        <div className="border-t border-slate-200 pt-4 dark:border-slate-800">
          <div className="flex items-center justify-between">
            <h3 className="text-xs font-semibold text-slate-700 dark:text-slate-300">
              Batch Import Queue (FIFO LinkedQueue)
            </h3>
            <button
              type="button"
              onClick={() => void handleProcessQueue()}
              disabled={submitting || !queueJobs.some((j) => j.status === 'Pending')}
              className="rounded-lg border border-slate-200 px-3 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50 dark:border-slate-700 dark:text-slate-300"
            >
              Process Pending FIFO
            </button>
          </div>
          {queueJobs.length > 0 && (
            <div className="mt-2 max-h-36 space-y-1.5 overflow-y-auto text-xs">
              {queueJobs.slice(0, 6).map((j) => (
                <div
                  key={j.id}
                  className="flex items-center justify-between rounded-lg bg-slate-50 px-3 py-1.5 dark:bg-slate-800"
                >
                  <span className="font-mono">{j.id.slice(0, 8)}</span>
                  <span className="font-medium">{j.status}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </Modal>
  );
};
