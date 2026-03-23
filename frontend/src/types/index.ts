/**
 * MedHelp Type Definitions
 * Aligned with Django REST Framework backend responses.
 */

// =============================================================================
// USER TYPES
// =============================================================================

export interface User {
    id: number;
    email: string;
    name: string;
    is_verified: boolean;
    is_active?: boolean;
    date_joined?: string;
}

export interface UserProfile {
    id: number;
    user: User;
    notifications_enabled: boolean;
    reports_uploaded: number;
    analyses_generated: number;
    questions_asked: number;
    created_at: string;
    updated_at: string;
}

// =============================================================================
// AUTH TYPES
// =============================================================================

export interface AuthTokens {
    access: string;
    refresh: string;
}

export interface LoginRequest {
    email: string;
    password: string;
}

export interface RegisterRequest {
    email: string;
    password: string;
    password_confirm: string;
    name?: string;
}

export interface AuthResponse {
    user: User;
    tokens: AuthTokens;
}

export interface PasswordChangeRequest {
    old_password: string;
    new_password: string;
}

// =============================================================================
// REPORT TYPES
// =============================================================================

export type ReportStatus = 'pending' | 'processing' | 'completed' | 'failed';
export type FileType = 'pdf' | 'image';

export interface XRayReport {
    id: number;
    user: number;
    file: string;
    file_url: string;  // Full URL for displaying the file
    original_filename: string;
    file_type: FileType;
    file_size: number;
    ai_status: ReportStatus;
    processing_error: string;
    extracted_text: string;
    has_analysis: boolean;
    question_count: number;
    chunk_count: number;
    created_at: string;
    updated_at: string;
}

export interface ReportUploadResponse {
    report: XRayReport;
    message: string;
}

export interface ReportStatusResponse {
    id: number;
    status: ReportStatus;
    is_processed: boolean;
    has_analysis: boolean;
    error: string | null;
    updated_at: string;
}

// =============================================================================
// AI ANALYSIS TYPES
// =============================================================================

export interface AIAnalysis {
    id: number;
    report: number;
    summary: string;
    findings: string[];
    concerns: string[];
    recommendations: string[];
    disclaimer: string;
    confidence_score: number;
    created_at: string;
    updated_at: string;
}

export interface AIQuestion {
    id: number;
    report: number;
    question_text: string;
    ai_answer: string;
    citations: string[];
    is_answered: boolean;
    created_at: string;
    answered_at: string | null;
}

export interface AskQuestionRequest {
    question: string;
}

// =============================================================================
// API RESPONSE WRAPPERS
// =============================================================================

export interface ApiResponse<T> {
    success: boolean;
    message?: string;
    data: T;
    error_code?: string;
}

export interface PaginatedResponse<T> {
    count: number;
    next: string | null;
    previous: string | null;
    results: T[];
}

// =============================================================================
// CHAT / UI TYPES
// =============================================================================

export interface ChatMessage {
    id: string;
    role: 'user' | 'assistant';
    content: string;
    timestamp: Date;
    isLoading?: boolean;
}

// =============================================================================
// ROUTES
// =============================================================================

export enum AppRoute {
    LANDING = '/',
    LOGIN = '/login',
    REGISTER = '/register',
    DASHBOARD = '/dashboard',
    ANALYSIS = '/analysis',
    ANALYSIS_DETAIL = '/analysis/:id',
    PROFILE = '/profile',
    WANT_BLOOD = '/want-blood',
}

// =============================================================================
// LEGACY COMPATIBILITY (for existing components)
// =============================================================================

export enum UserRole {
    PATIENT = 'PATIENT',
    DOCTOR = 'DOCTOR',
}

export interface Report {
    id: string;
    date: string;
    imageUrl: string;
    status: 'Processing' | 'Completed' | 'Failed';
    summary?: string;
    findings?: string[];
    confidence?: number;
}
