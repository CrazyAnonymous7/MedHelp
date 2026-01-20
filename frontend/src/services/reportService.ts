/**
 * MedHelp Report Service
 * Handles X-ray report upload, listing, and management.
 */

import apiClient, { API_BASE_URL } from '../api/client';
import { normalizeError } from '../api/errors';
import type {
    XRayReport,
    ReportStatusResponse,
    ApiResponse,
    PaginatedResponse
} from '../types';

// =============================================================================
// REPORT ENDPOINTS
// =============================================================================

const REPORT_ENDPOINTS = {
    UPLOAD: '/api/reports/upload/',
    LIST: '/api/reports/',
    DETAIL: (id: number) => `/api/reports/${id}/`,
    STATUS: (id: number) => `/api/reports/${id}/status/`,
    DOWNLOAD: (id: number) => `/api/reports/${id}/download/`,
    DELETE: (id: number) => `/api/reports/${id}/delete/`,
} as const;

// =============================================================================
// TYPES
// =============================================================================

export interface UploadProgress {
    loaded: number;
    total: number;
    percentage: number;
}

export type UploadProgressCallback = (progress: UploadProgress) => void;

// =============================================================================
// SERVICE METHODS
// =============================================================================

/**
 * Upload a new X-ray report
 */
export async function uploadReport(
    file: File,
    onProgress?: UploadProgressCallback,
    abortSignal?: AbortSignal
): Promise<XRayReport> {
    try {
        const formData = new FormData();
        formData.append('file', file);

        const response = await apiClient.post<ApiResponse<XRayReport>>(
            REPORT_ENDPOINTS.UPLOAD,
            formData,
            {
                headers: {
                    'Content-Type': 'multipart/form-data',
                },
                signal: abortSignal,
                onUploadProgress: (progressEvent) => {
                    if (onProgress && progressEvent.total) {
                        onProgress({
                            loaded: progressEvent.loaded,
                            total: progressEvent.total,
                            percentage: Math.round((progressEvent.loaded * 100) / progressEvent.total),
                        });
                    }
                },
            }
        );

        // Backend returns { success, message, data: {report fields} }
        return response.data.data;
    } catch (error) {
        throw normalizeError(error);
    }
}

/**
 * List all reports for current user
 */
export async function listReports(page: number = 1): Promise<PaginatedResponse<XRayReport>> {
    try {
        const response = await apiClient.get<ApiResponse<PaginatedResponse<XRayReport>>>(
            REPORT_ENDPOINTS.LIST,
            { params: { page } }
        );
        return response.data.data;
    } catch (error) {
        throw normalizeError(error);
    }
}

/**
 * Get report details by ID
 */
export async function getReport(id: number): Promise<XRayReport> {
    try {
        const response = await apiClient.get<ApiResponse<XRayReport>>(
            REPORT_ENDPOINTS.DETAIL(id)
        );
        return response.data.data;
    } catch (error) {
        throw normalizeError(error);
    }
}

/**
 * Get report processing status
 */
export async function getReportStatus(id: number): Promise<ReportStatusResponse> {
    try {
        const response = await apiClient.get<ApiResponse<ReportStatusResponse>>(
            REPORT_ENDPOINTS.STATUS(id)
        );
        return response.data.data;
    } catch (error) {
        throw normalizeError(error);
    }
}

/**
 * Download report as PDF
 */
export async function downloadReport(id: number): Promise<Blob> {
    try {
        const response = await apiClient.get(REPORT_ENDPOINTS.DOWNLOAD(id), {
            responseType: 'blob',
        });
        return response.data;
    } catch (error) {
        throw normalizeError(error);
    }
}

/**
 * Delete a report
 */
export async function deleteReport(id: number): Promise<void> {
    try {
        await apiClient.delete(REPORT_ENDPOINTS.DELETE(id));
    } catch (error) {
        throw normalizeError(error);
    }
}

/**
 * Poll report status until processed
 */
export async function pollReportStatus(
    id: number,
    intervalMs: number = 2000,
    maxAttempts: number = 60,
    abortSignal?: AbortSignal
): Promise<ReportStatusResponse> {
    let attempts = 0;

    while (attempts < maxAttempts) {
        if (abortSignal?.aborted) {
            throw new Error('Polling cancelled');
        }

        const status = await getReportStatus(id);

        if (status.is_processed || status.status === 'failed') {
            return status;
        }

        await new Promise((resolve) => setTimeout(resolve, intervalMs));
        attempts++;
    }

    throw new Error('Report processing timeout');
}

/**
 * Get full URL for report file
 */
export function getReportFileUrl(filePath: string): string {
    if (filePath.startsWith('http')) return filePath;
    return `${API_BASE_URL}${filePath}`;
}

// =============================================================================
// EXPORT ALL
// =============================================================================

export const reportService = {
    uploadReport,
    listReports,
    getReport,
    getReportStatus,
    downloadReport,
    deleteReport,
    pollReportStatus,
    getReportFileUrl,
};

export default reportService;
