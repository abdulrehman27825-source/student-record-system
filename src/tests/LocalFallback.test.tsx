import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { beforeAll, describe, expect, it, vi } from 'vitest';
import { coursesApi } from '../api/courses';
import { dashboardApi } from '../api/dashboard';
import { dsaLabApi } from '../api/dsa';
import { enrollmentsApi } from '../api/enrollments';
import { studentsApi } from '../api/students';
import { usersApi } from '../api/users';
import { AuthProvider } from '../context/AuthContext';
import { ToastProvider } from '../context/ToastContext';
import DashboardPage from '../pages/DashboardPage';

beforeAll(() => {
  globalThis.ResizeObserver = class {
    observe() {}
    unobserve() {}
    disconnect() {}
  };
});

describe('Local workspace fallback & Dashboard rendering', () => {
  it('activates fallback on non-FastAPI 401 proxy response and returns 6 courses + 8 students', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      new Response(JSON.stringify({ error: 'Unauthorized: Missing Authorization header' }), {
        status: 401,
        headers: { 'content-type': 'application/json' },
      })
    );

    const [dash, coursesRes, studentsRes, enrRes, sortRes, benchRes, structRes, usersRes] =
      await Promise.all([
        dashboardApi.get({}),
        coursesApi.list({ page: 1, page_size: 20 }),
        studentsApi.list({ page: 1, page_size: 20 }),
        enrollmentsApi.list({ page: 1, page_size: 20 }),
        dsaLabApi.runSort({ algorithm: 'merge', sort_by: 'cgpa', ascending: false, dataset_size: 8 }),
        dsaLabApi.benchmark('cgpa'),
        dsaLabApi.runStructure({ structure: 'hash_table', dataset_size: 8 }),
        usersApi.list({ page: 1, page_size: 20 }),
      ]);

    expect(coursesRes.items.length).toBe(6);
    expect(studentsRes.items.length).toBe(8);
    expect(dash.cards.total_students).toBe(8);
    expect(enrRes.items.length).toBeGreaterThanOrEqual(10);
    expect(sortRes.result_items.length).toBe(8);
    expect(benchRes.entries.length).toBeGreaterThan(0);
    expect(structRes.structure).toBe('hash_table');
    expect(usersRes.items.length).toBeGreaterThanOrEqual(3);

    render(
      <MemoryRouter>
        <ToastProvider>
          <AuthProvider>
            <DashboardPage />
          </AuthProvider>
        </ToastProvider>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('Programming Fundamentals')).toBeInTheDocument();
    });

    expect(screen.getByText('Data Structures & Algorithms')).toBeInTheDocument();
    expect(screen.getAllByText('Aarav Sharma').length).toBeGreaterThan(0);
    expect(screen.getByText('Ayesha Noor')).toBeInTheDocument();
  });
});
