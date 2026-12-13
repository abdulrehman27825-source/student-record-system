import { render, screen } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { describe, expect, it, vi } from 'vitest';
import { ProtectedRoute } from '../components/ProtectedRoute';

const mockUseAuth = vi.fn();

vi.mock('../context/AuthContext', () => ({
  useAuth: () => mockUseAuth(),
}));

describe('ProtectedRoute', () => {
  it('redirects missing user directly to /dashboard without login gate', () => {
    mockUseAuth.mockReturnValue({
      user: null,
      loading: false,
      hasPermission: () => false,
    });

    render(
      <MemoryRouter initialEntries={['/students']}>
        <Routes>
          <Route path="/dashboard" element={<div>Direct Dashboard</div>} />
          <Route
            path="/students"
            element={
              <ProtectedRoute>
                <div>Students Content</div>
              </ProtectedRoute>
            }
          />
        </Routes>
      </MemoryRouter>
    );

    expect(screen.getByText('Direct Dashboard')).toBeInTheDocument();
  });

  it('blocks user missing required permission', () => {
    mockUseAuth.mockReturnValue({
      user: { role: 'viewer' },
      loading: false,
      hasPermission: () => false,
    });

    render(
      <MemoryRouter>
        <ProtectedRoute requiredPermission="users:manage">
          <div>Admin Users</div>
        </ProtectedRoute>
      </MemoryRouter>
    );

    expect(screen.getByText('Access Restricted')).toBeInTheDocument();
    expect(screen.queryByText('Admin Users')).not.toBeInTheDocument();
  });

  it('renders protected content when permission is granted', () => {
    mockUseAuth.mockReturnValue({
      user: { role: 'super_admin' },
      loading: false,
      hasPermission: (p: string) => p === 'students:read',
    });

    render(
      <MemoryRouter>
        <ProtectedRoute requiredPermission="students:read">
          <div>Students Content</div>
        </ProtectedRoute>
      </MemoryRouter>
    );

    expect(screen.getByText('Students Content')).toBeInTheDocument();
  });
});
