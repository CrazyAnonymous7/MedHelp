/**
 * MedHelp User Service
 * Handles user profile API calls.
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
// SERVICE METHODS
// =============================================================================

/**
 * Get current user profile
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
 * Update current user profile
 */
export async function updateProfile(data: Partial<User>): Promise<User> {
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
