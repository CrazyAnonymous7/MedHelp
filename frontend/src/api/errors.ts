/**
 * MedHelp API Error Handling
 * Enterprise-grade error normalization and handling utilities.
 */

import { AxiosError } from 'axios';

// =============================================================================
// ERROR TYPES
// =============================================================================

export enum ErrorCode {
    // Client Errors
    VALIDATION_ERROR = 'VALIDATION_ERROR',
    AUTHENTICATION_REQUIRED = 'AUTHENTICATION_REQUIRED',
    INVALID_CREDENTIALS = 'INVALID_CREDENTIALS',
    PERMISSION_DENIED = 'PERMISSION_DENIED',
    RESOURCE_NOT_FOUND = 'RESOURCE_NOT_FOUND',

    // Server Errors
    SERVER_ERROR = 'SERVER_ERROR',
    SERVICE_UNAVAILABLE = 'SERVICE_UNAVAILABLE',

    // Network Errors
    NETWORK_ERROR = 'NETWORK_ERROR',
    TIMEOUT_ERROR = 'TIMEOUT_ERROR',

    // Unknown
    UNKNOWN_ERROR = 'UNKNOWN_ERROR',
}

export interface FieldError {
    field: string;
    message: string;
}

export interface ApiError {
    code: ErrorCode;
    message: string;
    fieldErrors?: FieldError[];
    statusCode?: number;
    originalError?: unknown;
}

// =============================================================================
// ERROR NORMALIZATION
// =============================================================================

/**
 * Normalize any error into a consistent ApiError format
 */
export function normalizeError(error: unknown): ApiError {
    // If it's already an ApiError, return as-is
    if (error && typeof error === 'object' && 'code' in error && 'message' in error) {
        return error as ApiError;
    }

    // Axios error
    if (error instanceof AxiosError) {
        return normalizeAxiosError(error);
    }

    // Standard Error
    if (error instanceof Error) {
        return {
            code: ErrorCode.UNKNOWN_ERROR,
            message: error.message,
            originalError: error,
        };
    }

    // Unknown
    return {
        code: ErrorCode.UNKNOWN_ERROR,
        message: 'An unexpected error occurred',
        originalError: error,
    };
}

/**
 * Normalize Axios-specific errors
 */
function normalizeAxiosError(error: AxiosError): ApiError {
    // Network error (no response)
    if (!error.response) {
        if (error.code === 'ECONNABORTED') {
            return {
                code: ErrorCode.TIMEOUT_ERROR,
                message: 'Request timed out. Please try again.',
                originalError: error,
            };
        }
        return {
            code: ErrorCode.NETWORK_ERROR,
            message: 'Unable to connect to server. Please check your internet connection.',
            originalError: error,
        };
    }

    const { status, data } = error.response;
    const backendData = data as any;

    // Extract message from backend response
    const message = backendData?.message || backendData?.detail || getDefaultMessage(status);

    // Extract field errors (for validation)
    const fieldErrors = extractFieldErrors(backendData);

    switch (status) {
        case 400:
            return {
                code: ErrorCode.VALIDATION_ERROR,
                message,
                fieldErrors,
                statusCode: status,
                originalError: error,
            };

        case 401:
            return {
                code: backendData?.error_code === 'INVALID_CREDENTIALS'
                    ? ErrorCode.INVALID_CREDENTIALS
                    : ErrorCode.AUTHENTICATION_REQUIRED,
                message,
                statusCode: status,
                originalError: error,
            };

        case 403:
            return {
                code: ErrorCode.PERMISSION_DENIED,
                message: message || 'You do not have permission to perform this action.',
                statusCode: status,
                originalError: error,
            };

        case 404:
            return {
                code: ErrorCode.RESOURCE_NOT_FOUND,
                message: message || 'The requested resource was not found.',
                statusCode: status,
                originalError: error,
            };

        case 500:
        case 502:
        case 503:
        case 504:
            return {
                code: status === 503 ? ErrorCode.SERVICE_UNAVAILABLE : ErrorCode.SERVER_ERROR,
                message: 'Server error. Please try again later.',
                statusCode: status,
                originalError: error,
            };

        default:
            return {
                code: ErrorCode.UNKNOWN_ERROR,
                message,
                statusCode: status,
                originalError: error,
            };
    }
}

/**
 * Extract field-level validation errors from backend response
 */
function extractFieldErrors(data: any): FieldError[] | undefined {
    if (!data) return undefined;

    const errors: FieldError[] = [];

    // Handle DRF validation errors format
    if (data.errors && typeof data.errors === 'object') {
        for (const [field, messages] of Object.entries(data.errors)) {
            if (Array.isArray(messages)) {
                errors.push({ field, message: messages[0] as string });
            } else if (typeof messages === 'string') {
                errors.push({ field, message: messages });
            }
        }
    }

    // Handle simple field errors
    if (typeof data === 'object' && !data.errors) {
        for (const [field, value] of Object.entries(data)) {
            if (field !== 'success' && field !== 'message' && field !== 'error_code') {
                if (Array.isArray(value)) {
                    errors.push({ field, message: value[0] as string });
                }
            }
        }
    }

    return errors.length > 0 ? errors : undefined;
}

/**
 * Get default error message for HTTP status
 */
function getDefaultMessage(status: number): string {
    switch (status) {
        case 400: return 'Invalid request. Please check your input.';
        case 401: return 'Authentication required.';
        case 403: return 'Permission denied.';
        case 404: return 'Resource not found.';
        case 429: return 'Too many requests. Please slow down.';
        case 500: return 'Server error. Please try again later.';
        default: return 'An error occurred.';
    }
}

// =============================================================================
// ERROR UTILITIES
// =============================================================================

/**
 * Check if error is a specific type
 */
export function isAuthError(error: ApiError): boolean {
    return error.code === ErrorCode.AUTHENTICATION_REQUIRED ||
        error.code === ErrorCode.INVALID_CREDENTIALS;
}

export function isValidationError(error: ApiError): boolean {
    return error.code === ErrorCode.VALIDATION_ERROR;
}

export function isNetworkError(error: ApiError): boolean {
    return error.code === ErrorCode.NETWORK_ERROR ||
        error.code === ErrorCode.TIMEOUT_ERROR;
}

/**
 * Get field-specific error message
 */
export function getFieldError(error: ApiError, field: string): string | undefined {
    return error.fieldErrors?.find(e => e.field === field)?.message;
}

/**
 * Convert ApiError to user-friendly toast message
 */
export function toToastMessage(error: ApiError): { title: string; description: string } {
    switch (error.code) {
        case ErrorCode.NETWORK_ERROR:
            return { title: 'Connection Error', description: error.message };
        case ErrorCode.TIMEOUT_ERROR:
            return { title: 'Timeout', description: error.message };
        case ErrorCode.AUTHENTICATION_REQUIRED:
            return { title: 'Session Expired', description: 'Please log in again.' };
        case ErrorCode.PERMISSION_DENIED:
            return { title: 'Access Denied', description: error.message };
        case ErrorCode.SERVER_ERROR:
            return { title: 'Server Error', description: 'Please try again later.' };
        default:
            return { title: 'Error', description: error.message };
    }
}
