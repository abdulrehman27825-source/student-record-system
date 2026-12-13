import type { Department } from './api';

export type RoleName = 'super_admin' | 'admin' | 'teacher' | 'viewer';

export interface AuthUser {
  id: string;
  email: string;
  full_name: string;
  role: RoleName;
  is_active: boolean;
  permissions: string[];
  departments: Department[];
  last_login_at: string | null;
}

export interface AuthSessionResponse {
  user: AuthUser;
  message: string;
}

export interface RoleItem {
  id: string;
  name: RoleName;
  description: string;
}

export interface UserItem {
  id: string;
  email: string;
  full_name: string;
  role_name: RoleName;
  is_active: boolean;
  failed_login_attempts: number;
  locked_until: string | null;
  last_login_at: string | null;
  departments: Department[];
  created_at: string;
  updated_at: string;
}
