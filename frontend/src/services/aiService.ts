/**
 * MedHelp AI Service
 * Handles AI analysis and Q&A API calls.
 */

import apiClient from '../api/client';
import { normalizeError } from '../api/errors';
import type {
    AIAnalysis,
    AIQuestion,
    AskQuestionRequest,
    ApiResponse
} from '../types';

// =============================================================================
// AI ENDPOINTS
// =============================================================================

const AI_ENDPOINTS = {
    ANALYZE: (reportId: number) => `/api/ai/analyze/${reportId}/`,
    ASK: (reportId: number) => `/api/ai/ask/${reportId}/`,
    GET_ANALYSIS: (reportId: number) => `/api/ai/analysis/${reportId}/`,
    GET_QUESTIONS: (reportId: number) => `/api/ai/questions/${reportId}/`,
} as const;

// =============================================================================
// SERVICE METHODS
// =============================================================================

/**
 * Generate AI analysis for a report
 */
export async function analyzeReport(reportId: number): Promise<AIAnalysis> {
    try {
        const response = await apiClient.post<ApiResponse<AIAnalysis>>(
            AI_ENDPOINTS.ANALYZE(reportId),
            {},
            { timeout: 120000 } // 2 minutes timeout for AI processing
        );
        return response.data.data;
    } catch (error) {
        throw normalizeError(error);
    }
}

/**
 * Ask a question about a report
 */
export async function askQuestion(
    reportId: number,
    question: string
): Promise<AIQuestion> {
    try {
        const response = await apiClient.post<ApiResponse<AIQuestion>>(
            AI_ENDPOINTS.ASK(reportId),
            { question } as AskQuestionRequest,
            { timeout: 120000 } // 2 minutes timeout for AI processing
        );
        return response.data.data;
    } catch (error) {
        throw normalizeError(error);
    }
}

/**
 * Get existing analysis for a report
 */
export async function getAnalysis(reportId: number): Promise<AIAnalysis> {
    try {
        const response = await apiClient.get<ApiResponse<AIAnalysis>>(
            AI_ENDPOINTS.GET_ANALYSIS(reportId)
        );
        return response.data.data;
    } catch (error) {
        throw normalizeError(error);
    }
}

/**
 * Get Q&A history for a report
 */
export async function getQuestions(reportId: number): Promise<AIQuestion[]> {
    try {
        const response = await apiClient.get<ApiResponse<AIQuestion[]>>(
            AI_ENDPOINTS.GET_QUESTIONS(reportId)
        );
        return response.data.data;
    } catch (error) {
        throw normalizeError(error);
    }
}

// =============================================================================
// EXPORT ALL
// =============================================================================

export const aiService = {
    analyzeReport,
    askQuestion,
    getAnalysis,
    getQuestions,
};

export default aiService;
