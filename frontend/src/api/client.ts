/**
 * MedHelp API Client
 * Central Axios instance with JWT handling, token refresh, and error normalization.
 */

/// <reference types="vite/client" />

import axios, { AxiosInstance, AxiosError, InternalAxiosRequestConfig } from 'axios';

// =============================================================================
// CONFIGURATION
// =============================================================================

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';
const TIMEOUT = 30000; // 30 seconds

// =============================================================================
// TOKEN STORAGE (Memory-first for security)
// =============================================================================

interface TokenStore {
    accessToken: string | null;
    refreshToken: string | null;
}

// In-memory token store (more secure than localStorage for access tokens)
const tokenStore: TokenStore = {
    accessToken: null,
    refreshToken: null,
};

/**
 * Get stored tokens
 */
export const getTokens = (): TokenStore => ({ ...tokenStore });

/**
 * Set tokens in memory and persist refresh token
 */
export const setTokens = (access: string | null, refresh: string | null): void => {
    tokenStore.accessToken = access;
    tokenStore.refreshToken = refresh;

    // Persist refresh token to localStorage for session recovery
    if (refresh) {
        localStorage.setItem('medhelp_refresh_token', refresh);
    } else {
        localStorage.removeItem('medhelp_refresh_token');
    }
};

/**
 * Clear all tokens
 */
export const clearTokens = (): void => {
    tokenStore.accessToken = null;
    tokenStore.refreshToken = null;
    localStorage.removeItem('medhelp_refresh_token');
};

/**
 * Restore refresh token from localStorage on page load
 */
export const restoreRefreshToken = (): string | null => {
    const saved = localStorage.getItem('medhelp_refresh_token');
    if (saved) {
        tokenStore.refreshToken = saved;
    }
    return saved;
};

// =============================================================================
// AXIOS INSTANCE
// =============================================================================

const apiClient: AxiosInstance = axios.create({
    baseURL: API_BASE_URL,
    timeout: TIMEOUT,
    headers: {
        'Content-Type': 'application/json',
        'Accept': 'application/json',
    },
});

// =============================================================================
// REQUEST INTERCEPTOR - Attach JWT
// =============================================================================

apiClient.interceptors.request.use(
    (config: InternalAxiosRequestConfig) => {
        const { accessToken } = getTokens();

        if (accessToken && config.headers) {
            config.headers.Authorization = `Bearer ${accessToken}`;
        }

        return config;
    },
    (error) => Promise.reject(error)
);

// =============================================================================
// RESPONSE INTERCEPTOR - Handle 401 & Token Refresh
// =============================================================================

let isRefreshing = false;
let refreshSubscribers: Array<(token: string) => void> = [];

const subscribeTokenRefresh = (callback: (token: string) => void) => {
    refreshSubscribers.push(callback);
};

const onTokenRefreshed = (token: string) => {
    refreshSubscribers.forEach((callback) => callback(token));
    refreshSubscribers = [];
};

apiClient.interceptors.response.use(
    (response) => response,
    async (error: AxiosError) => {
        const originalRequest = error.config as InternalAxiosRequestConfig & { _retry?: boolean };

        // Handle 401 Unauthorized
        if (error.response?.status === 401 && !originalRequest._retry) {
            const { refreshToken } = getTokens();

            // No refresh token - force logout
            if (!refreshToken) {
                clearTokens();
                window.location.href = '/login';
                return Promise.reject(error);
            }

            // Already refreshing - queue this request
            if (isRefreshing) {
                return new Promise((resolve) => {
                    subscribeTokenRefresh((token: string) => {
                        if (originalRequest.headers) {
                            originalRequest.headers.Authorization = `Bearer ${token}`;
                        }
                        resolve(apiClient(originalRequest));
                    });
                });
            }

            // Start refresh
            originalRequest._retry = true;
            isRefreshing = true;

            try {
                const response = await axios.post(`${API_BASE_URL}/api/auth/refresh/`, {
                    refresh: refreshToken,
                });

                const { access, refresh: newRefresh } = response.data.data.tokens;
                setTokens(access, newRefresh);
                onTokenRefreshed(access);

                if (originalRequest.headers) {
                    originalRequest.headers.Authorization = `Bearer ${access}`;
                }

                return apiClient(originalRequest);
            } catch (refreshError) {
                // Refresh failed - force logout
                clearTokens();
                window.location.href = '/login';
                return Promise.reject(refreshError);
            } finally {
                isRefreshing = false;
            }
        }

        return Promise.reject(error);
    }
);

// =============================================================================
// EXPORTS
// =============================================================================

export default apiClient;
export { API_BASE_URL };
