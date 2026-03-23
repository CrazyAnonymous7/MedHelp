/**
 * MedHelp Profile Page
 * User profile with backend integration.
 */

import React, { useState } from 'react';
import { useAuth } from '../src/context/AuthContext';
import { Card, Button, Input } from '../components/ui/UIComponents';
import { User, Save, Loader, CheckCircle, Mail, ShieldCheck } from 'lucide-react';
import userService from '../src/services/userService';
import { normalizeError, ApiError } from '../src/api/errors';

export const Profile: React.FC = () => {
  const { user, updateUser } = useAuth();
  const [isEditing, setIsEditing] = useState(false);
  const [isSaving, setIsSaving] = useState(false);
  const [success, setSuccess] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [name, setName] = useState(user?.name || '');

  const handleSave = async () => {
    setIsSaving(true);
    setError(null);
    setSuccess(false);

    try {
      const updated = await userService.updateProfile({ name });
      updateUser(updated);
      setIsEditing(false);
      setSuccess(true);
      setTimeout(() => setSuccess(false), 3000);
    } catch (err) {
      const apiError = normalizeError(err) as ApiError;
      setError(apiError.message);
    } finally {
      setIsSaving(false);
    }
  };

  const handleCancel = () => {
    setName(user?.name || '');
    setIsEditing(false);
    setError(null);
  };

  const getInitial = () => {
    if (user?.name && user.name !== user.email) {
      return user.name.charAt(0).toUpperCase();
    }
    return user?.email?.charAt(0).toUpperCase() || 'U';
  };

  return (
    <div className="mx-auto w-full max-w-6xl px-4 py-8 sm:px-6 lg:px-8">
      <section className="rounded-2xl border border-[var(--mh-border)] bg-white p-6 shadow-sm sm:p-8">
        <div className="flex flex-col gap-6 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-center gap-4">
            <div className="flex h-16 w-16 items-center justify-center rounded-full bg-[var(--mh-primary)]">
              <span className="text-2xl font-bold text-white">{getInitial()}</span>
            </div>
            <div>
              <h1 className="text-2xl font-bold text-slate-900">
                {user?.name && user.name !== user.email ? user.name : 'Your Profile'}
              </h1>
              <p className="text-sm text-slate-600">{user?.email}</p>
              <div className="mt-1 inline-flex items-center rounded-full bg-[var(--mh-surface-soft)] px-2.5 py-1 text-xs font-semibold text-slate-700">
                {user?.is_verified ? (
                  <>
                    <CheckCircle className="mr-1 h-3.5 w-3.5 text-emerald-600" /> Verified
                  </>
                ) : (
                  <>
                    <ShieldCheck className="mr-1 h-3.5 w-3.5 text-amber-600" /> Email not verified
                  </>
                )}
              </div>
            </div>
          </div>

          <div className="rounded-xl border border-[var(--mh-border)] bg-[var(--mh-surface-soft)] px-4 py-3 text-sm">
            <p className="font-medium text-slate-900">Account ID: {user?.id}</p>
            <p className="text-slate-600">Status: Active</p>
          </div>
        </div>
      </section>

      {success && (
        <div className="mt-4 rounded-xl border border-emerald-200 bg-emerald-50 p-4">
          <p className="text-sm text-emerald-700">Profile updated successfully.</p>
        </div>
      )}

      {error && (
        <div className="mt-4 rounded-xl border border-red-200 bg-red-50 p-4">
          <p className="text-sm text-red-700">{error}</p>
        </div>
      )}

      <div className="mt-6 grid grid-cols-1 gap-6 lg:grid-cols-3">
        <Card title="Personal Information" className="lg:col-span-2">
          <form
            className="space-y-6"
            onSubmit={(e) => {
              e.preventDefault();
              handleSave();
            }}
          >
            <div className="grid grid-cols-1 gap-5 sm:grid-cols-2">
              <Input
                label="Full Name"
                value={isEditing ? name : user?.name || ''}
                onChange={(e) => setName(e.target.value)}
                readOnly={!isEditing}
                className={!isEditing ? 'bg-slate-50' : ''}
              />

              <div>
                <Input label="Email Address" value={user?.email || ''} readOnly className="bg-slate-50" />
                <p className="mt-1 text-xs text-slate-500">Email cannot be changed</p>
              </div>
            </div>

            <div className="border-t border-[var(--mh-border)] pt-5">
              <div className="flex flex-wrap justify-end gap-3">
                {isEditing ? (
                  <>
                    <Button variant="outline" type="button" onClick={handleCancel}>
                      Cancel
                    </Button>
                    <Button type="submit" disabled={isSaving}>
                      {isSaving ? (
                        <>
                          <Loader className="h-4 w-4 animate-spin" />
                          Saving...
                        </>
                      ) : (
                        <>
                          <Save className="h-4 w-4" />
                          Save Changes
                        </>
                      )}
                    </Button>
                  </>
                ) : (
                  <Button variant="secondary" type="button" onClick={() => setIsEditing(true)}>
                    Edit Profile
                  </Button>
                )}
              </div>
            </div>
          </form>
        </Card>

        <Card title="Profile Summary">
          <div className="space-y-4 text-sm">
            <div className="rounded-xl border border-[var(--mh-border)] bg-[var(--mh-surface-soft)] p-3">
              <p className="text-xs uppercase tracking-wide text-slate-500">Primary Contact</p>
              <p className="mt-1 flex items-center text-slate-800">
                <Mail className="mr-2 h-4 w-4 text-[var(--mh-primary)]" />
                {user?.email}
              </p>
            </div>
            <div className="rounded-xl border border-[var(--mh-border)] bg-[var(--mh-surface-soft)] p-3">
              <p className="text-xs uppercase tracking-wide text-slate-500">Display Name</p>
              <p className="mt-1 flex items-center text-slate-800">
                <User className="mr-2 h-4 w-4 text-[var(--mh-primary)]" />
                {user?.name || 'Not set'}
              </p>
            </div>
          </div>
        </Card>
      </div>

      <div className="mt-6">
        <Card title="Connected Physicians">
          <div className="rounded-xl border border-dashed border-[var(--mh-border)] bg-[var(--mh-surface-soft)] p-8 text-center">
            <User className="mx-auto h-10 w-10 text-slate-400" />
            <h3 className="mt-3 text-base font-semibold text-slate-900">No doctors connected</h3>
            <p className="mt-1 text-sm text-slate-600">Share your reports with your healthcare provider.</p>
            <div className="mt-5">
              <Button variant="outline" disabled>
                Send Invitation (Coming Soon)
              </Button>
            </div>
          </div>
        </Card>
      </div>
    </div>
  );
};
