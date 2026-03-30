/**
 * MedHelp Doctor Service
 * Handles doctor-specific API calls: case list, feedback.
 */

import apiClient from '../api/client';
import { normalizeError } from '../api/errors';
import type { XRayReport, DoctorFeedback, ApiResponse, PaginatedResponse } from '../types';

// =============================================================================
// DOCTOR ENDPOINTS
// =============================================================================

const DOCTOR_ENDPOINTS = {
    CASES: '/api/reports/doctor/cases/',
    FEEDBACK: (id: number) => `/api/reports/${id}/feedback/`,
    FEEDBACK_CREATE: (id: number) => `/api/reports/${id}/feedback/create/`,
    REFER: (id: number) => `/api/reports/${id}/refer/`,
} as const;

// =============================================================================
// SERVICE METHODS
// =============================================================================

/**
 * List all cases assigned to the doctor
 */
export async function getDoctorCases(): Promise<XRayReport[]> {
    try {
        const response = await apiClient.get<ApiResponse<PaginatedResponse<XRayReport>>>(
            DOCTOR_ENDPOINTS.CASES
        );
        // Handle both paginated and non-paginated responses
        const data = response.data.data;
        if (Array.isArray(data)) {
            return data;
        }
        return (data as PaginatedResponse<XRayReport>).results || [];
    } catch (error) {
        throw normalizeError(error);
    }
}

/**
 * Get feedback for a report
 */
export async function getReportFeedback(reportId: number): Promise<DoctorFeedback[]> {
    try {
        const response = await apiClient.get<ApiResponse<DoctorFeedback[]>>(
            DOCTOR_ENDPOINTS.FEEDBACK(reportId)
        );
        return response.data.data;
    } catch (error) {
        throw normalizeError(error);
    }
}

/**
 * Create or update feedback for a report
 */
export async function submitFeedback(
    reportId: number,
    feedbackText: string
): Promise<DoctorFeedback> {
    try {
        const response = await apiClient.post<ApiResponse<DoctorFeedback>>(
            DOCTOR_ENDPOINTS.FEEDBACK_CREATE(reportId),
            { feedback_text: feedbackText }
        );
        return response.data.data;
    } catch (error) {
        throw normalizeError(error);
    }
}

/**
 * Refer a report to a doctor (patient action)
 */
export async function referToDoctor(
    reportId: number,
    doctorEmail: string
): Promise<void> {
    try {
        await apiClient.post(
            DOCTOR_ENDPOINTS.REFER(reportId),
            { doctor_email: doctorEmail }
        );
    } catch (error) {
        throw normalizeError(error);
    }
}

// =============================================================================
// EXPORT ALL
// =============================================================================

export const doctorService = {
    getDoctorCases,
    getReportFeedback,
    submitFeedback,
    referToDoctor,
};

export default doctorService;
