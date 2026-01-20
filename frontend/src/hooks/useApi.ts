/**
 * MedHelp useApi Hook
 * Generic hook for API calls with loading, error, and data states.
 */

import { useState, useCallback } from 'react';
import { ApiError, normalizeError } from '../api/errors';

// =============================================================================
// TYPES
// =============================================================================

interface UseApiState<T> {
    data: T | null;
    isLoading: boolean;
    error: ApiError | null;
}

interface UseApiReturn<T, Args extends unknown[]> extends UseApiState<T> {
    execute: (...args: Args) => Promise<T | null>;
    reset: () => void;
    setData: (data: T | null) => void;
}

// =============================================================================
// HOOK
// =============================================================================

/**
 * Generic API hook for async operations
 * 
 * @example
 * const { data, isLoading, error, execute } = useApi(reportService.getReport);
 * 
 * useEffect(() => {
 *   execute(reportId);
 * }, [reportId]);
 */
export function useApi<T, Args extends unknown[]>(
    apiFunction: (...args: Args) => Promise<T>
): UseApiReturn<T, Args> {
    const [state, setState] = useState<UseApiState<T>>({
        data: null,
        isLoading: false,
        error: null,
    });

    const execute = useCallback(async (...args: Args): Promise<T | null> => {
        setState(prev => ({ ...prev, isLoading: true, error: null }));

        try {
            const result = await apiFunction(...args);
            setState({ data: result, isLoading: false, error: null });
            return result;
        } catch (error) {
            const apiError = normalizeError(error);
            setState(prev => ({ ...prev, isLoading: false, error: apiError }));
            return null;
        }
    }, [apiFunction]);

    const reset = useCallback(() => {
        setState({ data: null, isLoading: false, error: null });
    }, []);

    const setData = useCallback((data: T | null) => {
        setState(prev => ({ ...prev, data }));
    }, []);

    return {
        ...state,
        execute,
        reset,
        setData,
    };
}

export default useApi;
