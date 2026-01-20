/**
 * MedHelp useReport Hook
 * Handles report upload, status polling, and analysis flow.
 */

import { useState, useCallback, useRef, useEffect } from 'react';
import reportService, { UploadProgress } from '../services/reportService';
import aiService from '../services/aiService';
import { ApiError, normalizeError } from '../api/errors';
import type { XRayReport, AIAnalysis, ReportStatusResponse } from '../types';

// =============================================================================
// TYPES
// =============================================================================

export type UploadState = 'idle' | 'uploading' | 'processing' | 'analyzing' | 'complete' | 'error';

interface UseReportUploadReturn {
    // State
    state: UploadState;
    progress: UploadProgress | null;
    report: XRayReport | null;
    analysis: AIAnalysis | null;
    error: ApiError | null;

    // Actions
    upload: (file: File) => Promise<void>;
    analyze: () => Promise<void>;
    cancel: () => void;
    reset: () => void;
}

// =============================================================================
// HOOK
// =============================================================================

export function useReportUpload(): UseReportUploadReturn {
    const [state, setState] = useState<UploadState>('idle');
    const [progress, setProgress] = useState<UploadProgress | null>(null);
    const [report, setReport] = useState<XRayReport | null>(null);
    const [analysis, setAnalysis] = useState<AIAnalysis | null>(null);
    const [error, setError] = useState<ApiError | null>(null);

    const abortControllerRef = useRef<AbortController | null>(null);

    // -------------------------------------------------------------------------
    // CLEANUP
    // -------------------------------------------------------------------------

    useEffect(() => {
        return () => {
            abortControllerRef.current?.abort();
        };
    }, []);

    // -------------------------------------------------------------------------
    // UPLOAD
    // -------------------------------------------------------------------------

    const upload = useCallback(async (file: File): Promise<void> => {
        // Reset state
        setState('uploading');
        setProgress(null);
        setReport(null);
        setAnalysis(null);
        setError(null);

        // Create new abort controller
        abortControllerRef.current = new AbortController();
        const signal = abortControllerRef.current.signal;

        try {
            // Upload file
            const uploadedReport = await reportService.uploadReport(
                file,
                (prog) => setProgress(prog),
                signal
            );

            setReport(uploadedReport);

            // If not already processed, poll for completion
            if (uploadedReport.ai_status !== 'completed') {
                setState('processing');

                const status = await reportService.pollReportStatus(
                    uploadedReport.id,
                    2000,
                    60,
                    signal
                );

                if (status.status === 'failed') {
                    throw new Error(status.error || 'Report processing failed');
                }

                // Fetch updated report
                const updatedReport = await reportService.getReport(uploadedReport.id);
                setReport(updatedReport);
            }

            setState('complete');
        } catch (err) {
            if ((err as Error).name === 'AbortError' || (err as Error).message === 'Polling cancelled') {
                setState('idle');
                return;
            }

            setError(normalizeError(err));
            setState('error');
        }
    }, []);

    // -------------------------------------------------------------------------
    // ANALYZE
    // -------------------------------------------------------------------------

    const analyze = useCallback(async (): Promise<void> => {
        if (!report) {
            setError(normalizeError(new Error('No report to analyze')));
            return;
        }

        setState('analyzing');

        try {
            const result = await aiService.analyzeReport(report.id);
            setAnalysis(result);
            setState('complete');
        } catch (err) {
            setError(normalizeError(err));
            setState('error');
        }
    }, [report]);

    // -------------------------------------------------------------------------
    // CANCEL
    // -------------------------------------------------------------------------

    const cancel = useCallback(() => {
        abortControllerRef.current?.abort();
        abortControllerRef.current = null;
        setState('idle');
        setProgress(null);
    }, []);

    // -------------------------------------------------------------------------
    // RESET
    // -------------------------------------------------------------------------

    const reset = useCallback(() => {
        cancel();
        setReport(null);
        setAnalysis(null);
        setError(null);
    }, [cancel]);

    return {
        state,
        progress,
        report,
        analysis,
        error,
        upload,
        analyze,
        cancel,
        reset,
    };
}

// =============================================================================
// REPORTS LIST HOOK
// =============================================================================

interface UseReportsReturn {
    reports: XRayReport[];
    isLoading: boolean;
    error: ApiError | null;
    hasMore: boolean;
    loadMore: () => Promise<void>;
    refresh: () => Promise<void>;
    deleteReport: (id: number) => Promise<void>;
}

export function useReports(): UseReportsReturn {
    const [reports, setReports] = useState<XRayReport[]>([]);
    const [isLoading, setIsLoading] = useState(false);
    const [error, setError] = useState<ApiError | null>(null);
    const [page, setPage] = useState(1);
    const [hasMore, setHasMore] = useState(true);

    const loadReports = useCallback(async (pageNum: number, append: boolean = false) => {
        setIsLoading(true);
        setError(null);

        try {
            const response = await reportService.listReports(pageNum);

            if (append) {
                setReports(prev => [...prev, ...response.results]);
            } else {
                setReports(response.results);
            }

            setHasMore(response.next !== null);
        } catch (err) {
            setError(normalizeError(err));
        } finally {
            setIsLoading(false);
        }
    }, []);

    const loadMore = useCallback(async () => {
        if (isLoading || !hasMore) return;
        const nextPage = page + 1;
        setPage(nextPage);
        await loadReports(nextPage, true);
    }, [isLoading, hasMore, page, loadReports]);

    const refresh = useCallback(async () => {
        setPage(1);
        await loadReports(1, false);
    }, [loadReports]);

    const deleteReportHandler = useCallback(async (id: number) => {
        try {
            await reportService.deleteReport(id);
            setReports(prev => prev.filter(r => r.id !== id));
        } catch (err) {
            setError(normalizeError(err));
        }
    }, []);

    // Initial load
    useEffect(() => {
        loadReports(1);
    }, [loadReports]);

    return {
        reports,
        isLoading,
        error,
        hasMore,
        loadMore,
        refresh,
        deleteReport: deleteReportHandler,
    };
}

export default useReportUpload;
