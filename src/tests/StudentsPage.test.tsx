import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it, vi } from 'vitest';
import StudentsPage from '../pages/StudentsPage';

const mockHasPermission = vi.fn();

vi.mock('../context/AuthContext', () => ({
  useAuth: () => ({
    user: { id: '1', role: 'viewer', permissions: ['students:read'] },
    hasPermission: mockHasPermission,
  }),
}));

vi.mock('../context/ToastContext', () => ({
  useToast: () => ({ showToast: vi.fn(), toasts: [], dismissToast: vi.fn() }),
}));

vi.mock('../api/courses', () => ({
  coursesApi: {
    departments: vi.fn().mockResolvedValue([
      { id: 'd1', code: 'CS', name: 'Computer Science', created_at: '2026-01-01T00:00:00Z' },
    ]),
  },
}));

vi.mock('../api/students', () => ({
  studentsApi: {
    list: vi.fn().mockResolvedValue({
      items: [
        {
          id: 's1',
          student_code: 'CS-2024-001',
          registration_number: 'REG-2024-1001',
          full_name: 'Ayesha Khan',
          email: 'ayesha@srms.edu',
          phone: null,
          department_id: 'd1',
          department: { id: 'd1', code: 'CS', name: 'Computer Science' },
          semester: 4,
          section: 'A',
          cgpa: '3.82',
          status: 'Active',
          enrollment_date: '2024-09-01',
          guardian_name: null,
          guardian_phone: null,
          address: null,
          profile_image_url: null,
          is_deleted: false,
          deleted_at: null,
          created_at: '2024-09-01T00:00:00Z',
          updated_at: '2024-09-01T00:00:00Z',
        },
      ],
      total: 1,
      page: 1,
      page_size: 20,
      total_pages: 1,
      metrics: {
        algorithm: 'sql_order',
        comparisons: 0,
        swaps: 0,
        steps: 1,
        execution_time_ms: 1.2,
        input_size: 1,
      },
    }),
  },
}));

describe('StudentsPage', () => {
  it('renders student records and hides Add Student button for viewer role', async () => {
    mockHasPermission.mockImplementation((perm: string) => perm === 'students:read');

    render(
      <MemoryRouter>
        <StudentsPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('Ayesha Khan')).toBeInTheDocument();
    });

    expect(screen.getByText('CS-2024-001')).toBeInTheDocument();
    expect(screen.getByText('3.82')).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /add student/i })).not.toBeInTheDocument();
  });

  it('shows Add Student button when user has students:create permission', async () => {
    mockHasPermission.mockImplementation(
      (perm: string) => perm === 'students:read' || perm === 'students:create'
    );

    render(
      <MemoryRouter>
        <StudentsPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('Ayesha Khan')).toBeInTheDocument();
    });

    expect(screen.getByRole('button', { name: /add student/i })).toBeInTheDocument();
  });
});
