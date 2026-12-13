import React, { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Award,
  BookOpen,
  Building2,
  GraduationCap,
  RefreshCw,
  UserCheck,
  UserMinus,
  Users,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { coursesApi } from '../api/courses';
import { dashboardApi } from '../api/dashboard';
import { CardGridSkeleton, TableSkeleton } from '../components/common/Skeleton';
import { EmptyState } from '../components/common/EmptyState';
import type { Department } from '../types/api';
import type { Course } from '../types/course';
import type { DashboardResponse } from '../types/dsa';

export default function DashboardPage() {
  const [data, setData] = useState<DashboardResponse | null>(null);
  const [departments, setDepartments] = useState<Department[]>([]);
  const [courses, setCourses] = useState<Course[]>([]);
  const [totalCourses, setTotalCourses] = useState(0);
  const [departmentId, setDepartmentId] = useState('');
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    void coursesApi.departments().then(setDepartments).catch(() => undefined);
  }, []);

  const loadDashboard = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [dashRes, coursesRes] = await Promise.all([
        dashboardApi.get({
          department_id: departmentId || undefined,
          date_from: dateFrom || undefined,
          date_to: dateTo || undefined,
        }),
        coursesApi.list({
          page: 1,
          page_size: 6,
          department_id: departmentId || undefined,
        }),
      ]);
      setData(dashRes);
      setCourses(coursesRes.items);
      setTotalCourses(coursesRes.total);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load dashboard analytics.');
    } finally {
      setLoading(false);
    }
  }, [departmentId, dateFrom, dateTo]);

  useEffect(() => {
    void loadDashboard();
  }, [loadDashboard]);

  const kpis = data
    ? [
        { label: 'Total Students', value: data.cards.total_students, icon: Users },
        { label: 'Active Students', value: data.cards.active_students, icon: UserCheck },
        { label: 'Inactive / Suspended', value: data.cards.inactive_students, icon: UserMinus },
        { label: 'Total Courses', value: totalCourses, icon: GraduationCap },
        { label: 'Departments', value: data.cards.total_departments, icon: Building2 },
        { label: 'Total Enrollments', value: data.cards.total_enrollments, icon: BookOpen },
        { label: 'Average Marks', value: `${data.cards.average_marks}%`, icon: Award },
        { label: 'Average CGPA', value: data.cards.average_cgpa.toFixed(2), icon: Award },
      ]
    : [];

  return (
    <div className="space-y-6">
      {/* Filter Controls */}
      <section
        aria-label="Dashboard filters"
        className="flex flex-wrap items-end justify-between gap-4 rounded-xl border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900"
      >
        <div className="flex flex-wrap items-end gap-3">
          <div>
            <label
              htmlFor="dash-dept"
              className="block text-xs font-medium text-slate-600 dark:text-slate-400"
            >
              Department
            </label>
            <select
              id="dash-dept"
              value={departmentId}
              onChange={(e) => setDepartmentId(e.target.value)}
              className="mt-1 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm text-slate-900 focus:border-[#1D4ED8] focus:outline-none dark:border-slate-700 dark:bg-slate-800 dark:text-slate-100"
            >
              <option value="">All Departments</option>
              {departments.map((d) => (
                <option key={d.id} value={d.id}>
                  {d.code} - {d.name}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label
              htmlFor="dash-from"
              className="block text-xs font-medium text-slate-600 dark:text-slate-400"
            >
              From Date
            </label>
            <input
              id="dash-from"
              type="date"
              value={dateFrom}
              onChange={(e) => setDateFrom(e.target.value)}
              className="mt-1 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm text-slate-900 focus:border-[#1D4ED8] focus:outline-none dark:border-slate-700 dark:bg-slate-800 dark:text-slate-100"
            />
          </div>
          <div>
            <label
              htmlFor="dash-to"
              className="block text-xs font-medium text-slate-600 dark:text-slate-400"
            >
              To Date
            </label>
            <input
              id="dash-to"
              type="date"
              value={dateTo}
              onChange={(e) => setDateTo(e.target.value)}
              className="mt-1 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm text-slate-900 focus:border-[#1D4ED8] focus:outline-none dark:border-slate-700 dark:bg-slate-800 dark:text-slate-100"
            />
          </div>
        </div>

        <button
          type="button"
          onClick={() => void loadDashboard()}
          disabled={loading}
          className="inline-flex items-center gap-2 rounded-lg bg-[#1D4ED8] px-4 py-2 text-sm font-medium text-white hover:bg-[#1E40AF] disabled:opacity-60 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#1D4ED8] whitespace-nowrap shrink-0"
        >
          <RefreshCw className={`h-4 w-4 ${loading ? 'animate-spin' : ''}`} aria-hidden="true" />
          Refresh
        </button>
      </section>

      {error && (
        <div
          role="alert"
          className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-800 dark:border-red-900/60 dark:bg-red-950/60 dark:text-red-200"
        >
          {error}
        </div>
      )}

      {loading ? (
        <div className="space-y-6">
          <CardGridSkeleton count={4} />
          <TableSkeleton rows={5} cols={4} />
        </div>
      ) : !data ? (
        <EmptyState
          title="No dashboard data available"
          description="Connect your backend database and run the seed script to populate university statistics."
        />
      ) : (
        <>
          {/* KPI Cards */}
          <section aria-label="Key academic metrics" className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {kpis.map((item) => {
              const Icon = item.icon;
              return (
                <div
                  key={item.label}
                  className="rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900"
                >
                  <div className="flex items-center justify-between text-xs font-medium text-slate-500 dark:text-slate-400">
                    <span>{item.label}</span>
                    <Icon className="h-4 w-4 text-[#0D9488]" aria-hidden="true" />
                  </div>
                  <div className="mt-2 font-mono text-2xl font-bold text-slate-900 tabular-nums dark:text-slate-100">
                    {item.value}
                  </div>
                </div>
              );
            })}
          </section>

          {/* Active Courses & Students Preview */}
          <section className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <div className="rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
              <div className="flex items-center justify-between gap-2">
                <div>
                  <h2 className="text-sm font-semibold text-slate-900 dark:text-slate-100">
                    Top Performing Students
                  </h2>
                  <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">
                    Ranked via {data.top_performers_algorithm}
                  </p>
                </div>
                <Link
                  to="/students"
                  className="text-xs font-medium text-[#1D4ED8] hover:underline whitespace-nowrap"
                >
                  View all students
                </Link>
              </div>
              <div className="mt-4 overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead className="border-b border-slate-200 text-xs font-medium text-slate-500 dark:border-slate-800 dark:text-slate-400">
                    <tr>
                      <th className="py-2 pr-3">Student</th>
                      <th className="py-2 pr-3">Dept · Sem</th>
                      <th className="py-2 text-right">CGPA</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                    {data.top_performers.map((stu) => (
                      <tr key={stu.id} className="hover:bg-slate-50 dark:hover:bg-slate-800/50">
                        <td className="py-2.5 pr-3">
                          <Link
                            to={`/students/${stu.id}`}
                            className="font-medium text-[#1D4ED8] hover:underline"
                          >
                            {stu.full_name}
                          </Link>
                          <div className="font-mono text-xs text-slate-500">{stu.student_code}</div>
                        </td>
                        <td className="py-2.5 pr-3 text-xs text-slate-600 dark:text-slate-300">
                          {stu.department_code} · Sem {stu.semester}
                        </td>
                        <td className="py-2.5 text-right font-mono font-semibold text-[#0D9488] tabular-nums">
                          {Number(stu.cgpa).toFixed(2)}
                        </td>
                      </tr>
                    ))}
                    {data.top_performers.length === 0 && (
                      <tr>
                        <td colSpan={3} className="py-6 text-center text-xs text-slate-500">
                          No student records found.
                        </td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
            </div>

            <div className="rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
              <div className="flex items-center justify-between gap-2">
                <div>
                  <h2 className="text-sm font-semibold text-slate-900 dark:text-slate-100">
                    Courses &amp; Prerequisites
                  </h2>
                  <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">
                    Active curriculum catalog ({totalCourses} courses)
                  </p>
                </div>
                <Link
                  to="/courses"
                  className="text-xs font-medium text-[#1D4ED8] hover:underline whitespace-nowrap"
                >
                  View all courses
                </Link>
              </div>
              <div className="mt-4 overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead className="border-b border-slate-200 text-xs font-medium text-slate-500 dark:border-slate-800 dark:text-slate-400">
                    <tr>
                      <th className="py-2 pr-3">Course</th>
                      <th className="py-2 pr-3">Dept · Sem</th>
                      <th className="py-2 text-right">Credits</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                    {courses.map((course) => (
                      <tr key={course.id} className="hover:bg-slate-50 dark:hover:bg-slate-800/50">
                        <td className="py-2.5 pr-3">
                          <div className="font-medium text-slate-900 dark:text-slate-100">
                            {course.title}
                          </div>
                          <div className="font-mono text-xs text-[#1D4ED8]">
                            {course.course_code}
                            {course.prerequisites.length > 0 && (
                              <span className="text-slate-500">
                                {' '}
                                · Prereq: {course.prerequisites.map((p) => p.course_code).join(', ')}
                              </span>
                            )}
                          </div>
                        </td>
                        <td className="py-2.5 pr-3 text-xs text-slate-600 dark:text-slate-300 whitespace-nowrap">
                          {course.department.code} · Sem {course.semester}
                        </td>
                        <td className="py-2.5 text-right font-mono font-semibold text-slate-800 tabular-nums dark:text-slate-200">
                          {course.credit_hours}
                        </td>
                      </tr>
                    ))}
                    {courses.length === 0 && (
                      <tr>
                        <td colSpan={3} className="py-6 text-center text-xs text-slate-500">
                          No courses configured.
                        </td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          </section>

          {/* Charts Grid */}
          <section className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <div className="rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
              <h2 className="text-sm font-semibold text-slate-900 dark:text-slate-100">
                Enrollment & Registration Trend
              </h2>
              <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">
                Monthly student admissions and course enrollments
              </p>
              <div className="mt-4 h-64">
                {data.enrollment_trend.length === 0 ? (
                  <EmptyState title="No trend records" description="No enrollment records in selected date range." />
                ) : (
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={data.enrollment_trend}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                      <XAxis dataKey="period" tick={{ fontSize: 11 }} />
                      <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Line type="monotone" dataKey="registrations" name="Registrations" stroke="#1D4ED8" strokeWidth={2} />
                      <Line type="monotone" dataKey="enrollments" name="Enrollments" stroke="#0D9488" strokeWidth={2} />
                    </LineChart>
                  </ResponsiveContainer>
                )}
              </div>
            </div>

            <div className="rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
              <h2 className="text-sm font-semibold text-slate-900 dark:text-slate-100">
                Department Distribution
              </h2>
              <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">
                Active student headcount across departments
              </p>
              <div className="mt-4 h-64">
                {data.department_stats.length === 0 ? (
                  <EmptyState title="No departments" description="Add departments to visualize distribution." />
                ) : (
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={data.department_stats}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                      <XAxis dataKey="department_code" tick={{ fontSize: 11 }} />
                      <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Bar dataKey="student_count" name="Students" fill="#0F2547" radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                )}
              </div>
            </div>

            <div className="rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
              <h2 className="text-sm font-semibold text-slate-900 dark:text-slate-100">
                Semester-Wise Statistics
              </h2>
              <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">
                Student counts and average CGPA per semester
              </p>
              <div className="mt-4 h-64">
                {data.semester_stats.length === 0 ? (
                  <EmptyState title="No semester data" description="No student records match current filters." />
                ) : (
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={data.semester_stats}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                      <XAxis dataKey="semester" tick={{ fontSize: 11 }} />
                      <YAxis tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Bar dataKey="student_count" name="Students" fill="#1D4ED8" radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                )}
              </div>
            </div>

            <div className="rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
              <h2 className="text-sm font-semibold text-slate-900 dark:text-slate-100">
                Academic Grade Performance
              </h2>
              <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">
                Grade distribution across completed course enrollments
              </p>
              <div className="mt-4 h-64">
                {data.grade_distribution.length === 0 ? (
                  <EmptyState title="No graded enrollments" description="Record student marks to view grade distribution." />
                ) : (
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={data.grade_distribution}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                      <XAxis dataKey="grade" tick={{ fontSize: 11 }} />
                      <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Bar dataKey="count" name="Enrollments" fill="#0D9488" radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                )}
              </div>
            </div>
          </section>

          {/* Recent Registrations & Audit Activity */}
          <section className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <div className="rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
              <h2 className="text-sm font-semibold text-slate-900 dark:text-slate-100">
                Recent Registrations & Updates
              </h2>
              <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">
                Latest student admissions and profile updates
              </p>
              <div className="mt-4 space-y-3">
                {data.recent_registrations.slice(0, 6).map((stu) => (
                  <div
                    key={stu.id}
                    className="flex items-center justify-between border-b border-slate-100 pb-2.5 last:border-b-0 last:pb-0 dark:border-slate-800"
                  >
                    <div className="min-w-0">
                      <Link
                        to={`/students/${stu.id}`}
                        className="block truncate text-sm font-medium text-slate-900 hover:text-[#1D4ED8] dark:text-slate-100"
                      >
                        {stu.full_name}
                      </Link>
                      <p className="text-xs text-slate-500 dark:text-slate-400">
                        <span className="font-mono">{stu.student_code}</span> · {stu.department_code} · {stu.status}
                      </p>
                    </div>
                    <span className="font-mono text-xs text-slate-500 tabular-nums shrink-0">
                      {new Date(stu.created_at).toLocaleDateString()}
                    </span>
                  </div>
                ))}
              </div>
            </div>

            <div className="rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
              <h2 className="text-sm font-semibold text-slate-900 dark:text-slate-100">
                Recent Administrative Activity
              </h2>
              <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">
                Live security and record mutation events from the audit log
              </p>
              <div className="mt-4 overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead className="border-b border-slate-200 text-xs font-medium text-slate-500 dark:border-slate-800 dark:text-slate-400">
                    <tr>
                      <th className="py-2 pr-4">Actor</th>
                      <th className="py-2 pr-4">Action</th>
                      <th className="py-2 pr-4">Entity</th>
                      <th className="py-2 text-right">Timestamp</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                    {data.recent_activity.map((act) => (
                      <tr key={act.id}>
                        <td className="py-2.5 pr-4 font-medium text-slate-800 dark:text-slate-200">
                          {act.actor_name || 'System'}
                        </td>
                        <td className="py-2.5 pr-4 font-mono text-xs text-[#1D4ED8]">{act.action}</td>
                        <td className="py-2.5 pr-4 text-xs text-slate-600 dark:text-slate-300">
                          {act.entity}
                        </td>
                        <td className="py-2.5 text-right font-mono text-xs text-slate-500 tabular-nums">
                          {new Date(act.created_at).toLocaleDateString()}
                        </td>
                      </tr>
                    ))}
                    {data.recent_activity.length === 0 && (
                      <tr>
                        <td colSpan={4} className="py-6 text-center text-xs text-slate-500">
                          No administrative activity recorded yet.
                        </td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          </section>
        </>
      )}
    </div>
  );
}
