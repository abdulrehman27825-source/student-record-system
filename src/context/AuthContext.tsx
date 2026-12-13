import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { authApi } from '../api/auth';
import type { AuthUser } from '../types/auth';

const ALL_PERMISSIONS = [
  'dashboard:view',
  'students:read',
  'students:create',
  'students:update',
  'students:delete',
  'students:restore',
  'students:import',
  'students:export',
  'courses:read',
  'courses:manage',
  'enrollments:read',
  'enrollments:write',
  'marks:write',
  'dsa_lab:access',
  'audit_logs:read',
  'users:manage',
  'departments:manage',
];

const DEFAULT_WORKSPACE_USER: AuthUser = {
  id: '00000000-0000-0000-0000-000000000001',
  email: 'superadmin@srms.edu',
  full_name: 'Academic Administrator',
  role: 'super_admin',
  is_active: true,
  permissions: ALL_PERMISSIONS,
  departments: [],
  last_login_at: null,
};

interface AuthContextValue {
  user: AuthUser | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<AuthUser>;
  logout: () => Promise<void>;
  refreshUser: () => Promise<void>;
  hasPermission: (permission: string) => boolean;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<AuthUser | null>(DEFAULT_WORKSPACE_USER);
  const [loading, setLoading] = useState(false);

  const refreshUser = useCallback(async () => {
    try {
      const me = await authApi.me();
      setUser(me);
    } catch {
      // Keep direct workspace access active when no login session cookie is present
      setUser(DEFAULT_WORKSPACE_USER);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void refreshUser();
  }, [refreshUser]);

  const login = useCallback(async (email: string, password: string) => {
    const res = await authApi.login(email, password);
    setUser(res.user);
    return res.user;
  }, []);

  const logout = useCallback(async () => {
    try {
      await authApi.logout();
    } catch {
      // ignore
    }
    setUser(DEFAULT_WORKSPACE_USER);
  }, []);

  const hasPermission = useCallback(
    (permission: string) => !!user?.permissions.includes(permission),
    [user]
  );

  return (
    <AuthContext.Provider value={{ user, loading, login, logout, refreshUser, hasPermission }}>
      {children}
    </AuthContext.Provider>
  );
};

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used within AuthProvider');
  return ctx;
}
