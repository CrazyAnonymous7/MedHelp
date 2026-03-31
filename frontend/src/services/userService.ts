/**
 * MedHelp User Service
 * Handles user profile API calls, extended for address/location.
 */

import apiClient from '../api/client';
import { normalizeError } from '../api/errors';
import type { User, UserProfile, ApiResponse } from '../types';

// =============================================================================
// USER ENDPOINTS
// =============================================================================

const USER_ENDPOINTS = {
    ME: '/api/users/me/',
} as const;

// =============================================================================
// TYPES
// =============================================================================

export interface ProfileUpdateData {
    name?: string;
    address?: string;
    latitude?: number | null;
    longitude?: number | null;
    phone_number?: string;
    blood_group?: string;
}

// =============================================================================
// SERVICE METHODS
// =============================================================================

/**
 * Get current user with full profile
 */
export async function getCurrentUser(): Promise<User> {
    try {
        const response = await apiClient.get<ApiResponse<User>>(USER_ENDPOINTS.ME);
        return response.data.data;
    } catch (error) {
        throw normalizeError(error);
    }
}

/**
 * Update current user profile (name + profile fields)
 */
export async function updateProfile(data: ProfileUpdateData): Promise<User> {
    try {
        const response = await apiClient.patch<ApiResponse<User>>(
            USER_ENDPOINTS.ME,
            data
        );
        return response.data.data;
    } catch (error) {
        throw normalizeError(error);
    }
}

// =============================================================================
// EXPORT ALL
// =============================================================================

export const userService = {
    getCurrentUser,
    updateProfile,
};

export default userService;
