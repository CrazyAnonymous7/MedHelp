/**
 * MedHelp Auth Context
 * Production-grade authentication with JWT, token refresh, and session persistence.
 * Extended with role-based auth (patient/doctor).
 */

import React, {
    createContext,
    useContext,
    useState,
    useEffect,
    useCallback,
    useMemo,
    ReactNode
} from 'react';
import { jwtDecode } from 'jwt-decode';
import {
    getTokens,
    setTokens,
    clearTokens,
    restoreRefreshToken
} from '../api/client';
import authService from '../services/authService';
import userService from '../services/userService';
import type { User, LoginRequest, RegisterRequest, UserRoleType } from '../types';
import { ApiError, ErrorCode } from '../api/errors';

// =============================================================================
// TYPES
// =============================================================================

interface JwtPayload {
    user_id: number;
    email: string;
    name: string;
    is_verified: boolean;
    role: UserRoleType;
    exp: number;
    iat: number;
}

interface AuthState {
    user: User | null;
    isAuthenticated: boolean;
    isLoading: boolean;
    error: ApiError | null;
}

interface AuthContextType extends AuthState {
    login: (credentials: LoginRequest) => Promise<void>;
    register: (data: RegisterRequest) => Promise<void>;
    logout: () => Promise<void>;
    refreshAuth: () => Promise<boolean>;
    clearError: () => void;
    updateUser: (user: Partial<User>) => void;
    isDoctor: boolean;
    isPatient: boolean;
}

// =============================================================================
// CONTEXT
// =============================================================================

const AuthContext = createContext<AuthContextType | undefined>(undefined);

// =============================================================================
// UTILITIES
// =============================================================================

/**
 * Decode JWT and extract user info
 */
function decodeToken(token: string): User | null {
    try {
        const decoded = jwtDecode<JwtPayload>(token);
        return {
            id: decoded.user_id,
            email: decoded.email,
            name: decoded.name,
            is_verified: decoded.is_verified,
            role: decoded.role || 'patient',
        };
    } catch {
        return null;
    }
}

/**
 * Check if token is expired
 */
function isTokenExpired(token: string): boolean {
    try {
        const decoded = jwtDecode<JwtPayload>(token);
        // Add 30 second buffer
        return decoded.exp * 1000 < Date.now() + 30000;
    } catch {
        return true;
    }
}

// =============================================================================
// PROVIDER
// =============================================================================

