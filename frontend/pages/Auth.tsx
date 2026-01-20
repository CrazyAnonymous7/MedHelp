/**
 * MedHelp Auth Page
 * Login and registration with backend integration.
 */

import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../src/context/AuthContext';
import { Button, Input, Card } from '../components/ui/UIComponents';
import { AppRoute } from '../src/types';
import { Activity } from 'lucide-react';
import { getFieldError, isValidationError } from '../src/api/errors';
import type { ApiError } from '../src/api/errors';

export const AuthPage: React.FC<{ mode: 'login' | 'register' }> = ({ mode }) => {
  const { login, register, isLoading, error: authError, clearError } = useAuth();
  const navigate = useNavigate();
  const [localError, setLocalError] = useState<string | null>(null);
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});

  // Form State
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [name, setName] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLocalError(null);
    setFieldErrors({});
    clearError();

    // Client-side validation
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
          name: name || undefined
        });
      }
      navigate(AppRoute.DASHBOARD);
    } catch (err: unknown) {
      const apiError = err as ApiError;

      // Extract field errors
      if (isValidationError(apiError) && apiError.fieldErrors) {
        const errors: Record<string, string> = {};
        apiError.fieldErrors.forEach(fe => {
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
    <div className="min-h-screen bg-gray-50 flex flex-col justify-center py-12 sm:px-6 lg:px-8">
      <div className="sm:mx-auto sm:w-full sm:max-w-md">
        <div className="flex justify-center">
          <Activity className="h-12 w-12 text-teal-600" />
        </div>
        <h2 className="mt-6 text-center text-3xl font-extrabold text-gray-900">
          {mode === 'login' ? 'Sign in to your account' : 'Create a new account'}
        </h2>
        <p className="mt-2 text-center text-sm text-gray-600">
          Or{' '}
          <button
            onClick={() => {
              clearError();
              setLocalError(null);
              setFieldErrors({});
              navigate(mode === 'login' ? AppRoute.REGISTER : AppRoute.LOGIN);
            }}
            className="font-medium text-teal-600 hover:text-teal-500"
          >
            {mode === 'login' ? 'register a new account' : 'sign in to existing account'}
          </button>
        </p>
      </div>

      <div className="mt-8 sm:mx-auto sm:w-full sm:max-w-md">
        <Card className="py-8 px-4 shadow sm:rounded-lg sm:px-10">
          <form className="space-y-6" onSubmit={handleSubmit}>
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
                {fieldErrors.name && (
                  <p className="mt-1 text-sm text-red-600">{fieldErrors.name}</p>
                )}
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
              {fieldErrors.email && (
                <p className="mt-1 text-sm text-red-600">{fieldErrors.email}</p>
              )}
            </div>

            <div>
              <Input
                id="password"
                label="Password"
                type="password"
                autoComplete={mode === 'login' ? "current-password" : "new-password"}
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
              />
              {fieldErrors.password && (
                <p className="mt-1 text-sm text-red-600">{fieldErrors.password}</p>
              )}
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
              <div className="rounded-md bg-red-50 p-4">
                <div className="flex">
                  <div className="ml-3">
                    <h3 className="text-sm font-medium text-red-800">Error</h3>
                    <div className="mt-2 text-sm text-red-700">
                      <p>{displayError}</p>
                    </div>
                  </div>
                </div>
              </div>
            )}

            <div>
              <Button type="submit" className="w-full flex justify-center" isLoading={isLoading}>
                {mode === 'login' ? 'Sign in' : 'Register'}
              </Button>
            </div>
          </form>
        </Card>
      </div>
    </div>
  );
};