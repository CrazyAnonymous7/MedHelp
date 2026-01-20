/**
 * MedHelp Profile Page
 * User profile with backend integration.
 */

import React, { useState } from 'react';
import { useAuth } from '../src/context/AuthContext';
import { Card, Button, Input } from '../components/ui/UIComponents';
import { User, Save, Loader, CheckCircle } from 'lucide-react';
import userService from '../src/services/userService';
import { normalizeError, ApiError } from '../src/api/errors';

export const Profile: React.FC = () => {
    const { user, updateUser } = useAuth();
    const [isEditing, setIsEditing] = useState(false);
    const [isSaving, setIsSaving] = useState(false);
    const [success, setSuccess] = useState(false);
    const [error, setError] = useState<string | null>(null);

    // Form state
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
        <div className="max-w-3xl mx-auto py-10 px-4 sm:px-6 lg:px-8">
            <div className="space-y-6">
                {/* Header */}
                <div className="flex items-center space-x-5">
                    <div className="h-16 w-16 bg-teal-600 rounded-full flex items-center justify-center">
                        <span className="text-2xl font-bold text-white">{getInitial()}</span>
                    </div>
                    <div>
                        <h1 className="text-2xl font-bold text-gray-900">
                            {user?.name !== user?.email ? user?.name : 'Your Profile'}
                        </h1>
                        <p className="text-sm font-medium text-gray-500">{user?.email}</p>
                        {user?.is_verified ? (
                            <span className="inline-flex items-center text-xs text-green-600">
                                <CheckCircle className="h-3 w-3 mr-1" />
                                Verified
                            </span>
                        ) : (
                            <span className="text-xs text-yellow-600">Email not verified</span>
                        )}
                    </div>
                </div>

                {/* Success Message */}
                {success && (
                    <div className="rounded-md bg-green-50 p-4">
                        <p className="text-sm text-green-700">Profile updated successfully!</p>
                    </div>
                )}

                {/* Error Message */}
                {error && (
                    <div className="rounded-md bg-red-50 p-4">
                        <p className="text-sm text-red-700">{error}</p>
                    </div>
                )}

                {/* Personal Information */}
                <Card title="Personal Information">
                    <form className="space-y-6" onSubmit={(e) => { e.preventDefault(); handleSave(); }}>
                        <div className="grid grid-cols-1 gap-y-6 gap-x-4 sm:grid-cols-6">
                            <div className="sm:col-span-3">
                                <Input
                                    label="Full Name"
                                    value={isEditing ? name : (user?.name || '')}
                                    onChange={(e) => setName(e.target.value)}
                                    readOnly={!isEditing}
                                    className={!isEditing ? 'bg-gray-50' : ''}
                                />
                            </div>
                            <div className="sm:col-span-3">
                                <Input
                                    label="Email Address"
                                    value={user?.email || ''}
                                    readOnly
                                    className="bg-gray-50"
                                />
                                <p className="mt-1 text-xs text-gray-500">Email cannot be changed</p>
                            </div>
                        </div>

                        <div className="border-t border-gray-100 pt-6">
                            <div className="flex justify-end gap-3">
                                {isEditing ? (
                                    <>
                                        <Button variant="secondary" type="button" onClick={handleCancel}>
                                            Cancel
                                        </Button>
                                        <Button type="submit" disabled={isSaving}>
                                            {isSaving ? (
                                                <>
                                                    <Loader className="animate-spin h-4 w-4 mr-2" />
                                                    Saving...
                                                </>
                                            ) : (
                                                <>
                                                    <Save className="h-4 w-4 mr-2" />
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

                {/* Account Stats */}
                <Card title="Account Information">
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                        <div>
                            <p className="text-sm text-gray-500">User ID</p>
                            <p className="font-medium">{user?.id}</p>
                        </div>
                        <div>
                            <p className="text-sm text-gray-500">Account Status</p>
                            <p className="font-medium text-green-600">Active</p>
                        </div>
                    </div>
                </Card>

                {/* Connected Physicians */}
                <Card title="Connected Physicians">
                    <div className="text-center py-8">
                        <User className="mx-auto h-12 w-12 text-gray-300" />
                        <h3 className="mt-2 text-sm font-medium text-gray-900">No doctors connected</h3>
                        <p className="mt-1 text-sm text-gray-500">Share your reports with your healthcare provider.</p>
                        <div className="mt-6">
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
