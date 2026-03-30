import React, { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '../src/context/AuthContext';
import { Menu, X, Activity, User, LogOut, Home, Droplets, Stethoscope } from 'lucide-react';
import { AppRoute } from '../src/types';

export const Layout: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, isAuthenticated, isDoctor, logout } = useAuth();
  const [isMobileMenuOpen, setIsMobileMenuOpen] = useState(false);
  const location = useLocation();
  const navigate = useNavigate();

  const isAuthRoute = location.pathname === AppRoute.LOGIN || location.pathname === AppRoute.REGISTER;

  const handleLogout = () => {
    logout();
    navigate(AppRoute.LANDING);
  };

  // Role-based navigation links
  const patientNavLinks = [
    { name: 'Dashboard', path: AppRoute.DASHBOARD, icon: Home },
    { name: 'Analysis', path: AppRoute.ANALYSIS, icon: Activity },
    { name: 'Want Blood', path: AppRoute.WANT_BLOOD, icon: Droplets },
    { name: 'Profile', path: AppRoute.PROFILE, icon: User },
  ];

  const doctorNavLinks = [
    { name: 'My Cases', path: AppRoute.DOCTOR_DASHBOARD, icon: Stethoscope },
    { name: 'Upload & Analyze', path: AppRoute.ANALYSIS, icon: Activity },
    { name: 'Profile', path: AppRoute.PROFILE, icon: User },
  ];

  const navLinks = isDoctor ? doctorNavLinks : patientNavLinks;

  return (
    <div className="flex min-h-screen flex-col bg-[var(--mh-bg)] text-slate-900">
      <header className="sticky top-0 z-50 border-b border-[var(--mh-border)] bg-white/95 backdrop-blur">
        <div className="mx-auto w-[90%] px-4 sm:px-6 lg:px-8">
          <div className="flex h-16 items-center justify-between">
            <div className="flex items-center gap-4">
              <Link
                to={isAuthenticated ? (isDoctor ? AppRoute.DOCTOR_DASHBOARD : AppRoute.DASHBOARD) : AppRoute.LANDING}
                className="flex items-center gap-3 rounded-lg px-1 py-1 transition-colors hover:bg-slate-50"
              >
                <img src="/logo.png" alt="MedHelp logo" className="h-9 w-auto object-contain" />
                <div className="leading-tight">
                  <span className="block text-lg font-semibold tracking-tight text-slate-900">MedHelp</span>
                  <span className="block text-[11px] uppercase tracking-[0.14em] text-slate-500">Clinical AI Assistant</span>
                </div>
              </Link>

              {isAuthenticated && (
                <div className="hidden items-center gap-2 md:flex">
                  {navLinks.map((link) => {
                    const isActive = location.pathname === link.path;
                    return (
                      <Link
                        key={link.name}
                        to={link.path}
                        className={`inline-flex items-center rounded-lg px-3 py-2 text-sm font-medium transition-colors duration-200 ${
                          isActive
                            ? 'bg-[var(--mh-primary-soft)] text-[var(--mh-primary-deep)]'
                            : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900'
                        }`}
                      >
                        <link.icon className="mr-2 h-4 w-4" />
                        {link.name}
                      </Link>
                    );
                  })}
                </div>
              )}
            </div>

            <div className="hidden items-center md:flex">
              {isAuthenticated ? (
                <div className="flex items-center gap-3">
                  <div className="rounded-full bg-[var(--mh-surface-soft)] px-3 py-1 text-sm text-slate-700">
                    Hello, {isDoctor && <strong>Dr. </strong>}<strong>{user?.name || user?.email}</strong>
                  </div>
                  <button
                    onClick={handleLogout}
                    className="inline-flex h-10 w-10 items-center justify-center rounded-lg border border-[var(--mh-border)] text-slate-500 transition-colors hover:bg-red-50 hover:text-red-600"
                    title="Logout"
                    aria-label="Logout"
                  >
                    <LogOut className="h-5 w-5" />
                  </button>
                </div>
              ) : (
                <div className="flex items-center gap-2">
                  <Link
                    to={AppRoute.WANT_BLOOD}
                    className="rounded-lg px-3 py-2 text-sm font-medium text-slate-600 transition-colors hover:bg-red-50 hover:text-red-600"
                  >
                    Want Blood
                  </Link>
                  <Link
                    to={AppRoute.LOGIN}
                    className="rounded-lg px-3 py-2 text-sm font-medium text-slate-600 transition-colors hover:bg-slate-100 hover:text-slate-900"
                  >
                    Log in
                  </Link>
                  <Link
                    to={AppRoute.REGISTER}
                    className="rounded-lg bg-[var(--mh-primary)] px-3 py-2 text-sm font-medium text-white !text-white transition-colors hover:bg-[var(--mh-primary-deep)]"
                  >
                    Sign up
                  </Link>
                </div>
              )}
            </div>

            <div className="md:hidden">
              <button
                onClick={() => setIsMobileMenuOpen(!isMobileMenuOpen)}
                className="inline-flex h-10 w-10 items-center justify-center rounded-lg border border-[var(--mh-border)] text-slate-600 transition-colors hover:bg-slate-100"
                aria-label="Toggle navigation menu"
              >
                {isMobileMenuOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
              </button>
            </div>
          </div>
        </div>

        {isMobileMenuOpen && (
          <div className="border-t border-[var(--mh-border)] bg-white md:hidden">
            <div className="space-y-1 px-3 py-3">
              {isAuthenticated ? (
                <>
                  {navLinks.map((link) => {
                    const isActive = location.pathname === link.path;
                    return (
                      <Link
                        key={link.name}
                        to={link.path}
                        onClick={() => setIsMobileMenuOpen(false)}
                        className={`flex items-center rounded-lg px-3 py-2 text-sm font-medium transition-colors ${
                          isActive
                            ? 'bg-[var(--mh-primary-soft)] text-[var(--mh-primary-deep)]'
                            : 'text-slate-700 hover:bg-slate-100'
                        }`}
                      >
                        <link.icon className="mr-2 h-4 w-4" />
                        {link.name}
                      </Link>
                    );
                  })}
                  <button
                    onClick={() => {
                      handleLogout();
                      setIsMobileMenuOpen(false);
                    }}
                    className="flex w-full items-center rounded-lg px-3 py-2 text-sm font-medium text-slate-700 transition-colors hover:bg-red-50 hover:text-red-600"
                  >
                    <LogOut className="mr-2 h-4 w-4" />
                    Logout
                  </button>
                </>
              ) : (
                <>
                  <Link
                    to={AppRoute.WANT_BLOOD}
                    onClick={() => setIsMobileMenuOpen(false)}
                    className="block rounded-lg px-3 py-2 text-sm font-medium text-slate-700 transition-colors hover:bg-red-50 hover:text-red-600"
                  >
                    Want Blood
                  </Link>
                  <Link
                    to={AppRoute.LOGIN}
                    onClick={() => setIsMobileMenuOpen(false)}
                    className="block rounded-lg px-3 py-2 text-sm font-medium text-slate-700 transition-colors hover:bg-slate-100"
                  >
                    Log in
                  </Link>
                  <Link
                    to={AppRoute.REGISTER}
                    onClick={() => setIsMobileMenuOpen(false)}
                    className="block rounded-lg bg-[var(--mh-primary)] px-3 py-2 text-center text-sm font-medium text-white !text-white transition-colors hover:bg-[var(--mh-primary-deep)]"
                  >
                    Sign up
                  </Link>
                </>
              )}
            </div>
          </div>
        )}
      </header>

      <main className="flex-1">{children}</main>

      {!isAuthRoute && (
        <footer className="mt-10 border-t border-[var(--mh-border)] bg-white">
          <div className="mx-auto flex w-full max-w-7xl flex-col items-center justify-between gap-4 px-4 py-6 text-sm text-slate-500 sm:flex-row sm:px-6 lg:px-8">
            <p>&copy; 2026 MedHelp AI. All rights reserved.</p>
            <p className="text-center text-xs text-slate-400 sm:text-right">
              MedHelp is a demonstration tool and does not provide medical advice.
            </p>
          </div>
        </footer>
      )}
    </div>
  );
};
