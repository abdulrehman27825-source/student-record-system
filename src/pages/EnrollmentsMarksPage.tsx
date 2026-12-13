import React, { useCallback, useEffect, useState } from 'react';
import { Award, Plus } from 'lucide-react';
import { coursesApi } from '../api/courses';
import { enrollmentsApi } from '../api/enrollments';
import { studentsApi } from '../api/students';
import { EmptyState } from '../components/common/EmptyState';
import { Modal } from '../components/common/Modal';
import { Pagination } from '../components/common/Pagination';
import { TableSkeleton } from '../components/common/Skeleton';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import type { Course, Enrollment } from '../types/course';
import type { Student } from '../types/student';

export default function EnrollmentsMarksPage() {
  const { hasPermission } = useAuth();
  const { showToast } = useToast();
  const canEnroll = hasPermission('enrollments:write');
  const canGrade = hasPermission('marks:write');

  const [enrollments, setEnrollments] = useState<Enrollment[]>([]);
  const [students, setStudents] = useState<Student[]>([]);
  const [courses, setCourses] = useState<Course[]>([]);
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [totalPages, setTotalPages] = useState(0);
  const [loading, setLoading] = useState(true);

  const [enrollOpen, setEnrollOpen] = useState(false);
  const [selectedStudentId, setSelectedStudentId] = useState('');
  const [selectedCourseId, setSelectedCourseId] = useState('');
  const [term, setTerm] = useState('Fall 2026');
  const [semester, setSemester] = useState(3);

  const [gradingTarget, setGradingTarget] = useState<Enrollment | null>(null);
  const [midterm, setMidterm] = useState('22');
  const [sessional, setSessional] = useState('16');
  const [finalScore, setFinalScore] = useState('40');
  const [saving, setSaving] = useState(false);

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const [eRes, sRes, cRes] = await Promise.all([
        enrollmentsApi.list({ page, page_size: 20 }),
        students.length ? Promise.resolve(null) : studentsApi.list({ page: 1, page_size: 100 }),
        courses.length ? Promise.resolve(null) : coursesApi.list({ page: 1, page_size: 100 }),
      ]);
      setEnrollments(eRes.items);
      setTotal(eRes.total);
      setTotalPages(eRes.total_pages);
      if (sRes) {
        setStudents(sRes.items);
        if (sRes.items[0]) setSelectedStudentId(sRes.items[0].id);
      }
      if (cRes) {
        setCourses(cRes.items);
        if (cRes.items[0]) setSelectedCourseId(cRes.items[0].id);
      }
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to load enrollments.', 'error');
    } finally {
      setLoading(false);
    }
  }, [page, students.length, courses.length, showToast]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const handleEnroll = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      await enrollmentsApi.enroll({
        student_id: selectedStudentId,
        course_id: selectedCourseId,
        semester,
        academic_term: term.trim(),
      });
      showToast('Student enrolled in course.', 'success');
      setEnrollOpen(false);
      void loadData();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Enrollment failed.', 'error');
    } finally {
      setSaving(false);
    }
  };

  const handleSaveMarks = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!gradingTarget) return;
    setSaving(true);
    try {
      await enrollmentsApi.upsertMarks(gradingTarget.id, {
        midterm_marks: Number(midterm),
        sessional_marks: Number(sessional),
        final_marks: Number(finalScore),
      });
      showToast('Marks and CGPA updated.', 'success');
      setGradingTarget(null);
      void loadData();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to save marks.', 'error');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-base font-semibold text-slate-900 dark:text-slate-100">
            Course Enrollments & Marks
          </h2>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Prerequisite rules enforced via Graph DAG · Grades & student CGPA compute automatically
          </p>
        </div>
        {canEnroll && (
          <button
            type="button"
            onClick={() => setEnrollOpen(true)}
            className="inline-flex items-center gap-1.5 rounded-lg bg-[#0F2547] px-4 py-2 text-sm font-medium text-white hover:bg-[#163361]"
          >
            <Plus className="h-4 w-4" aria-hidden="true" />
            Enroll Student
          </button>
        )}
      </div>

      {loading ? (
        <TableSkeleton rows={8} cols={6} />
      ) : enrollments.length === 0 ? (
        <EmptyState title="No enrollments found" description="Enroll students in courses to record grades." />
      ) : (
        <div className="overflow-hidden rounded-xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 bg-slate-50 text-xs font-semibold text-slate-600 dark:border-slate-800 dark:bg-slate-900/70 dark:text-slate-400">
                <tr>
                  <th className="px-4 py-3">Student</th>
                  <th className="px-4 py-3">Course</th>
                  <th className="px-4 py-3">Term · Sem</th>
                  <th className="px-4 py-3 text-right">Total / 100</th>
                  <th className="px-4 py-3 text-right">Grade · GPA</th>
                  {canGrade && <th className="px-4 py-3 text-right">Action</th>}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {enrollments.map((enr) => (
                  <tr key={enr.id} className="hover:bg-slate-50 dark:hover:bg-slate-800/40">
                    <td className="px-4 py-3">
                      <div className="font-medium">{enr.student_name}</div>
                      <div className="font-mono text-xs text-slate-500">
                        {enr.student_code} · {enr.department_code}
                      </div>
                    </td>
                    <td className="px-4 py-3">
                      <span className="font-mono text-xs font-semibold text-[#1D4ED8]">
                        {enr.course.course_code}
                      </span>{' '}
                      · {enr.course.title}
                    </td>
                    <td className="px-4 py-3 text-xs text-slate-600 dark:text-slate-300">
                      {enr.academic_term} · Sem {enr.semester}
                    </td>
                    <td className="px-4 py-3 text-right font-mono tabular-nums">
                      {enr.mark ? Number(enr.mark.total_marks).toFixed(1) : '-'}
                    </td>
                    <td className="px-4 py-3 text-right font-mono tabular-nums">
                      {enr.mark
                        ? `${enr.mark.grade_letter} (${Number(enr.mark.grade_points).toFixed(2)})`
                        : 'Pending'}
                    </td>
                    {canGrade && (
                      <td className="px-4 py-3 text-right">
                        <button
                          type="button"
                          onClick={() => {
                            setGradingTarget(enr);
                            setMidterm(enr.mark ? String(enr.mark.midterm_marks) : '24');
                            setSessional(enr.mark ? String(enr.mark.sessional_marks) : '16');
                            setFinalScore(enr.mark ? String(enr.mark.final_marks) : '42');
                          }}
                          className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-200"
                        >
                          <Award className="h-3.5 w-3.5 text-[#0D9488]" aria-hidden="true" />
                          {enr.mark ? 'Edit Marks' : 'Grade'}
                        </button>
                      </td>
                    )}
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

      <Modal open={enrollOpen} title="Enroll Student in Course" onClose={() => setEnrollOpen(false)}>
        <form onSubmit={(e) => void handleEnroll(e)} className="space-y-4">
          <div>
            <label htmlFor="enr-stu" className="block text-xs font-medium">
              Student
            </label>
            <select
              id="enr-stu"
              value={selectedStudentId}
              onChange={(e) => setSelectedStudentId(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm dark:border-slate-700 dark:bg-slate-800"
            >
              {students.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.student_code} - {s.full_name} ({s.department.code})
                </option>
              ))}
            </select>
          </div>
          <div>
            <label htmlFor="enr-crs" className="block text-xs font-medium">
              Course
            </label>
            <select
              id="enr-crs"
              value={selectedCourseId}
              onChange={(e) => setSelectedCourseId(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm dark:border-slate-700 dark:bg-slate-800"
            >
              {courses.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.course_code} - {c.title}
                </option>
              ))}
            </select>
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label htmlFor="enr-term" className="block text-xs font-medium">
                Academic Term
              </label>
              <input
                id="enr-term"
                required
                value={term}
                onChange={(e) => setTerm(e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm dark:border-slate-700 dark:bg-slate-800"
              />
            </div>
            <div>
              <label htmlFor="enr-sem" className="block text-xs font-medium">
                Semester
              </label>
              <input
                id="enr-sem"
                type="number"
                min={1}
                max={8}
                value={semester}
                onChange={(e) => setSemester(Number(e.target.value))}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm dark:border-slate-700 dark:bg-slate-800"
              />
            </div>
          </div>
          <div className="flex justify-end gap-3 pt-2">
            <button
              type="button"
              onClick={() => setEnrollOpen(false)}
              className="rounded-lg border border-slate-200 px-4 py-2 text-sm dark:border-slate-700"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={saving}
              className="rounded-lg bg-[#0F2547] px-4 py-2 text-sm font-medium text-white"
            >
              {saving ? 'Enrolling...' : 'Confirm Enrollment'}
            </button>
          </div>
        </form>
      </Modal>

      <Modal
        open={!!gradingTarget}
        title={gradingTarget ? `Record Marks · ${gradingTarget.course.course_code}` : 'Record Marks'}
        onClose={() => setGradingTarget(null)}
      >
        <form onSubmit={(e) => void handleSaveMarks(e)} className="space-y-4">
          <div className="grid grid-cols-3 gap-3">
            <div>
              <label htmlFor="mk-mid" className="block text-xs font-medium">
                Midterm (0-30)
              </label>
              <input
                id="mk-mid"
                type="number"
                step="0.5"
                min={0}
                max={30}
                value={midterm}
                onChange={(e) => setMidterm(e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm tabular-nums dark:border-slate-700 dark:bg-slate-800"
              />
            </div>
            <div>
              <label htmlFor="mk-ses" className="block text-xs font-medium">
                Sessional (0-20)
              </label>
              <input
                id="mk-ses"
                type="number"
                step="0.5"
                min={0}
                max={20}
                value={sessional}
                onChange={(e) => setSessional(e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm tabular-nums dark:border-slate-700 dark:bg-slate-800"
              />
            </div>
            <div>
              <label htmlFor="mk-fin" className="block text-xs font-medium">
                Final (0-50)
              </label>
              <input
                id="mk-fin"
                type="number"
                step="0.5"
                min={0}
                max={50}
                value={finalScore}
                onChange={(e) => setFinalScore(e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm tabular-nums dark:border-slate-700 dark:bg-slate-800"
              />
            </div>
          </div>
          <p className="font-mono text-xs text-slate-600 dark:text-slate-400">
            Total Preview: {(Number(midterm) + Number(sessional) + Number(finalScore)).toFixed(1)} / 100
          </p>
          <div className="flex justify-end gap-3 pt-2">
            <button
              type="button"
              onClick={() => setGradingTarget(null)}
              className="rounded-lg border border-slate-200 px-4 py-2 text-sm dark:border-slate-700"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={saving}
              className="rounded-lg bg-[#0D9488] px-4 py-2 text-sm font-medium text-white"
            >
              {saving ? 'Saving...' : 'Save Marks'}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
