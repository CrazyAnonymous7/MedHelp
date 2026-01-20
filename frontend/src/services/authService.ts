/**
 * MedHelp Auth Service
 * Handles all authentication-related API calls.
 */

import apiClient, { setTokens, clearTokens } from '../api/client';
import { normalizeError, ApiError } from '../api/errors';
import type {
    User,
    AuthTokens,
    AuthResponse,
    LoginRequest,
    RegisterRequest,
    ApiResponse
} from '../types';

// =============================================================================
// AUTH ENDPOINTS
// =============================================================================

const AUTH_ENDPOINTS = {
    REGISTER: '/api/auth/register/',
    LOGIN: '/api/auth/login/',
    LOGOUT: '/api/auth/logout/',
    REFRESH: '/api/auth/refresh/',
    PASSWORD_CHANGE: '/api/auth/password/change/',
} as const;

// =============================================================================
// SERVICE METHODS
// =============================================================================

/**
 * Register a new user
 */
export async function register(data: RegisterRequest): Promise<AuthResponse> {
    try {
        const response = await apiClient.post<ApiResponse<AuthResponse>>(
            AUTH_ENDPOINTS.REGISTER,
            data
        );

        const { user, tokens } = response.data.data;
        setTokens(tokens.access, tokens.refresh);

        return { user, tokens };
    } catch (error) {
        throw normalizeError(error);
    }
}

/**
 * Login with email and password
 */
export async function login(credentials: LoginRequest): Promise<AuthResponse> {
    try {
        const response = await apiClient.post<ApiResponse<AuthResponse>>(
            AUTH_ENDPOINTS.LOGIN,
            credentials
        );

        const { user, tokens } = response.data.data;
        setTokens(tokens.access, tokens.refresh);

        return { user, tokens };
    } catch (error) {
        throw normalizeError(error);
    }
}

/**
 * Logout and invalidate tokens
 */
export async function logout(refreshToken: string): Promise<void> {
    try {
        await apiClient.post(AUTH_ENDPOINTS.LOGOUT, { refresh: refreshToken });
    } catch (error) {
        // Ignore logout errors - clear tokens anyway
        console.warn('Logout request failed:', error);
    } finally {
        clearTokens();
    }
}

/**
 * Refresh access token
 */
export async function refreshToken(refresh: string): Promise<AuthTokens> {
    try {
        const response = await apiClient.post<ApiResponse<{ tokens: AuthTokens }>>(
            AUTH_ENDPOINTS.REFRESH,
            { refresh }
        );

        const { tokens } = response.data.data;
        setTokens(tokens.access, tokens.refresh);

        return tokens;
    } catch (error) {
        clearTokens();
        throw normalizeError(error);
    }
}

/**
 * Change password
 */
export async function changePassword(
    oldPassword: string,
    newPassword: string
): Promise<void> {
    try {
        await apiClient.post(AUTH_ENDPOINTS.PASSWORD_CHANGE, {
            old_password: oldPassword,
            new_password: newPassword,
        });
    } catch (error) {
        throw normalizeError(error);
    }
}

// =============================================================================
// EXPORT ALL
// =============================================================================

export const authService = {
    register,
    login,
    logout,
    refreshToken,
    changePassword,
};

export default authService;
