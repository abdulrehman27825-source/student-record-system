import React from 'react';
import { useAuth } from '../context/AuthContext';
import { useTheme } from '../context/ThemeContext';

export default function SettingsPage() {
  const { user } = useAuth();
  const { theme, toggleTheme } = useTheme();

  return (
    <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
      <section className="rounded-xl border border-slate-200 bg-white p-6 dark:border-slate-800 dark:bg-slate-900">
        <h2 className="text-base font-semibold text-slate-900 dark:text-slate-100">
          Workspace Profile & Permissions
        </h2>
        {user && (
          <dl className="mt-4 space-y-3 text-sm">
            <div>
              <dt className="text-xs text-slate-500">Full Name</dt>
              <dd className="font-medium">{user.full_name}</dd>
            </div>
            <div>
              <dt className="text-xs text-slate-500">Email</dt>
              <dd className="font-mono text-xs">{user.email}</dd>
            </div>
            <div>
              <dt className="text-xs text-slate-500">Role</dt>
              <dd className="font-mono text-xs text-[#1D4ED8]">{user.role}</dd>
            </div>
            <div>
              <dt className="text-xs text-slate-500">Department Scope</dt>
              <dd className="text-xs">
                {user.departments.length > 0
                  ? user.departments.map((d) => `${d.code} (${d.name})`).join(', ')
                  : user.role === 'teacher'
                    ? 'No departments assigned'
                    : 'All university departments'}
              </dd>
            </div>
          </dl>
        )}
      </section>

      <section className="rounded-xl border border-slate-200 bg-white p-6 dark:border-slate-800 dark:bg-slate-900">
        <h2 className="text-base font-semibold text-slate-900 dark:text-slate-100">
          Display & Portal Preferences
        </h2>
        <div className="mt-4 flex items-center justify-between border-b border-slate-100 pb-4 dark:border-slate-800">
          <div>
            <div className="text-sm font-medium">Appearance Theme</div>
            <div className="text-xs text-slate-500">Current: {theme === 'dark' ? 'Dark' : 'Light'}</div>
          </div>
          <button
            type="button"
            onClick={toggleTheme}
            className="rounded-lg border border-slate-200 px-3.5 py-1.5 text-xs font-medium hover:bg-slate-50 dark:border-slate-700 dark:hover:bg-slate-800 whitespace-nowrap"
          >
            Switch to {theme === 'dark' ? 'Light' : 'Dark'}
          </button>
        </div>

        <div className="mt-4 text-xs text-slate-500 dark:text-slate-400">
          Direct Dashboard Mode is enabled — the academic portal opens straight into the dashboard without a login gate.
        </div>
      </section>
    </div>
  );
}
