/**
 * MedHelp Profile Page
 * User profile with backend integration.
 * Extended with address/location fields and role display.
 */

import React, { useState, useEffect, useRef } from 'react';
import { useAuth } from '../src/context/AuthContext';
import { Card, Button, Input, Badge } from '../components/ui/UIComponents';
import { User, Save, Loader, CheckCircle, Mail, ShieldCheck, MapPin, Phone, Stethoscope } from 'lucide-react';
import userService from '../src/services/userService';
import { normalizeError, ApiError } from '../src/api/errors';
import type { UserProfile } from '../src/types';

type NominatimSuggestion = {
  display_name: string;
  lat: string;
  lon: string;
};

const formatCoordinate = (value: number): string => value.toFixed(6);
const BLOOD_GROUP_OPTIONS = ['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-'] as const;

export const Profile: React.FC = () => {
  const { user, isDoctor, updateUser } = useAuth();
  const [isEditing, setIsEditing] = useState(false);
  const [isSaving, setIsSaving] = useState(false);
  const [success, setSuccess] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [profileData, setProfileData] = useState<UserProfile | null>(null);
  const [loadingProfile, setLoadingProfile] = useState(true);

  const [name, setName] = useState(user?.name || '');
  const [address, setAddress] = useState('');
  const [latitude, setLatitude] = useState('');
  const [longitude, setLongitude] = useState('');
  const [phoneNumber, setPhoneNumber] = useState('');
  const [bloodGroup, setBloodGroup] = useState('');
  const [addressSuggestions, setAddressSuggestions] = useState<NominatimSuggestion[]>([]);
  const searchTimeoutRef = useRef<number | undefined>(undefined);

  // Load full profile data
  useEffect(() => {
    const loadProfile = async () => {
      try {
        setLoadingProfile(true);
        const fullUser = await userService.getCurrentUser();
        if (fullUser.profile) {
          setProfileData(fullUser.profile);
          setAddress(fullUser.profile.address || '');
          setLatitude(fullUser.profile.latitude?.toString() || '');
          setLongitude(fullUser.profile.longitude?.toString() || '');
          setPhoneNumber(fullUser.profile.phone_number || '');
          setBloodGroup(fullUser.profile.blood_group || '');
        }
        setName(fullUser.name || '');
      } catch (err) {
        // Silently fail - use auth context data
      } finally {
        setLoadingProfile(false);
      }
    };
    loadProfile();
  }, []);

  useEffect(() => {
    return () => {
      if (searchTimeoutRef.current) {
        window.clearTimeout(searchTimeoutRef.current);
      }
    };
  }, []);

  const fetchAddressSuggestions = (value: string) => {
    if (searchTimeoutRef.current) {
      window.clearTimeout(searchTimeoutRef.current);
    }

    searchTimeoutRef.current = window.setTimeout(async () => {
      try {
        const response = await fetch(
          `https://nominatim.openstreetmap.org/search?format=json&q=${encodeURIComponent(value)}&addressdetails=1&limit=10`,
        );
        const data = (await response.json()) as NominatimSuggestion[];
        setAddressSuggestions(data);
      } catch {
        setAddressSuggestions([]);
      }
    }, 400);
  };

  const handleAddressChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const value = e.target.value;
    setAddress(value);

    if (value.trim().length < 3) {
      setAddressSuggestions([]);
      return;
    }

    fetchAddressSuggestions(value);
  };

  const handleSave = async () => {
    setIsSaving(true);
    setError(null);
    setSuccess(false);

    // Validate lat/lng
    if (latitude && (parseFloat(latitude) < -90 || parseFloat(latitude) > 90)) {
      setError('Latitude must be between -90 and 90.');
      setIsSaving(false);
      return;
    }
    if (longitude && (parseFloat(longitude) < -180 || parseFloat(longitude) > 180)) {
      setError('Longitude must be between -180 and 180.');
      setIsSaving(false);
      return;
    }
    if (phoneNumber && (!/^\d{10}$/.test(phoneNumber))) {
      setError('Phone number must be exactly 10 digits.');
      setIsSaving(false);
      return;
    }
    if (bloodGroup && !BLOOD_GROUP_OPTIONS.includes(bloodGroup as typeof BLOOD_GROUP_OPTIONS[number])) {
      setError('Invalid blood group.');
      setIsSaving(false);
      return;
    }

    try {
      const updated = await userService.updateProfile({
        name,
        address,
        latitude: latitude ? parseFloat(latitude) : null,
        longitude: longitude ? parseFloat(longitude) : null,
        phone_number: phoneNumber,
        blood_group: bloodGroup,
      });
      if (updated.profile) {
        setProfileData(updated.profile);
        setAddress(updated.profile.address || '');
        setLatitude(updated.profile.latitude?.toString() || '');
        setLongitude(updated.profile.longitude?.toString() || '');
        setPhoneNumber(updated.profile.phone_number || '');
        setBloodGroup(updated.profile.blood_group || '');
      }
      updateUser(updated);
      setAddressSuggestions([]);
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
    setAddress(profileData?.address || '');
    setLatitude(profileData?.latitude?.toString() || '');
    setLongitude(profileData?.longitude?.toString() || '');
    setPhoneNumber(profileData?.phone_number || '');
    setBloodGroup(profileData?.blood_group || '');
    setAddressSuggestions([]);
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
    <div className="mx-auto w-[90%] px-4 py-8 sm:px-6 lg:px-8">
      <section className="rounded-2xl border border-[var(--mh-border)] bg-white p-6 shadow-sm sm:p-8">
        <div className="flex flex-col gap-6 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-center gap-4">
            <div className={`flex h-16 w-16 items-center justify-center rounded-full ${isDoctor ? 'bg-blue-600' : 'bg-[var(--mh-primary)]'}`}>
              <span className="text-2xl font-bold text-white">{getInitial()}</span>
            </div>
            <div>
              <h1 className="text-2xl font-bold text-slate-900">
                {user?.name && user.name !== user.email ? user.name : 'Your Profile'}
              </h1>
              <p className="text-sm text-slate-600">{user?.email}</p>
              <div className="mt-1 flex items-center gap-2">
                {/* Role Badge */}
                <Badge type={isDoctor ? 'neutral' : 'success'}>
                  {isDoctor ? (
                    <><Stethoscope className="mr-1 h-3 w-3" /> Doctor</>
                  ) : (
                    <><User className="mr-1 h-3 w-3" /> Patient</>
                  )}
                </Badge>
                {/* Verification Badge */}
                <div className="inline-flex items-center rounded-full bg-[var(--mh-surface-soft)] px-2.5 py-1 text-xs font-semibold text-slate-700">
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
          </div>

          <div className="rounded-xl border border-[var(--mh-border)] bg-[var(--mh-surface-soft)] px-4 py-3 text-sm">
            <p className="font-medium text-slate-900">Account ID: {user?.id}</p>
            <p className="text-slate-600">Role: {isDoctor ? 'Doctor' : 'Patient'}</p>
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
              <div>
                <Input
                  label="Phone Number"
                  type="tel"
                  inputMode="numeric"
                  maxLength={10}
                  placeholder="10-digit phone number"
                  value={isEditing ? phoneNumber : profileData?.phone_number || ''}
                  onChange={(e) => {
                    const digitsOnly = e.target.value.replace(/\D/g, '').slice(0, 10);
                    setPhoneNumber(digitsOnly);
                  }}
                  readOnly={!isEditing}
                  className={!isEditing ? 'bg-slate-50' : ''}
                />
                <p className="mt-1 text-xs text-slate-500">Numbers only, exactly 10 digits</p>
              </div>
              <div>
                {isEditing ? (
                  <>
                    <label className="mb-1.5 block text-sm font-medium text-slate-700">Blood Group</label>
                    <select
                      value={bloodGroup}
                      onChange={(e) => setBloodGroup(e.target.value)}
                      className="block w-full rounded-xl border bg-white px-3 py-2.5 text-sm text-slate-900 shadow-sm transition-colors duration-200 focus:outline-none focus:ring-2 focus:ring-emerald-100 border-[var(--mh-border)] focus:border-[var(--mh-primary)]"
                    >
                      <option value="">Select blood group</option>
                      {BLOOD_GROUP_OPTIONS.map((group) => (
                        <option key={group} value={group}>
                          {group}
                        </option>
                      ))}
                    </select>
                  </>
                ) : (
                  <Input
                    label="Blood Group"
                    value={profileData?.blood_group || ''}
                    readOnly
                    className="bg-slate-50"
                  />
                )}
              </div>
            </div>

            {/* Address & Location */}
            <div>
              <h3 className="mb-3 flex items-center text-sm font-semibold text-slate-700">
                <MapPin className="mr-1.5 h-4 w-4 text-[var(--mh-primary)]" />
                Location Information
              </h3>
              <div className="grid grid-cols-1 gap-5 sm:grid-cols-2">
                <div className="sm:col-span-2">
                  <label className="mb-1.5 block text-sm font-medium text-slate-700">Address</label>
                  <div className="relative">
                    <input
                      type="text"
                      placeholder="Enter your address"
                      value={isEditing ? address : profileData?.address || ''}
                      onChange={handleAddressChange}
                      readOnly={!isEditing}
                      autoComplete="off"
                      className={`block w-full rounded-xl border bg-white px-3 py-2.5 text-sm text-slate-900 placeholder:text-slate-400 shadow-sm transition-colors duration-200 focus:outline-none focus:ring-2 focus:ring-emerald-100 border-[var(--mh-border)] focus:border-[var(--mh-primary)] ${
                        !isEditing ? 'bg-slate-50' : ''
                      }`}
                    />
                    {isEditing && addressSuggestions.length > 0 && (
                      <div className="absolute z-30 mt-1 max-h-48 w-full overflow-y-auto rounded-lg border border-[var(--mh-border)] bg-white shadow-lg">
                        {addressSuggestions.map((suggestion, index) => (
                          <button
                            key={`${suggestion.display_name}-${index}`}
                            type="button"
                            className="block w-full cursor-pointer px-3 py-2 text-left text-sm text-slate-700 transition-colors duration-200 hover:bg-[var(--mh-surface-soft)]"
                            onClick={() => {
                              setAddress(suggestion.display_name);
                              setLatitude(formatCoordinate(parseFloat(suggestion.lat)));
                              setLongitude(formatCoordinate(parseFloat(suggestion.lon)));
                              setAddressSuggestions([]);
                            }}
                          >
                            {suggestion.display_name}
                          </button>
                        ))}
                      </div>
                    )}
                  </div>
                </div>
                <Input
                  label="Latitude"
                  type="number"
                  step="0.000001"
                  min="-90"
                  max="90"
                  placeholder="-90 to 90"
                  value={isEditing ? latitude : profileData?.latitude?.toString() || ''}
                  onChange={(e) => setLatitude(e.target.value)}
                  readOnly={!isEditing}
                  className={!isEditing ? 'bg-slate-50' : ''}
                />
                <Input
                  label="Longitude"
                  type="number"
                  step="0.000001"
                  min="-180"
                  max="180"
                  placeholder="-180 to 180"
                  value={isEditing ? longitude : profileData?.longitude?.toString() || ''}
                  onChange={(e) => setLongitude(e.target.value)}
                  readOnly={!isEditing}
                  className={!isEditing ? 'bg-slate-50' : ''}
                />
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
            {profileData?.address && (
              <div className="rounded-xl border border-[var(--mh-border)] bg-[var(--mh-surface-soft)] p-3">
                <p className="text-xs uppercase tracking-wide text-slate-500">Address</p>
                <p className="mt-1 flex items-center text-slate-800">
                  <MapPin className="mr-2 h-4 w-4 text-[var(--mh-primary)]" />
                  {profileData.address}
                </p>
              </div>
            )}
            {profileData?.phone_number && (
              <div className="rounded-xl border border-[var(--mh-border)] bg-[var(--mh-surface-soft)] p-3">
                <p className="text-xs uppercase tracking-wide text-slate-500">Phone Number</p>
                <p className="mt-1 flex items-center text-slate-800">
                  <Phone className="mr-2 h-4 w-4 text-[var(--mh-primary)]" />
                  {profileData.phone_number}
                </p>
              </div>
            )}
            {profileData?.blood_group && (
              <div className="rounded-xl border border-[var(--mh-border)] bg-[var(--mh-surface-soft)] p-3">
                <p className="text-xs uppercase tracking-wide text-slate-500">Blood Group</p>
                <p className="mt-1 text-slate-800">{profileData.blood_group}</p>
              </div>
            )}
          </div>
        </Card>
      </div>
    </div>
  );
};
