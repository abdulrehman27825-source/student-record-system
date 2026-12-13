import React, { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Download,
  Edit3,
  Plus,
  RotateCcw,
  Search,
  Trash2,
  Undo2,
  Upload,
} from 'lucide-react';
import { coursesApi } from '../api/courses';
import { studentsApi } from '../api/students';
import { EmptyState } from '../components/common/EmptyState';
import { Pagination } from '../components/common/Pagination';
import { TableSkeleton } from '../components/common/Skeleton';
import { StudentFormModal } from '../components/common/StudentFormModal';
import { CsvImportModal } from '../components/students/CsvImportModal';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import type { Department } from '../types/api';
import type { DsaMetrics, SortAlgorithm, Student } from '../types/student';

export default function StudentsPage() {
  const { hasPermission } = useAuth();
  const { showToast } = useToast();

  const [students, setStudents] = useState<Student[]>([]);
  const [departments, setDepartments] = useState<Department[]>([]);
  const [total, setTotal] = useState(0);
  const [totalPages, setTotalPages] = useState(0);
  const [metrics, setMetrics] = useState<DsaMetrics | null>(null);
  const [loading, setLoading] = useState(true);

  const [page, setPage] = useState(1);
  const [searchInput, setSearchInput] = useState('');
  const [debouncedSearch, setDebouncedSearch] = useState('');
  const [departmentId, setDepartmentId] = useState('');
  const [semester, setSemester] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [includeDeleted, setIncludeDeleted] = useState(false);
  const [sortBy, setSortBy] = useState('created_at');
  const [sortOrder, setSortOrder] = useState<'asc' | 'desc'>('desc');
  const [dsaSort, setDsaSort] = useState<SortAlgorithm | ''>('');
  const [minCgpa, setMinCgpa] = useState('');
  const [maxCgpa, setMaxCgpa] = useState('');

  // HashTable / Binary Search quick ID lookup
  const [lookupQuery, setLookupQuery] = useState('');
  const [lookupMethod, setLookupMethod] = useState<'hash' | 'binary_iterative' | 'linear'>('hash');
  const [lookupMetrics, setLookupMetrics] = useState<DsaMetrics | null>(null);

  const [formOpen, setFormOpen] = useState(false);
  const [editingStudent, setEditingStudent] = useState<Student | null>(null);
  const [importOpen, setImportOpen] = useState(false);

  // 350ms debounce for search
  useEffect(() => {
    const timer = window.setTimeout(() => {
      setDebouncedSearch(searchInput);
      setPage(1);
    }, 350);
    return () => window.clearTimeout(timer);
  }, [searchInput]);

  useEffect(() => {
    void coursesApi.departments().then(setDepartments).catch(() => undefined);
  }, []);

  const loadStudents = useCallback(async () => {
    setLoading(true);
    try {
      const res = await studentsApi.list({
        page,
        page_size: 20,
        search: debouncedSearch || undefined,
        department_id: departmentId || undefined,
        semester: semester ? Number(semester) : undefined,
        status: statusFilter || undefined,
        include_deleted: includeDeleted,
        sort_by: sortBy,
        sort_order: sortOrder,
        dsa_sort: dsaSort || undefined,
        min_cgpa: minCgpa !== '' ? Number(minCgpa) : undefined,
        max_cgpa: maxCgpa !== '' ? Number(maxCgpa) : undefined,
      });
      setStudents(res.items);
      setTotal(res.total);
      setTotalPages(res.total_pages);
      setMetrics(res.metrics);
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to load students.', 'error');
    } finally {
      setLoading(false);
    }
  }, [
    page,
    debouncedSearch,
    departmentId,
    semester,
    statusFilter,
    includeDeleted,
    sortBy,
    sortOrder,
    dsaSort,
    minCgpa,
    maxCgpa,
    showToast,
  ]);

  useEffect(() => {
    void loadStudents();
  }, [loadStudents]);

  const handleDsaLookup = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!lookupQuery.trim()) return;
    try {
      const res = await studentsApi.lookup(lookupQuery.trim(), lookupMethod, 'student_code');
      setLookupMetrics(res.metrics);
      if (res.student) {
        setStudents([res.student]);
        setTotal(1);
        setTotalPages(1);
      } else {
        showToast(`No student found for code "${lookupQuery.trim()}".`, 'info');
      }
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Lookup failed.', 'error');
    }
  };

  const handleSoftDelete = async (stu: Student) => {
    try {
      await studentsApi.softDelete(stu.id);
      showToast(`Soft-deleted ${stu.student_code}. Use Undo to revert.`, 'info');
      void loadStudents();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Delete failed.', 'error');
    }
  };

  const handleRestore = async (stu: Student) => {
    try {
      await studentsApi.restore(stu.id);
      showToast(`Restored ${stu.student_code}.`, 'success');
      void loadStudents();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Restore failed.', 'error');
    }
  };

  const handleUndo = async () => {
    try {
      const reverted = await studentsApi.undo();
      showToast(`Stack Undo reverted latest change on ${reverted.student_code}.`, 'success');
      void loadStudents();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Nothing to undo.', 'info');
    }
  };

  const handleExportCsv = async () => {
    try {
      const blob = await studentsApi.exportCsv(departmentId || undefined, statusFilter || undefined);
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'srms_students.csv';
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Export failed.', 'error');
    }
  };

  const canCreate = hasPermission('students:create');
  const canUpdate = hasPermission('students:update');
  const canDelete = hasPermission('students:delete');
  const canRestore = hasPermission('students:restore');
  const canImport = hasPermission('students:import');
  const canExport = hasPermission('students:export');

  return (
    <div className="space-y-5">
      {/* Top Action Bar */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2">
          {canCreate && (
            <button
              type="button"
              onClick={() => {
                setEditingStudent(null);
                setFormOpen(true);
              }}
              className="inline-flex items-center gap-1.5 rounded-lg bg-[#0F2547] px-4 py-2 text-sm font-medium text-white hover:bg-[#163361] whitespace-nowrap shrink-0"
            >
              <Plus className="h-4 w-4" aria-hidden="true" />
              Add Student
            </button>
          )}
          {canRestore && (
            <button
              type="button"
              onClick={() => void handleUndo()}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200 whitespace-nowrap shrink-0"
            >
              <Undo2 className="h-4 w-4 text-[#0D9488]" aria-hidden="true" />
              Stack Undo
            </button>
          )}
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {canImport && (
            <button
              type="button"
              onClick={() => setImportOpen(true)}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200 whitespace-nowrap shrink-0"
            >
              <Upload className="h-4 w-4" aria-hidden="true" />
              Import CSV
            </button>
          )}
          {canExport && (
            <button
              type="button"
              onClick={() => void handleExportCsv()}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200 whitespace-nowrap shrink-0"
            >
              <Download className="h-4 w-4" aria-hidden="true" />
              Export CSV
            </button>
          )}
        </div>
      </div>

      {/* Filters & DSA Sort/Lookup Bar */}
      <section className="space-y-3 rounded-xl border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-6">
          <div className="lg:col-span-2">
            <label htmlFor="stu-search" className="block text-xs font-medium text-slate-600 dark:text-slate-400">
              Search Name, Student ID, Reg No, or Email
            </label>
            <div className="relative mt-1">
              <Search className="pointer-events-none absolute top-2.5 left-3 h-4 w-4 text-slate-400" aria-hidden="true" />
              <input
                id="stu-search"
                type="search"
                value={searchInput}
                onChange={(e) => setSearchInput(e.target.value)}
                placeholder="Search students..."
                className="w-full rounded-lg border border-slate-300 bg-white py-1.5 pr-3 pl-9 text-sm text-slate-900 focus:border-[#1D4ED8] focus:outline-none dark:border-slate-700 dark:bg-slate-800 dark:text-slate-100"
              />
            </div>
          </div>

          <div>
            <label htmlFor="stu-f-dept" className="block text-xs font-medium text-slate-600 dark:text-slate-400">
              Department
            </label>
            <select
              id="stu-f-dept"
              value={departmentId}
              onChange={(e) => {
                setDepartmentId(e.target.value);
                setPage(1);
              }}
              className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-sm text-slate-900 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-100"
            >
              <option value="">All</option>
              {departments.map((d) => (
                <option key={d.id} value={d.id}>
                  {d.code}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label htmlFor="stu-f-sem" className="block text-xs font-medium text-slate-600 dark:text-slate-400">
              Semester
            </label>
            <select
              id="stu-f-sem"
              value={semester}
              onChange={(e) => {
                setSemester(e.target.value);
                setPage(1);
              }}
              className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-sm text-slate-900 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-100"
            >
              <option value="">All</option>
              {[1, 2, 3, 4, 5, 6, 7, 8].map((s) => (
                <option key={s} value={s}>
                  Sem {s}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label htmlFor="stu-f-status" className="block text-xs font-medium text-slate-600 dark:text-slate-400">
              Status
            </label>
            <select
              id="stu-f-status"
              value={statusFilter}
              onChange={(e) => {
                setStatusFilter(e.target.value);
                setPage(1);
              }}
              className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-sm text-slate-900 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-100"
            >
              <option value="">All</option>
              <option value="Active">Active</option>
              <option value="Inactive">Inactive</option>
              <option value="Graduated">Graduated</option>
              <option value="Suspended">Suspended</option>
            </select>
          </div>

          <div>
            <label htmlFor="stu-dsa-sort" className="block text-xs font-medium text-slate-600 dark:text-slate-400">
              Custom DSA Sort
            </label>
            <select
              id="stu-dsa-sort"
              value={dsaSort}
              onChange={(e) => {
                setDsaSort(e.target.value as SortAlgorithm | '');
                if (e.target.value && sortBy === 'created_at') setSortBy('cgpa');
                setPage(1);
              }}
              className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-sm text-slate-900 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-100"
            >
              <option value="">SQL Default</option>
              <option value="merge">Merge Sort</option>
              <option value="quick">Quick Sort</option>
              <option value="heap">Heap Sort</option>
              <option value="insertion">Insertion Sort</option>
              <option value="selection">Selection Sort</option>
              <option value="bubble">Bubble Sort</option>
            </select>
          </div>
        </div>

        {/* Second row: Sort field, BST CGPA Range, Hash/Binary Lookup, Deleted toggle */}
        <div className="flex flex-wrap items-end justify-between gap-3 border-t border-slate-100 pt-3 dark:border-slate-800">
          <div className="flex flex-wrap items-end gap-2">
            <div>
              <label htmlFor="stu-sort-by" className="block text-xs text-slate-500">
                Sort Field
              </label>
              <select
                id="stu-sort-by"
                value={sortBy}
                onChange={(e) => setSortBy(e.target.value)}
                className="mt-1 rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-xs dark:border-slate-700 dark:bg-slate-800"
              >
                <option value="created_at">Created Date</option>
                <option value="full_name">Full Name</option>
                <option value="student_code">Student ID</option>
                <option value="cgpa">CGPA</option>
                <option value="enrollment_date">Enrollment Date</option>
              </select>
            </div>
            <div>
              <label htmlFor="stu-sort-dir" className="block text-xs text-slate-500">
                Direction
              </label>
              <select
                id="stu-sort-dir"
                value={sortOrder}
                onChange={(e) => setSortOrder(e.target.value as 'asc' | 'desc')}
                className="mt-1 rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-xs dark:border-slate-700 dark:bg-slate-800"
              >
                <option value="asc">Ascending</option>
                <option value="desc">Descending</option>
              </select>
            </div>
            <div>
              <label htmlFor="bst-min" className="block text-xs text-slate-500">
                BST CGPA Min
              </label>
              <input
                id="bst-min"
                type="number"
                step="0.1"
                min="0"
                max="4"
                placeholder="0.0"
                value={minCgpa}
                onChange={(e) => setMinCgpa(e.target.value)}
                className="mt-1 w-20 rounded-lg border border-slate-300 bg-white px-2 py-1 text-xs tabular-nums dark:border-slate-700 dark:bg-slate-800"
              />
            </div>
            <div>
              <label htmlFor="bst-max" className="block text-xs text-slate-500">
                BST CGPA Max
              </label>
              <input
                id="bst-max"
                type="number"
                step="0.1"
                min="0"
                max="4"
                placeholder="4.0"
                value={maxCgpa}
                onChange={(e) => setMaxCgpa(e.target.value)}
                className="mt-1 w-20 rounded-lg border border-slate-300 bg-white px-2 py-1 text-xs tabular-nums dark:border-slate-700 dark:bg-slate-800"
              />
            </div>

            {canRestore && (
              <label className="ml-2 inline-flex items-center gap-1.5 text-xs text-slate-600 dark:text-slate-300">
                <input
                  type="checkbox"
                  checked={includeDeleted}
                  onChange={(e) => {
                    setIncludeDeleted(e.target.checked);
                    setPage(1);
                  }}
                />
                Show Soft-Deleted
              </label>
            )}
          </div>

          <form onSubmit={(e) => void handleDsaLookup(e)} className="flex flex-wrap items-center gap-1.5">
            <select
              aria-label="Lookup algorithm"
              value={lookupMethod}
              onChange={(e) => setLookupMethod(e.target.value as 'hash' | 'binary_iterative' | 'linear')}
              className="rounded-lg border border-slate-300 bg-white px-2 py-1 text-xs dark:border-slate-700 dark:bg-slate-800"
            >
              <option value="hash">HashTable O(1)</option>
              <option value="binary_iterative">Binary Search O(log n)</option>
              <option value="linear">Linear Search O(n)</option>
            </select>
            <input
              type="text"
              value={lookupQuery}
              onChange={(e) => setLookupQuery(e.target.value)}
              placeholder="Exact Student ID..."
              aria-label="Exact student ID lookup"
              className="w-36 rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-xs dark:border-slate-700 dark:bg-slate-800"
            />
            <button
              type="submit"
              className="rounded-lg bg-[#0D9488] px-3 py-1 text-xs font-medium text-white hover:bg-[#0F766E] whitespace-nowrap"
            >
              DSA Lookup
            </button>
          </form>
        </div>

        {(metrics || lookupMetrics) && (
          <div className="flex flex-wrap items-center gap-4 border-t border-slate-100 pt-2.5 text-xs text-slate-600 dark:border-slate-800 dark:text-slate-400">
            {metrics && (
              <span className="font-mono">
                DSA Execution: {metrics.algorithm} · n={metrics.input_size} · comparisons=
                {metrics.comparisons} · swaps={metrics.swaps} · {metrics.execution_time_ms} ms
              </span>
            )}
            {lookupMetrics && (
              <span className="font-mono text-[#0D9488]">
                Lookup ({lookupMetrics.algorithm}): probes/comparisons={lookupMetrics.comparisons} ·{' '}
                {lookupMetrics.execution_time_ms} ms
              </span>
            )}
          </div>
        )}
      </section>

      {/* Data Table */}
      {loading ? (
        <TableSkeleton rows={8} cols={6} />
      ) : students.length === 0 ? (
        <EmptyState
          title="No students match your filters"
          description="Adjust your search query or add a new student record to the directory."
          actionLabel={canCreate ? 'Add Student' : undefined}
          onAction={
            canCreate
              ? () => {
                  setEditingStudent(null);
                  setFormOpen(true);
                }
              : undefined
          }
        />
      ) : (
        <div className="overflow-hidden rounded-xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 bg-slate-50 text-xs font-semibold text-slate-600 dark:border-slate-800 dark:bg-slate-900/70 dark:text-slate-400">
                <tr>
                  <th className="px-4 py-3">Student ID</th>
                  <th className="px-4 py-3">Name & Email</th>
                  <th className="px-4 py-3">Dept · Sem</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3 text-right">CGPA</th>
                  <th className="px-4 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {students.map((stu) => (
                  <tr
                    key={stu.id}
                    className={`hover:bg-slate-50 dark:hover:bg-slate-800/50 ${
                      stu.is_deleted ? 'opacity-60' : ''
                    }`}
                  >
                    <td className="px-4 py-3 font-mono text-xs whitespace-nowrap">
                      <Link
                        to={`/students/${stu.id}`}
                        className="font-semibold text-[#1D4ED8] hover:underline"
                      >
                        {stu.student_code}
                      </Link>
                      <div className="text-slate-500">{stu.registration_number}</div>
                    </td>
                    <td className="px-4 py-3">
                      <Link
                        to={`/students/${stu.id}`}
                        className="font-medium text-slate-900 hover:text-[#1D4ED8] dark:text-slate-100"
                      >
                        {stu.full_name}
                      </Link>
                      <div className="text-xs text-slate-500">{stu.email}</div>
                    </td>
                    <td className="px-4 py-3 text-xs text-slate-700 dark:text-slate-300 whitespace-nowrap">
                      {stu.department.code} · Sem {stu.semester} ({stu.section})
                    </td>
                    <td className="px-4 py-3 text-xs whitespace-nowrap">
                      <span
                        className={`font-medium ${
                          stu.is_deleted
                            ? 'text-red-600'
                            : stu.status === 'Active'
                              ? 'text-emerald-700 dark:text-emerald-400'
                              : stu.status === 'Suspended'
                                ? 'text-red-600'
                                : 'text-amber-700 dark:text-amber-400'
                        }`}
                      >
                        {stu.is_deleted ? 'Deleted' : stu.status}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-right font-mono font-semibold text-slate-900 tabular-nums dark:text-slate-100">
                      {Number(stu.cgpa).toFixed(2)}
                    </td>
                    <td className="px-4 py-3 text-right whitespace-nowrap">
                      <div className="inline-flex items-center gap-1.5">
                        {canUpdate && !stu.is_deleted && (
                          <button
                            type="button"
                            onClick={() => {
                              setEditingStudent(stu);
                              setFormOpen(true);
                            }}
                            aria-label={`Edit ${stu.full_name}`}
                            className="rounded-lg p-1.5 text-slate-600 hover:bg-slate-100 hover:text-[#1D4ED8] dark:text-slate-400 dark:hover:bg-slate-800"
                          >
                            <Edit3 className="h-4 w-4" aria-hidden="true" />
                          </button>
                        )}
                        {canDelete && !stu.is_deleted && (
                          <button
                            type="button"
                            onClick={() => void handleSoftDelete(stu)}
                            aria-label={`Soft delete ${stu.full_name}`}
                            className="rounded-lg p-1.5 text-slate-600 hover:bg-red-50 hover:text-red-600 dark:text-slate-400 dark:hover:bg-red-950/50"
                          >
                            <Trash2 className="h-4 w-4" aria-hidden="true" />
                          </button>
                        )}
                        {canRestore && stu.is_deleted && (
                          <button
                            type="button"
                            onClick={() => void handleRestore(stu)}
                            aria-label={`Restore ${stu.full_name}`}
                            className="inline-flex items-center gap-1 rounded-lg border border-emerald-300 px-2 py-1 text-xs font-medium text-emerald-700 hover:bg-emerald-50"
                          >
                            <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
                            Restore
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <Pagination
            page={page}
            totalPages={totalPages}
            total={total}
            pageSize={20}
            onPageChange={setPage}
          />
        </div>
      )}

      <StudentFormModal
        open={formOpen}
        onClose={() => setFormOpen(false)}
        onSaved={() => void loadStudents()}
        departments={departments}
        initialStudent={editingStudent}
      />

      <CsvImportModal
        open={importOpen}
        onClose={() => setImportOpen(false)}
        onImported={() => void loadStudents()}
      />
    </div>
  );
}
