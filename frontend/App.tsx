/**
 * MedHelp Main Application
 * Root component with routing and providers.
 */

import React from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { Layout } from './components/Layout';
import { AuthProvider, useAuth } from './src/context/AuthContext';
import { Landing } from './pages/Landing';
import { AuthPage } from './pages/Auth';
import { Dashboard } from './pages/Dashboard';
import { DoctorDashboard } from './pages/DoctorDashboard';
import { Analysis } from './pages/Analysis';
import { Profile } from './pages/Profile';
import { WantBlood } from './pages/WantBlood';
import { AppRoute } from './src/types';

// Create React Query client
const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      staleTime: 5 * 60 * 1000, // 5 minutes
      refetchOnWindowFocus: false,
    },
  },
});

// Protected Route Component
const ProtectedRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { isAuthenticated, isLoading } = useAuth();

  if (isLoading) {
    return (
      <div className="h-screen flex items-center justify-center">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-teal-600"></div>
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to={AppRoute.LOGIN} replace />;
  }

  return <>{children}</>;
};

// Public Route - Redirect to role-based dashboard if authenticated
const PublicOnlyRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { isAuthenticated, isLoading, isDoctor } = useAuth();

  if (isLoading) {
    return (
      <div className="h-screen flex items-center justify-center">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-teal-600"></div>
      </div>
    );
  }

  if (isAuthenticated) {
    return <Navigate to={isDoctor ? AppRoute.DOCTOR_DASHBOARD : AppRoute.DASHBOARD} replace />;
  }

  return <>{children}</>;
};

// App Routes
const AppRoutes = () => {
  const { isAuthenticated, isDoctor } = useAuth();
  const defaultDashboard = isDoctor ? AppRoute.DOCTOR_DASHBOARD : AppRoute.DASHBOARD;

  return (
    <Layout>
      <Routes>
        {/* Public Routes */}
        <Route
          path={AppRoute.LANDING}
          element={isAuthenticated ? <Navigate to={defaultDashboard} /> : <Landing />}
        />
        <Route
          path={AppRoute.LOGIN}
          element={
            <PublicOnlyRoute>
              <AuthPage mode="login" />
            </PublicOnlyRoute>
          }
        />
        <Route
          path={AppRoute.REGISTER}
          element={
            <PublicOnlyRoute>
              <AuthPage mode="register" />
            </PublicOnlyRoute>
          }
        />
        <Route
          path={AppRoute.WANT_BLOOD}
          element={<WantBlood />}
        />

        {/* Protected Routes */}
        <Route
          path={AppRoute.DASHBOARD}
          element={
            <ProtectedRoute>
              <Dashboard />
            </ProtectedRoute>
          }
        />
        <Route
          path={AppRoute.ANALYSIS}
          element={
            <ProtectedRoute>
              <Analysis />
            </ProtectedRoute>
          }
        />
        <Route
          path={AppRoute.PROFILE}
          element={
            <ProtectedRoute>
              <Profile />
            </ProtectedRoute>
          }
        />

        <Route
          path={AppRoute.DOCTOR_DASHBOARD}
          element={
            <ProtectedRoute>
              <DoctorDashboard />
            </ProtectedRoute>
          }
        />

        {/* Catch-all redirect */}
        <Route path="*" element={<Navigate to={AppRoute.LANDING} replace />} />
      </Routes>
    </Layout>
  );
};

// Main App Component
export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <Router>
          <AppRoutes />
        </Router>
      </AuthProvider>
    </QueryClientProvider>
  );
}
