import React, { useCallback, useEffect, useState } from 'react';
import { LockOpen, Plus, Shield } from 'lucide-react';
import { coursesApi } from '../api/courses';
import { usersApi } from '../api/users';
import { Modal } from '../components/common/Modal';
import { Pagination } from '../components/common/Pagination';
import { TableSkeleton } from '../components/common/Skeleton';
import { useToast } from '../context/ToastContext';
import type { AuditLogItem, Department } from '../types/api';
import type { UserItem } from '../types/auth';

export default function UsersAuditPage() {
  const { showToast } = useToast();
  const [tab, setTab] = useState<'users' | 'audit'>('users');
  const [users, setUsers] = useState<UserItem[]>([]);
  const [logs, setLogs] = useState<AuditLogItem[]>([]);
  const [departments, setDepartments] = useState<Department[]>([]);
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [totalPages, setTotalPages] = useState(0);
  const [loading, setLoading] = useState(true);

  const [createOpen, setCreateOpen] = useState(false);
  const [email, setEmail] = useState('');
  const [fullName, setFullName] = useState('');
  const [password, setPassword] = useState('');
  const [roleName, setRoleName] = useState('teacher');
  const [deptIds, setDeptIds] = useState<string[]>([]);
  const [saving, setSaving] = useState(false);

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      if (departments.length === 0) {
        const depts = await coursesApi.departments();
        setDepartments(depts);
      }
      if (tab === 'users') {
        const res = await usersApi.list({ page, page_size: 20 });
        setUsers(res.items);
        setTotal(res.total);
        setTotalPages(res.total_pages);
      } else {
        const res = await usersApi.auditLogs({ page, page_size: 20 });
        setLogs(res.items);
        setTotal(res.total);
        setTotalPages(res.total_pages);
      }
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to load admin records.', 'error');
    } finally {
      setLoading(false);
    }
  }, [tab, page, departments.length, showToast]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const handleCreateUser = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      await usersApi.create({
        email: email.trim(),
        full_name: fullName.trim(),
        password,
        role_name: roleName,
        department_ids: roleName === 'teacher' ? deptIds : [],
        is_active: true,
      });
      showToast('User account created.', 'success');
      setCreateOpen(false);
      setEmail('');
      setFullName('');
      setPassword('');
      setDeptIds([]);
      void loadData();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to create user.', 'error');
    } finally {
      setSaving(false);
    }
  };

  const handleUnlock = async (userId: string) => {
    try {
      await usersApi.update(userId, { unlock_account: true });
      showToast('Account unlocked.', 'success');
      void loadData();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Unable to unlock account.', 'error');
    }
  };

  const handleToggleActive = async (u: UserItem) => {
    try {
      await usersApi.update(u.id, { is_active: !u.is_active });
      showToast(`User ${u.is_active ? 'deactivated' : 'activated'}.`, 'success');
      void loadData();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Unable to update status.', 'error');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-1 rounded-lg bg-slate-200/70 p-1 dark:bg-slate-800">
          <button
            type="button"
            onClick={() => {
              setTab('users');
              setPage(1);
            }}
            className={`rounded-md px-3.5 py-1.5 text-xs font-medium ${
              tab === 'users'
                ? 'bg-white text-slate-900 shadow-sm dark:bg-slate-900 dark:text-slate-100'
                : 'text-slate-600 dark:text-slate-400'
            }`}
          >
            Users & Roles
          </button>
          <button
            type="button"
            onClick={() => {
              setTab('audit');
              setPage(1);
            }}
            className={`rounded-md px-3.5 py-1.5 text-xs font-medium ${
              tab === 'audit'
                ? 'bg-white text-slate-900 shadow-sm dark:bg-slate-900 dark:text-slate-100'
                : 'text-slate-600 dark:text-slate-400'
            }`}
          >
            Audit Trail
          </button>
        </div>

        {tab === 'users' && (
          <button
            type="button"
            onClick={() => setCreateOpen(true)}
            className="inline-flex items-center gap-1.5 rounded-lg bg-[#0F2547] px-4 py-2 text-sm font-medium text-white hover:bg-[#163361]"
          >
            <Plus className="h-4 w-4" aria-hidden="true" />
            Provision User
          </button>
        )}
      </div>

      {loading ? (
        <TableSkeleton rows={6} cols={5} />
      ) : tab === 'users' ? (
        <div className="overflow-hidden rounded-xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 bg-slate-50 text-xs font-semibold text-slate-600 dark:border-slate-800 dark:bg-slate-900/70">
                <tr>
                  <th className="px-4 py-3">User</th>
                  <th className="px-4 py-3">Role</th>
                  <th className="px-4 py-3">Departments</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {users.map((u) => (
                  <tr key={u.id}>
                    <td className="px-4 py-3">
                      <div className="font-medium">{u.full_name}</div>
                      <div className="text-xs text-slate-500">{u.email}</div>
                    </td>
                    <td className="px-4 py-3 font-mono text-xs">{u.role_name}</td>
                    <td className="px-4 py-3 text-xs text-slate-600 dark:text-slate-300">
                      {u.departments.length > 0
                        ? u.departments.map((d) => d.code).join(', ')
                        : u.role_name === 'teacher'
                          ? 'None assigned'
                          : 'All'}
                    </td>
                    <td className="px-4 py-3 text-xs">
                      {u.locked_until
                        ? 'Locked'
                        : u.is_active
                          ? 'Active'
                          : 'Disabled'}
                    </td>
                    <td className="px-4 py-3 text-right space-x-2 whitespace-nowrap">
                      {u.locked_until && (
                        <button
                          type="button"
                          onClick={() => void handleUnlock(u.id)}
                          className="inline-flex items-center gap-1 rounded-lg border border-amber-300 px-2.5 py-1 text-xs font-medium text-amber-800"
                        >
                          <LockOpen className="h-3.5 w-3.5" aria-hidden="true" />
                          Unlock
                        </button>
                      )}
                      <button
                        type="button"
                        onClick={() => void handleToggleActive(u)}
                        className="rounded-lg border border-slate-200 px-2.5 py-1 text-xs font-medium dark:border-slate-700"
                      >
                        {u.is_active ? 'Disable' : 'Enable'}
                      </button>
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
      ) : (
        <div className="overflow-hidden rounded-xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 bg-slate-50 text-xs font-semibold text-slate-600 dark:border-slate-800 dark:bg-slate-900/70">
                <tr>
                  <th className="px-4 py-3">Timestamp</th>
                  <th className="px-4 py-3">Actor</th>
                  <th className="px-4 py-3">Action</th>
                  <th className="px-4 py-3">Entity</th>
                  <th className="px-4 py-3">IP</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {logs.map((log) => (
                  <tr key={log.id}>
                    <td className="px-4 py-3 font-mono text-xs tabular-nums">
                      {new Date(log.created_at).toLocaleString()}
                    </td>
                    <td className="px-4 py-3 text-xs">{log.user_email || 'System'}</td>
                    <td className="px-4 py-3 font-mono text-xs text-[#1D4ED8]">{log.action}</td>
                    <td className="px-4 py-3 text-xs">
                      {log.entity} {log.entity_id ? `(${log.entity_id.slice(0, 8)})` : ''}
                    </td>
                    <td className="px-4 py-3 font-mono text-xs text-slate-500">
                      {log.ip_address || '-'}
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

      <Modal open={createOpen} title="Provision Staff User" onClose={() => setCreateOpen(false)}>
        <form onSubmit={(e) => void handleCreateUser(e)} className="space-y-4">
          <div>
            <label htmlFor="u-name" className="block text-xs font-medium">
              Full Name *
            </label>
            <input
              id="u-name"
              required
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm dark:border-slate-700 dark:bg-slate-800"
            />
          </div>
          <div>
            <label htmlFor="u-email" className="block text-xs font-medium">
              Email *
            </label>
            <input
              id="u-email"
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm dark:border-slate-700 dark:bg-slate-800"
            />
          </div>
          <div>
            <label htmlFor="u-pass" className="block text-xs font-medium">
              Temporary Password (min 8 chars) *
            </label>
            <input
              id="u-pass"
              type="password"
              minLength={8}
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm dark:border-slate-700 dark:bg-slate-800"
            />
          </div>
          <div>
            <label htmlFor="u-role" className="block text-xs font-medium">
              Role *
            </label>
            <select
              id="u-role"
              value={roleName}
              onChange={(e) => setRoleName(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm dark:border-slate-700 dark:bg-slate-800"
            >
              <option value="teacher">Teacher (Department-scoped)</option>
              <option value="admin">Admin</option>
              <option value="viewer">Read-only Viewer</option>
              <option value="super_admin">Super Admin</option>
            </select>
          </div>
          {roleName === 'teacher' && (
            <div>
              <span className="flex items-center gap-1.5 text-xs font-medium">
                <Shield className="h-3.5 w-3.5 text-[#0D9488]" aria-hidden="true" />
                Assigned Departments
              </span>
              <div className="mt-1.5 grid grid-cols-2 gap-1.5 rounded-lg border border-slate-200 p-2 dark:border-slate-700">
                {departments.map((d) => (
                  <label key={d.id} className="flex items-center gap-2 text-xs">
                    <input
                      type="checkbox"
                      checked={deptIds.includes(d.id)}
                      onChange={(e) =>
                        setDeptIds((prev) =>
                          e.target.checked ? [...prev, d.id] : prev.filter((id) => id !== d.id)
                        )
                      }
                    />
                    <span>
                      {d.code} - {d.name}
                    </span>
                  </label>
                ))}
              </div>
            </div>
          )}
          <div className="flex justify-end gap-3 pt-2">
            <button
              type="button"
              onClick={() => setCreateOpen(false)}
              className="rounded-lg border border-slate-200 px-4 py-2 text-sm dark:border-slate-700"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={saving}
              className="rounded-lg bg-[#0F2547] px-4 py-2 text-sm font-medium text-white"
            >
              {saving ? 'Provisioning...' : 'Create User'}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
