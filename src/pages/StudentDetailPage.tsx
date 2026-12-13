import React, { useCallback, useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ArrowLeft, Camera, FileDown } from 'lucide-react';
import { enrollmentsApi } from '../api/enrollments';
import { studentsApi } from '../api/students';
import { TableSkeleton } from '../components/common/Skeleton';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import type { StudentTranscript } from '../types/course';
import type { Student } from '../types/student';

export default function StudentDetailPage() {
  const { id } = useParams<{ id: string }>();
  const { hasPermission } = useAuth();
  const { showToast } = useToast();

  const [student, setStudent] = useState<Student | null>(null);
  const [transcript, setTranscript] = useState<StudentTranscript | null>(null);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);

  const loadProfile = useCallback(async () => {
    if (!id) return;
    setLoading(true);
    try {
      const [stu, tr] = await Promise.all([
        studentsApi.get(id),
        enrollmentsApi.transcript(id),
      ]);
      setStudent(stu);
      setTranscript(tr);
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Unable to load student profile.', 'error');
    } finally {
      setLoading(false);
    }
  }, [id, showToast]);

  useEffect(() => {
    void loadProfile();
  }, [loadProfile]);

  const handleAvatarChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file || !student) return;
    if (file.size > 2 * 1024 * 1024) {
      showToast('Profile image must be 2 MB or smaller.', 'error');
      return;
    }
    setUploading(true);
    try {
      const updated = await studentsApi.uploadAvatar(student.id, file);
      setStudent(updated);
      showToast('Profile image uploaded.', 'success');
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Upload failed.', 'error');
    } finally {
      setUploading(false);
    }
  };

  const handleDownloadPdf = async () => {
    if (!student) return;
    try {
      const blob = await studentsApi.exportPdf(student.id);
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${student.student_code}_profile.pdf`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'PDF export failed.', 'error');
    }
  };

  if (loading) return <TableSkeleton rows={6} cols={4} />;
  if (!student) {
    return (
      <div className="rounded-xl border border-slate-200 bg-white p-8 text-center dark:border-slate-800 dark:bg-slate-900">
        <p className="text-sm text-slate-600 dark:text-slate-400">Student record not found.</p>
        <Link to="/students" className="mt-3 inline-block text-sm font-medium text-[#1D4ED8] hover:underline">
          Back to Students
        </Link>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Link
          to="/students"
          className="inline-flex items-center gap-1.5 text-sm font-medium text-slate-600 hover:text-slate-900 dark:text-slate-400 dark:hover:text-slate-100"
        >
          <ArrowLeft className="h-4 w-4" aria-hidden="true" />
          Back to Directory
        </Link>

        <button
          type="button"
          onClick={() => void handleDownloadPdf()}
          className="inline-flex items-center gap-2 rounded-lg bg-[#0F2547] px-4 py-2 text-sm font-medium text-white hover:bg-[#163361] whitespace-nowrap"
        >
          <FileDown className="h-4 w-4" aria-hidden="true" />
          Export Profile PDF
        </button>
      </div>

      {/* Profile Summary Card */}
      <section className="rounded-xl border border-slate-200 bg-white p-6 dark:border-slate-800 dark:bg-slate-900">
        <div className="flex flex-wrap items-start gap-6">
          <div className="relative flex h-24 w-24 shrink-0 items-center justify-center overflow-hidden rounded-xl border border-slate-200 bg-slate-100 text-xl font-bold text-[#0F2547] dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200">
            {student.profile_image_url ? (
              <img
                src={student.profile_image_url}
                alt={student.full_name}
                referrerPolicy="no-referrer"
                className="h-full w-full object-cover"
              />
            ) : (
              student.full_name
                .split(' ')
                .slice(0, 2)
                .map((w) => w[0])
                .join('')
                .toUpperCase()
            )}
            {hasPermission('students:update') && (
              <label
                title="Upload profile photo (JPEG/PNG/WebP, max 2 MB)"
                className="absolute right-1 bottom-1 cursor-pointer rounded-lg bg-white/95 p-1.5 text-slate-700 shadow hover:bg-white dark:bg-slate-900/95 dark:text-slate-200"
              >
                <Camera className="h-3.5 w-3.5" aria-hidden="true" />
                <input
                  type="file"
                  accept="image/jpeg,image/png,image/webp"
                  disabled={uploading}
                  className="sr-only"
                  onChange={(e) => void handleAvatarChange(e)}
                />
              </label>
            )}
          </div>

          <div className="flex-1 min-w-[240px]">
            <div className="flex flex-wrap items-baseline justify-between gap-2">
              <div>
                <h2 className="text-xl font-bold text-slate-900 dark:text-slate-100">
                  {student.full_name}
                </h2>
                <p className="mt-0.5 font-mono text-xs text-slate-500">
                  {student.student_code} · {student.registration_number} · {student.department.name}
                </p>
              </div>
              <div className="text-right">
                <span className="block text-xs text-slate-500">Cumulative GPA</span>
                <span className="font-mono text-2xl font-bold text-[#0D9488] tabular-nums">
                  {Number(student.cgpa).toFixed(2)}
                </span>
              </div>
            </div>

            <dl className="mt-5 grid grid-cols-1 gap-x-6 gap-y-3 border-t border-slate-100 pt-4 text-sm sm:grid-cols-3 dark:border-slate-800">
              <div>
                <dt className="text-xs text-slate-500">Father Name</dt>
                <dd className="font-medium">{student.father_name}</dd>
              </div>
              <div>
                <dt className="text-xs text-slate-500">Email</dt>
                <dd className="font-medium break-all">{student.email}</dd>
              </div>
              <div>
                <dt className="text-xs text-slate-500">Phone</dt>
                <dd className="font-mono">{student.phone}</dd>
              </div>
              <div>
                <dt className="text-xs text-slate-500">Semester / Section</dt>
                <dd className="font-medium">
                  Semester {student.semester} · Section {student.section}
                </dd>
              </div>
              <div>
                <dt className="text-xs text-slate-500">Status</dt>
                <dd className="font-medium">{student.status}</dd>
              </div>
              <div>
                <dt className="text-xs text-slate-500">Enrollment Date</dt>
                <dd className="font-mono">{student.enrollment_date}</dd>
              </div>
              <div className="sm:col-span-3">
                <dt className="text-xs text-slate-500">Address</dt>
                <dd>{student.address}</dd>
              </div>
            </dl>
          </div>
        </div>
      </section>

      {/* Semester GPA Summary & Transcript */}
      {transcript && (
        <section className="rounded-xl border border-slate-200 bg-white p-6 dark:border-slate-800 dark:bg-slate-900">
          <h3 className="text-sm font-semibold text-slate-900 dark:text-slate-100">
            Academic Transcript & Semester GPA
          </h3>

          {transcript.semesters.length > 0 && (
            <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-4">
              {transcript.semesters.map((s) => (
                <div
                  key={s.semester}
                  className="rounded-lg border border-slate-200 p-3 dark:border-slate-800"
                >
                  <div className="text-xs text-slate-500">
                    Semester {s.semester} · {s.total_credits} cr
                  </div>
                  <div className="mt-1 font-mono text-lg font-bold text-[#1D4ED8] tabular-nums">
                    {Number(s.semester_gpa).toFixed(2)}
                  </div>
                </div>
              ))}
            </div>
          )}

          <div className="mt-5 overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 text-xs font-medium text-slate-500 dark:border-slate-800">
                <tr>
                  <th className="py-2 pr-4">Course</th>
                  <th className="py-2 pr-4">Term</th>
                  <th className="py-2 pr-4 text-right">Credits</th>
                  <th className="py-2 pr-4 text-right">Total</th>
                  <th className="py-2 pr-4 text-right">Grade</th>
                  <th className="py-2 text-right">GPA Points</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {transcript.enrollments.map((enr) => (
                  <tr key={enr.id}>
                    <td className="py-2.5 pr-4">
                      <span className="font-mono text-xs font-semibold">{enr.course.course_code}</span>{' '}
                      · {enr.course.title}
                    </td>
                    <td className="py-2.5 pr-4 text-xs text-slate-500">{enr.academic_term}</td>
                    <td className="py-2.5 pr-4 text-right font-mono tabular-nums">
                      {enr.course.credit_hours}
                    </td>
                    <td className="py-2.5 pr-4 text-right font-mono tabular-nums">
                      {enr.mark ? Number(enr.mark.total_marks).toFixed(1) : '-'}
                    </td>
                    <td className="py-2.5 pr-4 text-right font-mono font-semibold">
                      {enr.mark ? enr.mark.grade_letter : '-'}
                    </td>
                    <td className="py-2.5 text-right font-mono tabular-nums">
                      {enr.mark ? Number(enr.mark.grade_points).toFixed(2) : '-'}
                    </td>
                  </tr>
                ))}
                {transcript.enrollments.length === 0 && (
                  <tr>
                    <td colSpan={6} className="py-6 text-center text-xs text-slate-500">
                      No course enrollments recorded for this student.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </div>
  );
}
