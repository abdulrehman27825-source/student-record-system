import React, { useCallback, useEffect, useState } from 'react';
import { GitBranch, Plus } from 'lucide-react';
import { coursesApi } from '../api/courses';
import { EmptyState } from '../components/common/EmptyState';
import { Modal } from '../components/common/Modal';
import { Pagination } from '../components/common/Pagination';
import { TableSkeleton } from '../components/common/Skeleton';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import type { Department } from '../types/api';
import type { Course, CourseGraphResponse } from '../types/course';

export default function CoursesPage() {
  const { hasPermission } = useAuth();
  const { showToast } = useToast();
  const canManage = hasPermission('courses:manage');

  const [courses, setCourses] = useState<Course[]>([]);
  const [departments, setDepartments] = useState<Department[]>([]);
  const [graph, setGraph] = useState<CourseGraphResponse | null>(null);
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [totalPages, setTotalPages] = useState(0);
  const [loading, setLoading] = useState(true);

  const [modalOpen, setModalOpen] = useState(false);
  const [code, setCode] = useState('');
  const [title, setTitle] = useState('');
  const [credits, setCredits] = useState(3);
  const [deptId, setDeptId] = useState('');
  const [semester, setSemester] = useState(1);
  const [prereqIds, setPrereqIds] = useState<string[]>([]);
  const [saving, setSaving] = useState(false);

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const [cRes, dRes, gRes] = await Promise.all([
        coursesApi.list({ page, page_size: 20 }),
        departments.length ? Promise.resolve(departments) : coursesApi.departments(),
        coursesApi.prerequisiteGraph(),
      ]);
      setCourses(cRes.items);
      setTotal(cRes.total);
      setTotalPages(cRes.total_pages);
      if (!departments.length) {
        setDepartments(dRes);
        if (dRes[0]) setDeptId(dRes[0].id);
      }
      setGraph(gRes);
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to load courses.', 'error');
    } finally {
      setLoading(false);
    }
  }, [page, departments, showToast]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const handleCreateCourse = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      await coursesApi.create({
        course_code: code.trim().toUpperCase(),
        title: title.trim(),
        credit_hours: credits,
        department_id: deptId,
        semester,
        prerequisite_ids: prereqIds,
      });
      showToast('Course created.', 'success');
      setModalOpen(false);
      setCode('');
      setTitle('');
      setPrereqIds([]);
      void loadData();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Unable to create course.', 'error');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-base font-semibold text-slate-900 dark:text-slate-100">
            Academic Course Catalog
          </h2>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Prerequisites are validated as a Directed Acyclic Graph (DAG) via AdjacencyListGraph
          </p>
        </div>
        {canManage && (
          <button
            type="button"
            onClick={() => setModalOpen(true)}
            className="inline-flex items-center gap-1.5 rounded-lg bg-[#0F2547] px-4 py-2 text-sm font-medium text-white hover:bg-[#163361]"
          >
            <Plus className="h-4 w-4" aria-hidden="true" />
            Add Course
          </button>
        )}
      </div>

      {/* Prerequisite Graph Topological Summary */}
      {graph && (
        <section className="rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
          <div className="flex items-center gap-2 text-sm font-semibold text-slate-900 dark:text-slate-100">
            <GitBranch className="h-4 w-4 text-[#0D9488]" aria-hidden="true" />
            <span>Prerequisite Topological Order (Kahn&apos;s Algorithm)</span>
          </div>
          <p className="mt-2 font-mono text-xs leading-relaxed text-slate-700 dark:text-slate-300">
            {graph.topological_order.length > 0
              ? graph.topological_order.join('  →  ')
              : 'No courses available.'}
          </p>
          {graph.edges.length > 0 && (
            <div className="mt-3 border-t border-slate-100 pt-3 text-xs text-slate-500 dark:border-slate-800">
              Edges:{' '}
              {graph.edges.map((e, i) => (
                <span key={i} className="mr-3 font-mono">
                  {e.source} → {e.target}
                </span>
              ))}
            </div>
          )}
        </section>
      )}

      {loading ? (
        <TableSkeleton rows={6} cols={5} />
      ) : courses.length === 0 ? (
        <EmptyState title="No courses configured" description="Create courses to enable enrollments and grading." />
      ) : (
        <div className="overflow-hidden rounded-xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 bg-slate-50 text-xs font-semibold text-slate-600 dark:border-slate-800 dark:bg-slate-900/70 dark:text-slate-400">
                <tr>
                  <th className="px-4 py-3">Code</th>
                  <th className="px-4 py-3">Title</th>
                  <th className="px-4 py-3">Department · Sem</th>
                  <th className="px-4 py-3 text-right">Credits</th>
                  <th className="px-4 py-3">Prerequisites</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {courses.map((c) => (
                  <tr key={c.id} className="hover:bg-slate-50 dark:hover:bg-slate-800/40">
                    <td className="px-4 py-3 font-mono text-xs font-semibold text-[#1D4ED8]">
                      {c.course_code}
                    </td>
                    <td className="px-4 py-3 font-medium text-slate-900 dark:text-slate-100">
                      {c.title}
                    </td>
                    <td className="px-4 py-3 text-xs text-slate-600 dark:text-slate-300">
                      {c.department.code} · Sem {c.semester}
                    </td>
                    <td className="px-4 py-3 text-right font-mono tabular-nums">{c.credit_hours}</td>
                    <td className="px-4 py-3 font-mono text-xs text-slate-500">
                      {c.prerequisites.length > 0
                        ? c.prerequisites.map((p) => p.course_code).join(', ')
                        : 'None'}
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

      <Modal open={modalOpen} title="Add New Course" onClose={() => setModalOpen(false)}>
        <form onSubmit={(e) => void handleCreateCourse(e)} className="space-y-4">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label htmlFor="c-code" className="block text-xs font-medium">
                Course Code *
              </label>
              <input
                id="c-code"
                required
                value={code}
                onChange={(e) => setCode(e.target.value)}
                placeholder="CS-401"
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm dark:border-slate-700 dark:bg-slate-800"
              />
            </div>
            <div>
              <label htmlFor="c-dept" className="block text-xs font-medium">
                Department *
              </label>
              <select
                id="c-dept"
                value={deptId}
                onChange={(e) => setDeptId(e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm dark:border-slate-700 dark:bg-slate-800"
              >
                {departments.map((d) => (
                  <option key={d.id} value={d.id}>
                    {d.code} - {d.name}
                  </option>
                ))}
              </select>
            </div>
          </div>
          <div>
            <label htmlFor="c-title" className="block text-xs font-medium">
              Course Title *
            </label>
            <input
              id="c-title"
              required
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm dark:border-slate-700 dark:bg-slate-800"
            />
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label htmlFor="c-cr" className="block text-xs font-medium">
                Credit Hours (1-6)
              </label>
              <input
                id="c-cr"
                type="number"
                min={1}
                max={6}
                value={credits}
                onChange={(e) => setCredits(Number(e.target.value))}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm dark:border-slate-700 dark:bg-slate-800"
              />
            </div>
            <div>
              <label htmlFor="c-sem" className="block text-xs font-medium">
                Semester (1-8)
              </label>
              <input
                id="c-sem"
                type="number"
                min={1}
                max={8}
                value={semester}
                onChange={(e) => setSemester(Number(e.target.value))}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm dark:border-slate-700 dark:bg-slate-800"
              />
            </div>
          </div>
          <div>
            <span className="block text-xs font-medium">Prerequisites (Optional)</span>
            <div className="mt-1.5 grid max-h-32 grid-cols-2 gap-1.5 overflow-y-auto rounded-lg border border-slate-200 p-2 dark:border-slate-700">
              {courses.map((c) => (
                <label key={c.id} className="flex items-center gap-2 text-xs">
                  <input
                    type="checkbox"
                    checked={prereqIds.includes(c.id)}
                    onChange={(e) =>
                      setPrereqIds((prev) =>
                        e.target.checked ? [...prev, c.id] : prev.filter((id) => id !== c.id)
                      )
                    }
                  />
                  <span className="font-mono">{c.course_code}</span>
                </label>
              ))}
            </div>
          </div>
          <div className="flex justify-end gap-3 pt-2">
            <button
              type="button"
              onClick={() => setModalOpen(false)}
              className="rounded-lg border border-slate-200 px-4 py-2 text-sm dark:border-slate-700"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={saving}
              className="rounded-lg bg-[#0F2547] px-4 py-2 text-sm font-medium text-white"
            >
              {saving ? 'Saving...' : 'Create Course'}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
