/**
 * MedHelp Auth Page
 * Login and registration with backend integration.
 */

import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../src/context/AuthContext';
import { Button, Input, Card } from '../components/ui/UIComponents';
import { AppRoute } from '../src/types';
import type { UserRoleType } from '../src/types';
import { isValidationError } from '../src/api/errors';
import type { ApiError } from '../src/api/errors';

export const AuthPage: React.FC<{ mode: 'login' | 'register' }> = ({ mode }) => {
  const { login, register, isLoading, error: authError, clearError } = useAuth();
  const navigate = useNavigate();
  const [localError, setLocalError] = useState<string | null>(null);
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [name, setName] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [role, setRole] = useState<UserRoleType>('patient');

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLocalError(null);
    setFieldErrors({});
    clearError();

    if (mode === 'register') {
      if (password !== confirmPassword) {
        setLocalError('Passwords do not match');
        return;
      }
      if (password.length < 10) {
        setFieldErrors({ password: 'Password must be at least 10 characters' });
        return;
      }
    }

    try {
      if (mode === 'login') {
        await login({ email, password });
      } else {
        await register({
          email,
          password,
          password_confirm: confirmPassword,
          name: name || undefined,
          role,
        });
      }
      navigate(role === 'doctor' ? AppRoute.DOCTOR_DASHBOARD : AppRoute.DASHBOARD);
    } catch (err: unknown) {
      const apiError = err as ApiError;

      if (isValidationError(apiError) && apiError.fieldErrors) {
        const errors: Record<string, string> = {};
        apiError.fieldErrors.forEach((fe) => {
          errors[fe.field] = fe.message;
        });
        setFieldErrors(errors);
      } else {
        setLocalError(apiError.message);
      }
    }
  };

  const displayError = localError || authError?.message;

  return (
    <div className="min-h-screen bg-[var(--mh-bg)] px-4 py-8 sm:px-6 lg:px-8">
      <div className="mx-auto w-full max-w-xl">
        <img src="/logo.png" alt="MedHelp logo" className="mx-auto h-16 w-auto object-contain" />

        <div className="mt-5">
          <Card className="py-7 sm:px-10">
            <h2 className="text-center text-2xl font-bold text-slate-900 sm:text-3xl">
              {mode === 'login' ? 'Sign in to your account' : 'Create a new account'}
            </h2>
            <p className="mt-2 text-center text-sm text-slate-600">
              {mode === 'login' ? 'Need an account?' : 'Already registered?'}{' '}
              <button
                onClick={() => {
                  clearError();
                  setLocalError(null);
                  setFieldErrors({});
                  navigate(mode === 'login' ? AppRoute.REGISTER : AppRoute.LOGIN);
                }}
                className="font-semibold text-[var(--mh-primary-deep)] transition-colors hover:text-[var(--mh-primary)]"
              >
                {mode === 'login' ? 'Register now' : 'Sign in instead'}
              </button>
            </p>

            <form className="mt-6 space-y-5" onSubmit={handleSubmit}>
              {mode === 'register' && (
                <div>
                  <Input
                    id="name"
                    label="Full Name"
                    type="text"
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    placeholder="Optional"
                  />
                  {fieldErrors.name && <p className="mt-1 text-sm text-red-600">{fieldErrors.name}</p>}
                </div>
              )}

              {mode === 'register' && (
                <div>
                  <label className="mb-1.5 block text-sm font-medium text-slate-700">I am a</label>
                  <div className="flex gap-3">
                    <button
                      type="button"
                      onClick={() => setRole('patient')}
                      className={`flex-1 rounded-xl border-2 px-4 py-2.5 text-sm font-medium transition-all duration-200 ${
                        role === 'patient'
                          ? 'border-[var(--mh-primary)] bg-[var(--mh-primary-soft)] text-[var(--mh-primary-deep)]'
                          : 'border-[var(--mh-border)] bg-white text-slate-600 hover:bg-slate-50'
                      }`}
                    >
                      🩺 Patient
                    </button>
                    <button
                      type="button"
                      onClick={() => setRole('doctor')}
                      className={`flex-1 rounded-xl border-2 px-4 py-2.5 text-sm font-medium transition-all duration-200 ${
                        role === 'doctor'
                          ? 'border-[var(--mh-primary)] bg-[var(--mh-primary-soft)] text-[var(--mh-primary-deep)]'
                          : 'border-[var(--mh-border)] bg-white text-slate-600 hover:bg-slate-50'
                      }`}
                    >
                      👨‍⚕️ Doctor
                    </button>
                  </div>
                </div>
              )}

              <div>
                <Input
                  id="email"
                  label="Email address"
                  type="email"
                  autoComplete="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                />
                {fieldErrors.email && <p className="mt-1 text-sm text-red-600">{fieldErrors.email}</p>}
              </div>

              <div>
                <Input
                  id="password"
                  label="Password"
                  type="password"
                  autoComplete={mode === 'login' ? 'current-password' : 'new-password'}
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                />
                {fieldErrors.password && <p className="mt-1 text-sm text-red-600">{fieldErrors.password}</p>}
              </div>

              {mode === 'register' && (
                <div>
                  <Input
                    id="confirmPassword"
                    label="Confirm Password"
                    type="password"
                    required
                    value={confirmPassword}
                    onChange={(e) => setConfirmPassword(e.target.value)}
                  />
                  {fieldErrors.password_confirm && (
                    <p className="mt-1 text-sm text-red-600">{fieldErrors.password_confirm}</p>
                  )}
                </div>
              )}

              {displayError && (
                <div className="rounded-xl border border-red-200 bg-red-50 p-4">
                  <h3 className="text-sm font-semibold text-red-800">Error</h3>
                  <p className="mt-1 text-sm text-red-700">{displayError}</p>
                </div>
              )}

              <Button type="submit" className="w-full justify-center py-2.5" isLoading={isLoading}>
                {mode === 'login' ? 'Sign in' : 'Register'}
              </Button>
            </form>
          </Card>
        </div>
      </div>
    </div>
  );
};
