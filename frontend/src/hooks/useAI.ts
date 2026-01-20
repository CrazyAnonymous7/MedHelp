/**
 * MedHelp useAI Hook
 * Handles AI analysis and Q&A with optimistic updates.
 */

import { useState, useCallback, useEffect } from 'react';
import aiService from '../services/aiService';
import { ApiError, normalizeError } from '../api/errors';
import type { AIAnalysis, AIQuestion, ChatMessage } from '../types';

// =============================================================================
// ANALYSIS HOOK
// =============================================================================

interface UseAnalysisReturn {
    analysis: AIAnalysis | null;
    isLoading: boolean;
    error: ApiError | null;
    fetchAnalysis: () => Promise<void>;
    generateAnalysis: () => Promise<void>;
}

export function useAnalysis(reportId: number | null, options: { autoFetch?: boolean } = {}): UseAnalysisReturn {
    const { autoFetch = true } = options;
    const [analysis, setAnalysis] = useState<AIAnalysis | null>(null);
    const [isLoading, setIsLoading] = useState(false);
    const [error, setError] = useState<ApiError | null>(null);

    const fetchAnalysis = useCallback(async () => {
        if (!reportId) return;

        setIsLoading(true);
        setError(null);

        try {
            const result = await aiService.getAnalysis(reportId);
            setAnalysis(result);
        } catch (err) {
            // Error is already normalized by service
            const apiError = err as ApiError;
            // 404 means no analysis yet - not an error
            if (apiError.statusCode !== 404) {
                setError(apiError);
            }
        } finally {
            setIsLoading(false);
        }
    }, [reportId]);

    const generateAnalysis = useCallback(async () => {
        if (!reportId) return;

        setIsLoading(true);
        setError(null);

        try {
            const result = await aiService.analyzeReport(reportId);
            setAnalysis(result);
        } catch (err) {
            setError(err as ApiError);
        } finally {
            setIsLoading(false);
        }
    }, [reportId]);

    // Fetch existing analysis on mount or when reportId changes
    useEffect(() => {
        // Reset state when report ID changes to prevent showing stale data
        setAnalysis(null);
        setError(null);

        if (reportId && autoFetch) {
            fetchAnalysis();
        }
    }, [reportId, fetchAnalysis, autoFetch]);

    return {
        analysis,
        isLoading,
        error,
        fetchAnalysis,
        generateAnalysis,
    };
}

// =============================================================================
// Q&A HOOK
// =============================================================================

interface UseQAReturn {
    messages: ChatMessage[];
    isLoading: boolean;
    error: ApiError | null;
    askQuestion: (question: string) => Promise<void>;
    clearMessages: () => void;
}

export function useQA(reportId: number | null): UseQAReturn {
    const [messages, setMessages] = useState<ChatMessage[]>([]);
    const [isLoading, setIsLoading] = useState(false);
    const [error, setError] = useState<ApiError | null>(null);

    // Load existing Q&A history
    useEffect(() => {
        // Reset messages when report ID changes
        setMessages([]);
        setError(null);

        if (!reportId) return;

        const loadHistory = async () => {
            try {
                const questions = await aiService.getQuestions(reportId);

                // Convert to chat messages
                const chatMessages: ChatMessage[] = [];
                questions.forEach((q, index) => {
                    chatMessages.push({
                        id: `q-${q.id}`,
                        role: 'user',
                        content: q.question_text,
                        timestamp: new Date(q.created_at),
                    });

                    if (q.is_answered) {
                        chatMessages.push({
                            id: `a-${q.id}`,
                            role: 'assistant',
                            content: q.ai_answer,
                            timestamp: new Date(q.answered_at || q.created_at),
                        });
                    }
                });

                setMessages(chatMessages);
            } catch (err) {
                // Ignore errors loading history
                console.warn('Failed to load Q&A history:', err);
            }
        };

        loadHistory();
    }, [reportId]);

    const askQuestion = useCallback(async (question: string) => {
        if (!reportId || !question.trim()) return;

        // Optimistic update - add user message immediately
        const userMessageId = `temp-${Date.now()}`;
        const userMessage: ChatMessage = {
            id: userMessageId,
            role: 'user',
            content: question,
            timestamp: new Date(),
        };

        // Add loading message for AI response
        const loadingMessageId = `loading-${Date.now()}`;
        const loadingMessage: ChatMessage = {
            id: loadingMessageId,
            role: 'assistant',
            content: '',
            timestamp: new Date(),
            isLoading: true,
        };

        setMessages(prev => [...prev, userMessage, loadingMessage]);
        setIsLoading(true);
        setError(null);

        try {
            const response = await aiService.askQuestion(reportId, question);

            // Replace loading message with actual response
            setMessages(prev => prev.map(msg =>
                msg.id === loadingMessageId
                    ? {
                        id: `a-${response.id}`,
                        role: 'assistant' as const,
                        content: response.ai_answer,
                        timestamp: new Date(response.answered_at || response.created_at),
                        isLoading: false,
                    }
                    : msg
            ));
        } catch (err) {
            // Remove loading message on error
            setMessages(prev => prev.filter(msg => msg.id !== loadingMessageId));
            setError(normalizeError(err));
        } finally {
            setIsLoading(false);
        }
    }, [reportId]);

    const clearMessages = useCallback(() => {
        setMessages([]);
        setError(null);
    }, []);

    return {
        messages,
        isLoading,
        error,
        askQuestion,
        clearMessages,
    };
}
