import React, { Suspense, lazy } from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { OnlineIndicator } from './components/common/OnlineIndicator';
import { PwaUpdatePrompt } from './components/common/PwaUpdatePrompt';
import { CardGridSkeleton } from './components/common/Skeleton';
import { ToastContainer } from './components/common/ToastContainer';
import { AppShell } from './components/layout/AppShell';
import { ProtectedRoute } from './components/ProtectedRoute';
import { AuthProvider } from './context/AuthContext';
import { ThemeProvider } from './context/ThemeContext';
import { ToastProvider } from './context/ToastContext';

const DashboardPage = lazy(() => import('./pages/DashboardPage'));
const StudentsPage = lazy(() => import('./pages/StudentsPage'));
const StudentDetailPage = lazy(() => import('./pages/StudentDetailPage'));
const CoursesPage = lazy(() => import('./pages/CoursesPage'));
const EnrollmentsMarksPage = lazy(() => import('./pages/EnrollmentsMarksPage'));
const DsaLabPage = lazy(() => import('./pages/DsaLabPage'));
const UsersAuditPage = lazy(() => import('./pages/UsersAuditPage'));
const SettingsPage = lazy(() => import('./pages/SettingsPage'));

const PageLoader: React.FC = () => (
  <div className="p-6">
    <CardGridSkeleton count={4} />
  </div>
);

export default function App() {
  return (
    <ThemeProvider>
      <ToastProvider>
        <AuthProvider>
          <BrowserRouter>
            <Suspense fallback={<PageLoader />}>
              <Routes>
                <Route
                  element={
                    <ProtectedRoute>
                      <AppShell />
                    </ProtectedRoute>
                  }
                >
                  <Route path="/" element={<Navigate to="/dashboard" replace />} />
                  <Route
                    path="/dashboard"
                    element={
                      <ProtectedRoute requiredPermission="dashboard:view">
                        <DashboardPage />
                      </ProtectedRoute>
                    }
                  />
                  <Route
                    path="/students"
                    element={
                      <ProtectedRoute requiredPermission="students:read">
                        <StudentsPage />
                      </ProtectedRoute>
                    }
                  />
                  <Route
                    path="/students/:id"
                    element={
                      <ProtectedRoute requiredPermission="students:read">
                        <StudentDetailPage />
                      </ProtectedRoute>
                    }
                  />
                  <Route
                    path="/courses"
                    element={
                      <ProtectedRoute requiredPermission="courses:read">
                        <CoursesPage />
                      </ProtectedRoute>
                    }
                  />
                  <Route
                    path="/enrollments"
                    element={
                      <ProtectedRoute requiredPermission="enrollments:read">
                        <EnrollmentsMarksPage />
                      </ProtectedRoute>
                    }
                  />
                  <Route
                    path="/dsa-lab"
                    element={
                      <ProtectedRoute requiredPermission="dsa_lab:access">
                        <DsaLabPage />
                      </ProtectedRoute>
                    }
                  />
                  <Route
                    path="/admin/users"
                    element={
                      <ProtectedRoute requiredPermission="users:manage">
                        <UsersAuditPage />
                      </ProtectedRoute>
                    }
                  />
                  <Route path="/settings" element={<SettingsPage />} />
                </Route>

                <Route path="*" element={<Navigate to="/dashboard" replace />} />
              </Routes>
            </Suspense>
          </BrowserRouter>
          <ToastContainer />
          <OnlineIndicator />
          <PwaUpdatePrompt />
        </AuthProvider>
      </ToastProvider>
    </ThemeProvider>
  );
}