export const AuthProvider: React.FC<{ children: ReactNode }> = ({ children }) => {
    const [state, setState] = useState<AuthState>({
        user: null,
        isAuthenticated: false,
        isLoading: true,
        error: null,
    });

    // -------------------------------------------------------------------------
    // REFRESH AUTH
    // -------------------------------------------------------------------------

    const refreshAuth = useCallback(async (): Promise<boolean> => {
        const refreshToken = restoreRefreshToken();

        if (!refreshToken) {
            setState(prev => ({ ...prev, isLoading: false }));
            return false;
        }

        try {
            const tokens = await authService.refreshToken(refreshToken);
            const user = decodeToken(tokens.access);

            if (user) {
                setState({
                    user,
                    isAuthenticated: true,
                    isLoading: false,
                    error: null,
                });
                return true;
            }
        } catch (error) {
            clearTokens();
        }

        setState({
            user: null,
            isAuthenticated: false,
            isLoading: false,
            error: null,
        });
        return false;
    }, []);

    // -------------------------------------------------------------------------
    // INITIAL AUTH CHECK
    // -------------------------------------------------------------------------

    useEffect(() => {
        const initAuth = async () => {
            const { accessToken } = getTokens();

            // If we have a valid access token, use it
            if (accessToken && !isTokenExpired(accessToken)) {
                const user = decodeToken(accessToken);
                if (user) {
                    setState({
                        user,
                        isAuthenticated: true,
                        isLoading: false,
                        error: null,
                    });
                    return;
                }
            }

            // Otherwise try to refresh
            await refreshAuth();
        };

        initAuth();
    }, [refreshAuth]);

    // -------------------------------------------------------------------------
    // AUTO REFRESH BEFORE EXPIRY
    // -------------------------------------------------------------------------

    useEffect(() => {
        if (!state.isAuthenticated) return;

        const { accessToken } = getTokens();
        if (!accessToken) return;

        try {
            const decoded = jwtDecode<JwtPayload>(accessToken);
            const expiresIn = decoded.exp * 1000 - Date.now();
            // Refresh 1 minute before expiry
            const refreshIn = Math.max(expiresIn - 60000, 0);

            const timeout = setTimeout(() => {
                refreshAuth();
            }, refreshIn);

            return () => clearTimeout(timeout);
        } catch {
            // Token decode failed - ignore
        }
    }, [state.isAuthenticated, refreshAuth]);

    // -------------------------------------------------------------------------
    // LOGIN
    // -------------------------------------------------------------------------

    const login = useCallback(async (credentials: LoginRequest): Promise<void> => {
        setState(prev => ({ ...prev, isLoading: true, error: null }));

        try {
            const { user, tokens } = await authService.login(credentials);

            setState({
                user,
                isAuthenticated: true,
                isLoading: false,
                error: null,
            });
        } catch (error) {
            setState(prev => ({
                ...prev,
                isLoading: false,
                error: error as ApiError,
            }));
            throw error;
        }
    }, []);

    // -------------------------------------------------------------------------
    // REGISTER
    // -------------------------------------------------------------------------

    const register = useCallback(async (data: RegisterRequest): Promise<void> => {
        setState(prev => ({ ...prev, isLoading: true, error: null }));

        try {
            const { user, tokens } = await authService.register(data);

            setState({
                user,
                isAuthenticated: true,
                isLoading: false,
                error: null,
            });
        } catch (error) {
            setState(prev => ({
                ...prev,
                isLoading: false,
                error: error as ApiError,
            }));
            throw error;
        }
    }, []);

    // -------------------------------------------------------------------------
    // LOGOUT
    // -------------------------------------------------------------------------

    const logout = useCallback(async (): Promise<void> => {
        const { refreshToken } = getTokens();

        setState(prev => ({ ...prev, isLoading: true }));

        if (refreshToken) {
            await authService.logout(refreshToken);
        } else {
            clearTokens();
        }

        setState({
            user: null,
            isAuthenticated: false,
            isLoading: false,
            error: null,
        });
    }, []);

    // -------------------------------------------------------------------------
    // UTILITIES
    // -------------------------------------------------------------------------

    const clearError = useCallback(() => {
        setState(prev => ({ ...prev, error: null }));
    }, []);

    const updateUser = useCallback((updates: Partial<User>) => {
        setState(prev => ({
            ...prev,
            user: prev.user ? { ...prev.user, ...updates } : null,
        }));
    }, []);

    const isDoctor = state.user?.role === 'doctor';
    const isPatient = state.user?.role === 'patient' || (state.user !== null && !state.user.role);

    // -------------------------------------------------------------------------
    // CONTEXT VALUE
    // -------------------------------------------------------------------------

    const value = useMemo<AuthContextType>(() => ({
        ...state,
        login,
        register,
        logout,
        refreshAuth,
        clearError,
        updateUser,
        isDoctor,
        isPatient,
    }), [state, login, register, logout, refreshAuth, clearError, updateUser, isDoctor, isPatient]);

    return (
        <AuthContext.Provider value={value}>
            {children}
        </AuthContext.Provider>
    );
};

// =============================================================================
// HOOK
// =============================================================================

export function useAuth(): AuthContextType {
    const context = useContext(AuthContext);

    if (context === undefined) {
        throw new Error('useAuth must be used within an AuthProvider');
    }

    return context;
}

export default AuthContext;
