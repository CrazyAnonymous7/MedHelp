/**
 * MedHelp Analysis Page
 * Full report upload, AI analysis, and Q&A with backend integration.
 */

import React, { useState, useRef, useEffect } from 'react';
import { useSearchParams, useNavigate } from 'react-router-dom';
import { Button, Card, Badge } from '../components/ui/UIComponents';
import {
  Upload, FileText, MessageSquare, Download, AlertTriangle,
  Send, Activity, Loader, ArrowLeft, RefreshCw, Stethoscope, CheckCircle, UserPlus
} from 'lucide-react';
import { useReportUpload } from '../src/hooks/useReport';
import { useAnalysis, useQA } from '../src/hooks/useAI';
import { useAuth } from '../src/context/AuthContext';
import reportService from '../src/services/reportService';
import doctorService from '../src/services/doctorService';
import type { XRayReport, AIAnalysis, ChatMessage, DoctorFeedback } from '../src/types';

// Helper component to format text with basic markdown (bold, lists, etc.)
const FormattedText: React.FC<{ text: string }> = ({ text }) => {
  if (!text) return null;

  // Split by newlines to handle paragraphs and lists
  const lines = text.split('\n');

  return (
    <div className="space-y-2">
      {lines.map((line, i) => {
        // Handle bullet points
        if (line.trim().startsWith('* ') || line.trim().startsWith('- ')) {
          const content = line.trim().substring(2);
          return (
            <div key={i} className="flex items-start ml-2">
              <span className="flex-shrink-0 h-1.5 w-1.5 rounded-full bg-teal-500 mt-2 mr-2"></span>
              <span className="text-gray-700">
                {parseBold(content)}
              </span>
            </div>
          );
        }

        // Handle headers (simplified)
        if (line.trim().startsWith('### ')) {
          return <h4 key={i} className="text-md font-bold text-gray-800 mt-4 mb-1">{line.trim().substring(4)}</h4>;
        }
        if (line.trim().startsWith('## ')) {
          return <h3 key={i} className="text-lg font-bold text-gray-900 mt-5 mb-2">{line.trim().substring(3)}</h3>;
        }

        // Default paragraph
        return (
          <p key={i} className="text-gray-700 leading-relaxed">
            {parseBold(line)}
          </p>
        );
      })}
    </div>
  );
};

// Helper for bold text parsing
const parseBold = (text: string) => {
  const parts = text.split(/(\*\*[^*]+\*\*)/g);
  return parts.map((part, i) => {
    if (part.startsWith('**') && part.endsWith('**')) {
      return <strong key={i} className="font-bold text-gray-900">{part.slice(2, -2)}</strong>;
    }
    return part;
  });
};

export const Analysis: React.FC = () => {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const { isDoctor } = useAuth();
  const reportIdFromUrl = searchParams.get('id');

  // Upload flow state
  const {
    state: uploadState,
    progress,
    report: uploadedReport,
    error: uploadError,
    upload,
    cancel,
    reset: resetUpload,
  } = useReportUpload();

  // Current report (either from upload or URL)
  const [currentReport, setCurrentReport] = useState<XRayReport | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [loadingReport, setLoadingReport] = useState(false);

  // AI state
  const reportId = currentReport?.id || null;

  // If we just uploaded the report, don't auto-fetch the analysis (it won't exist yet)
  // This avoids the 404 error and lets the user click "Generate Analysis" manually
  const isNewUpload = !!uploadedReport && currentReport?.id === uploadedReport.id;

  const {
    analysis,
    isLoading: analysisLoading,
    error: analysisError,
    generateAnalysis
  } = useAnalysis(reportId, { autoFetch: !isNewUpload });

  const {
    messages,
    isLoading: chatLoading,
    error: chatError,
    askQuestion,
  } = useQA(reportId);

  // UI state
  const [activeTab, setActiveTab] = useState<'report' | 'chat'>('report');
  const [inputMessage, setInputMessage] = useState('');
  const [fileError, setFileError] = useState<string | null>(null);
  const chatEndRef = useRef<HTMLDivElement>(null);

  const [downloadError, setDownloadError] = useState<string | null>(null);

  // Doctor feedback state
  const [feedbacks, setFeedbacks] = useState<DoctorFeedback[]>([]);
  const [feedbackText, setFeedbackText] = useState('');
  const [feedbackSaving, setFeedbackSaving] = useState(false);
  const [feedbackSuccess, setFeedbackSuccess] = useState(false);
  const [feedbackError, setFeedbackError] = useState<string | null>(null);
  const [feedbackLoading, setFeedbackLoading] = useState(false);

  // Referral state
  const [referEmail, setReferEmail] = useState('');
  const [referSaving, setReferSaving] = useState(false);
  const [referSuccess, setReferSuccess] = useState<string | null>(null);
  const [referError, setReferError] = useState<string | null>(null);
  const [showReferForm, setShowReferForm] = useState(false);

  // Convert ChatMessage to display format
  const displayMessages: ChatMessage[] = messages.map(m => ({
    ...m,
    role: m.role === 'assistant' ? 'assistant' : 'user',
  }));

  // Load report from URL if provided
  useEffect(() => {
    if (reportIdFromUrl) {
      setLoadingReport(true);
      reportService.getReport(parseInt(reportIdFromUrl))
        .then(report => {
          setCurrentReport(report);
          // Set preview URL from report file
          if (report.file) {
            setPreviewUrl(reportService.getReportFileUrl(report.file));
          }
        })
        .catch(err => {
          console.error('Failed to load report:', err);
        })
        .finally(() => {
          setLoadingReport(false);
        });
    }
  }, [reportIdFromUrl]);

  // Update current report when upload completes
  useEffect(() => {
    if (uploadedReport) {
      setCurrentReport(uploadedReport);
      // Also set preview URL from the report file if not already set
      if (uploadedReport.file) {
        setPreviewUrl(reportService.getReportFileUrl(uploadedReport.file));
      } else if (!previewUrl && uploadedReport.file_url) {
        setPreviewUrl(uploadedReport.file_url);
      }
    }
  }, [uploadedReport, previewUrl]);

  // Load doctor feedback when we have a report
  useEffect(() => {
    if (currentReport?.id) {
      setFeedbackLoading(true);
      doctorService.getReportFeedback(currentReport.id)
        .then(data => {
          setFeedbacks(data);
          // If doctor, pre-fill their existing feedback
          if (isDoctor && data.length > 0) {
            setFeedbackText(data[0].feedback_text);
          }
        })
        .catch(() => {
          // Silently fail - feedback is optional
        })
        .finally(() => setFeedbackLoading(false));
    }
  }, [currentReport?.id, isDoctor]);

  // Supported file types
  const SUPPORTED_TYPES = ['application/pdf', 'image/jpeg', 'image/png', 'image/jpg'];
  const SUPPORTED_EXTENSIONS = ['.pdf', '.jpg', '.jpeg', '.png'];

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setFileError(null);

    if (e.target.files && e.target.files[0]) {
      const file = e.target.files[0];

      // Validate file type
      const extension = '.' + file.name.split('.').pop()?.toLowerCase();
      const isSupported = SUPPORTED_TYPES.includes(file.type) ||
        SUPPORTED_EXTENSIONS.includes(extension);

      if (!isSupported) {
        setFileError(`File type not supported. Please upload a PDF, JPEG, or PNG file.`);
        setSelectedFile(null);
        setPreviewUrl(null);
        e.target.value = ''; // Reset input
        return;
      }

      // Validate file size (50MB max)
      const MAX_SIZE = 50 * 1024 * 1024;
      if (file.size > MAX_SIZE) {
        setFileError(`File too large. Maximum size is 50MB.`);
        setSelectedFile(null);
        setPreviewUrl(null);
        e.target.value = '';
        return;
      }

      setSelectedFile(file);
      setPreviewUrl(URL.createObjectURL(file));
    }
  };

  const handleUpload = async () => {
    if (!selectedFile) return;

    // Reset current report state before starting upload to prevent race conditions
    setCurrentReport(null);

    await upload(selectedFile);
  };

  const handleDownload = async () => {
    if (!analysis || !currentReport) return;

    try {
      // Use the service to download the PDF from the backend
      const blob = await reportService.downloadReport(currentReport.id);

      // Create a URL for the blob
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `MedHelp_Report_${currentReport.id}.pdf`; // PDF extension
      document.body.appendChild(a);
      a.click();

      // Cleanup
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);
    } catch (err) {
      console.error('Download failed:', err);
      setDownloadError('Failed to generate PDF report. Please try again.');
      // Auto-hide after 5 seconds
      setTimeout(() => setDownloadError(null), 5000);
    }
  };

  const handleSendMessage = async () => {
    if (!inputMessage.trim() || !currentReport) return;
    const question = inputMessage;
    setInputMessage('');
    await askQuestion(question);
  };

  const handleNewUpload = () => {
    resetUpload();
    setCurrentReport(null);
    setPreviewUrl(null);
    setSelectedFile(null);
    navigate('/analysis');
  };

  const handleSaveFeedback = async () => {
    if (!currentReport || !feedbackText.trim()) return;
    setFeedbackSaving(true);
    setFeedbackError(null);
    setFeedbackSuccess(false);
    try {
      const saved = await doctorService.submitFeedback(currentReport.id, feedbackText.trim());
      setFeedbacks([saved]);
      setFeedbackSuccess(true);
      setTimeout(() => setFeedbackSuccess(false), 3000);
    } catch (err: any) {
      setFeedbackError(err.message || 'Failed to save feedback');
    } finally {
      setFeedbackSaving(false);
    }
  };

  const handleReferToDoctor = async () => {
    if (!currentReport || !referEmail.trim()) return;
    setReferSaving(true);
    setReferError(null);
    setReferSuccess(null);
    try {
      await doctorService.referToDoctor(currentReport.id, referEmail.trim());
      setReferSuccess(`Report referred to ${referEmail.trim()} successfully!`);
      setReferEmail('');
      setShowReferForm(false);
      // Reload report to get updated referred_doctor
      const updated = await reportService.getReport(currentReport.id);
      setCurrentReport(updated);
    } catch (err: any) {
      // Extract field-level error (e.g. "No doctor found with this email.")
      let errorMsg = 'Failed to refer report. Make sure the email belongs to a registered doctor.';
      if (err.fieldErrors && err.fieldErrors.length > 0) {
        errorMsg = err.fieldErrors[0].message;
      } else if (err.message && err.message !== 'Invalid request. Please check your input.') {
        errorMsg = err.message;
      }
      setReferError(errorMsg);
    } finally {
      setReferSaving(false);
    }
  };

  // Scroll to bottom of chat
  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [displayMessages, activeTab]);

  // Determine current step
  const getStep = (): 'upload' | 'processing' | 'result' => {
    if (loadingReport) return 'processing';
    if (currentReport) return 'result';
    // Also check if upload state is 'complete' with an uploaded report
    if (uploadState === 'complete' && uploadedReport) return 'result';
    if (uploadState === 'uploading' || uploadState === 'processing' || uploadState === 'analyzing') return 'processing';
    return 'upload';
  };

  const step = getStep();

  const getCnnConclusionText = (report: XRayReport): string => {
    if (report.cnn_conclusion && report.cnn_conclusion.trim().length > 0) {
      return report.cnn_conclusion;
    }

    if (report.cnn_label && report.cnn_label.trim().length > 0) {
      return report.cnn_label;
    }

    if (report.cnn_status === 'disabled') {
      return 'CNN service disabled';
    }

    if (report.cnn_status === 'failed') {
      return 'CNN service unavailable';
    }

    return 'Not available';
  };

  return (
    <div className="max-w-[90%] mx-auto px-4 sm:px-6 lg:px-8 py-6 lg:py-8 lg:h-[calc(100vh-64px)]">

      {/* UPLOAD STEP */}
      {step === 'upload' && (
        <div className="mx-auto mt-8 max-w-4xl">
          <Card className="overflow-hidden p-0">
            <div className="grid grid-cols-1 lg:grid-cols-5">
              <div className="border-b border-[var(--mh-border)] bg-[var(--mh-surface-soft)] p-6 lg:col-span-2 lg:border-b-0 lg:border-r">
                <div className="inline-flex h-12 w-12 items-center justify-center rounded-xl bg-[var(--mh-primary-soft)]">
                  <Upload className="h-6 w-6 text-[var(--mh-primary-deep)]" />
                </div>
                <h2 className="mt-4 text-2xl font-bold text-slate-900">Upload Lung X-Ray</h2>
                <p className="mt-2 text-sm text-slate-600">
                  Upload a report to start AI-based findings, recommendations, and guided Q&A.
                </p>

                <div className="mt-6 space-y-3 text-sm text-slate-700">
                  <p className="flex items-start gap-2">
                    <span className="mt-1 h-1.5 w-1.5 rounded-full bg-[var(--mh-primary)]"></span>
                    Supported formats: PDF, JPEG, PNG
                  </p>
                  <p className="flex items-start gap-2">
                    <span className="mt-1 h-1.5 w-1.5 rounded-full bg-[var(--mh-primary)]"></span>
                    Maximum file size: 50MB
                  </p>
                  <p className="flex items-start gap-2">
                    <span className="mt-1 h-1.5 w-1.5 rounded-full bg-[var(--mh-primary)]"></span>
                    File validation runs before upload starts
                  </p>
                </div>
              </div>

              <div className="p-6 sm:p-8 lg:col-span-3">
                <input
                  type="file"
                  id="file-upload"
                  className="hidden"
                  accept=".pdf,.jpg,.jpeg,.png"
                  onChange={handleFileChange}
                />

                <label
                  htmlFor="file-upload"
                  className="flex cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed border-[var(--mh-border)] bg-white px-6 py-10 text-center transition-colors hover:border-[var(--mh-primary)] hover:bg-[var(--mh-surface-soft)]"
                >
                  <div className="inline-flex h-14 w-14 items-center justify-center rounded-full bg-[var(--mh-primary-soft)]">
                    <Upload className="h-7 w-7 text-[var(--mh-primary-deep)]" />
                  </div>
                  <h3 className="mt-4 text-lg font-semibold text-slate-900">Drag and drop is optional</h3>
                  <p className="mt-1 text-sm text-slate-600">Click below to browse and select your X-ray report file.</p>
                  <span className="mt-4 inline-flex rounded-lg border border-[var(--mh-border)] bg-white px-4 py-2 text-sm font-medium text-slate-700">
                    Choose File
                  </span>
                </label>

                {selectedFile && (
                  <div className="mt-5 rounded-xl border border-[var(--mh-border)] bg-[var(--mh-surface-soft)] p-4 text-left">
                    <div className="flex items-center gap-3">
                      <div className="inline-flex h-10 w-10 items-center justify-center rounded-lg bg-white">
                        <FileText className="h-5 w-5 text-[var(--mh-primary)]" />
                      </div>
                      <div className="min-w-0 flex-1">
                        <p className="truncate text-sm font-semibold text-slate-900">{selectedFile.name}</p>
                        <p className="max-w-sm text-center text-xs text-slate-500">{(selectedFile.size / 1024 / 1024).toFixed(2)} MB</p>
                      </div>
                    </div>
                  </div>
                )}

                {fileError && (
                  <div className="mt-4 flex items-start rounded-xl border border-red-200 bg-red-50 p-4 text-left">
                    <AlertTriangle className="mr-3 mt-0.5 h-5 w-5 flex-shrink-0 text-red-500" />
                    <div className="flex-1">
                      <p className="text-sm font-medium text-red-800">Invalid File</p>
                      <p className="text-sm text-red-700">{fileError}</p>
                    </div>
                    <button
                      onClick={() => setFileError(null)}
                      className="ml-2 text-red-500 transition-colors hover:text-red-700"
                      aria-label="Dismiss file error"
                    >
                      ×
                    </button>
                  </div>
                )}

                {uploadError && (
                  <div className="mt-4 rounded-xl border border-red-200 bg-red-50 p-4 text-left">
                    <p className="text-sm text-red-700">{uploadError.message}</p>
                  </div>
                )}

                <div className="mt-6 flex flex-col items-center gap-2">
                  <Button onClick={handleUpload} disabled={!selectedFile} className="w-full py-3 text-base sm:w-auto sm:min-w-44">
                    Start Analysis
                  </Button>
                  <p className="max-w-sm text-center text-xs text-slate-500">
                    By uploading, you agree to our Terms of Service.
                  </p>
                </div>
              </div>
            </div>
          </Card>
        </div>
      )}

      {/* PROCESSING STEP */}
      {step === 'processing' && (
        <div className="flex flex-col items-center justify-center h-full">
          <div className="relative h-32 w-32">
            <div className="absolute inset-0 border-4 border-gray-200 rounded-full"></div>
            <div className="absolute inset-0 border-4 border-teal-500 rounded-full border-t-transparent animate-spin"></div>
            <Activity className="absolute inset-0 m-auto h-12 w-12 text-teal-600 animate-pulse" />
          </div>

          <h2 className="mt-8 text-xl font-semibold text-gray-900">
            {uploadState === 'uploading' ? 'Uploading...' : 'Processing Report...'}
          </h2>

          {progress && (
            <div className="mt-4 w-64">
              <div className="bg-gray-200 rounded-full h-2">
                <div
                  className="bg-teal-500 h-2 rounded-full transition-all"
                  style={{ width: `${progress.percentage}%` }}
                />
              </div>
              <p className="text-sm text-gray-500 mt-2 text-center">{progress.percentage}%</p>
            </div>
          )}

          <p className="text-gray-500 mt-2">
            {uploadState === 'uploading'
              ? 'Uploading your file...'
              : 'Extracting text and preparing for analysis...'}
          </p>

          <button
            onClick={cancel}
            className="mt-4 text-sm text-gray-500 hover:text-gray-700"
          >
            Cancel
          </button>
        </div>
      )}

      {/* RESULT STEP */}
      {step === 'result' && currentReport && (
        <div className="flex flex-col lg:flex-row gap-6 lg:h-full">

          {/* Left Column: Image/File Viewer */}
          <div className="lg:w-1/2 flex flex-col lg:overflow-y-auto">
            <div className="flex items-center mb-4">
              <button
                onClick={handleNewUpload}
                className="flex items-center text-gray-600 hover:text-gray-900"
              >
                <ArrowLeft className="h-4 w-4 mr-2" />
                New Upload
              </button>
            </div>

            <Card className="flex-grow min-h-[300px] lg:min-h-0 bg-gray-900 flex items-center justify-center overflow-hidden relative">
              {currentReport.file_type === 'image' ? (
                <img
                  src={previewUrl || currentReport.file_url}
                  alt="X-ray Analysis"
                  className="max-h-full max-w-full object-contain"
                  onError={(e) => {
                    // If image fails to load, show fallback
                    (e.target as HTMLImageElement).style.display = 'none';
                  }}
                />
              ) : (
                <div className="text-center p-8">
                  <FileText className="h-16 w-16 text-gray-400 mx-auto mb-4" />
                  <p className="text-gray-300">{currentReport.original_filename}</p>
                  <p className="text-gray-500 text-sm mt-2">
                    {currentReport.file_type?.toUpperCase() || 'PDF'} Document
                  </p>
                </div>
              )}
              <div className="absolute top-4 left-4">
                <Badge type={currentReport.ai_status === 'completed' ? 'success' : 'warning'}>
                  {currentReport.ai_status === 'completed' ? 'Ready' : currentReport.ai_status}
                </Badge>
              </div>
            </Card>

            <div className="mt-4 flex flex-col gap-3 bg-white p-4 rounded-lg shadow-sm">
              {/* Analysis Error Display */}
              {analysisError && (
                <div className="flex items-start gap-3 p-3 bg-red-50 border border-red-200 rounded-lg">
                  <AlertTriangle className="h-5 w-5 text-red-500 flex-shrink-0 mt-0.5" />
                  <div className="flex-1">
                    <p className="text-sm font-medium text-red-800">
                      {analysisError.statusCode === 429 ? 'Rate Limit Reached' : 'Analysis Failed'}
                    </p>
                    <p className="text-sm text-red-700">{analysisError.message}</p>
                    {analysisError.statusCode === 429 && (
                      <p className="text-xs text-red-600 mt-1">
                        💡 Tip: Wait 60 seconds before retrying.
                      </p>
                    )}
                  </div>
                </div>
              )}

              {/* Download Error Display */}
              {downloadError && (
                <div className="flex items-start gap-3 p-3 bg-red-50 border border-red-200 rounded-lg animate-fade-in">
                  <AlertTriangle className="h-5 w-5 text-red-500 flex-shrink-0 mt-0.5" />
                  <div className="flex-1">
                    <p className="text-sm font-medium text-red-800">Download Failed</p>
                    <p className="text-sm text-red-700">{downloadError}</p>
                  </div>
                  <button
                    onClick={() => setDownloadError(null)}
                    className="text-red-500 hover:text-red-700 ml-2"
                  >
                    ×
                  </button>
                </div>
              )}

              <div className="flex justify-between items-center">
                <div>
                  <p className="text-sm text-gray-500">Analysis Status</p>
                  <p className={`text-lg font-semibold ${analysisError ? 'text-red-600' : analysis ? 'text-teal-600' : 'text-gray-600'}`}>
                    {analysisError ? 'Error' : analysis ? 'Complete' : 'Pending'}
                  </p>
                </div>
                <div className="flex gap-2">
                  {!analysis && (
                    <Button
                      variant="secondary"
                      onClick={generateAnalysis}
                      disabled={analysisLoading}
                    >
                      {analysisLoading ? (
                        <Loader className="h-4 w-4 mr-2 animate-spin" />
                      ) : (
                        <RefreshCw className="h-4 w-4 mr-2" />
                      )}
                      {analysisError ? 'Retry Analysis' : 'Generate Analysis'}
                    </Button>
                  )}
                  <Button variant="outline" onClick={handleDownload} disabled={!analysis}>
                    <Download className="h-4 w-4 mr-2" /> Download Report
                  </Button>
                </div>
              </div>
            </div>

            {/* Doctor Feedback Section */}
            {(feedbacks.length > 0 || isDoctor) && (
              <div className="mt-4 bg-white p-4 rounded-lg shadow-sm">
                <h3 className="flex items-center text-sm font-semibold text-slate-700 mb-3">
                  <Stethoscope className="mr-1.5 h-4 w-4 text-blue-600" />
                  Doctor Feedback
                </h3>

                {feedbackLoading ? (
                  <div className="flex items-center justify-center py-4">
                    <Loader className="h-5 w-5 animate-spin text-slate-400" />
                  </div>
                ) : isDoctor ? (
                  /* Doctor's editable view */
                  <div className="space-y-3">
                    <textarea
                      className="w-full rounded-xl border border-[var(--mh-border)] bg-white px-3 py-2.5 text-sm text-slate-900 placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-100 focus:border-blue-400 transition-colors"
                      rows={4}
                      placeholder="Write your medical feedback for this report..."
                      value={feedbackText}
                      onChange={(e) => setFeedbackText(e.target.value)}
                    />
                    {feedbackError && (
                      <p className="text-sm text-red-600">{feedbackError}</p>
                    )}
                    {feedbackSuccess && (
                      <p className="flex items-center text-sm text-emerald-600">
                        <CheckCircle className="mr-1 h-4 w-4" /> Feedback saved successfully.
                      </p>
                    )}
                    <div className="flex justify-end">
                      <Button
                        onClick={handleSaveFeedback}
                        disabled={feedbackSaving || !feedbackText.trim()}
                        className="text-sm"
                      >
                        {feedbackSaving ? (
                          <><Loader className="h-4 w-4 animate-spin mr-1" /> Saving...</>
                        ) : (
                          <>{feedbacks.length > 0 ? 'Update Feedback' : 'Submit Feedback'}</>
                        )}
                      </Button>
                    </div>
                  </div>
                ) : (
                  /* Patient's read-only view */
                  feedbacks.length > 0 ? (
                    <div className="space-y-3">
                      {feedbacks.map((fb) => (
                        <div key={fb.id} className="rounded-xl border border-blue-100 bg-blue-50 p-4">
                          <div className="flex items-center justify-between mb-2">
                            <p className="text-sm font-semibold text-blue-800">
                              Dr. {fb.doctor_name || fb.doctor_email}
                            </p>
                            <p className="text-xs text-blue-600">
                              {new Date(fb.updated_at).toLocaleDateString()}
                            </p>
                          </div>
                          <p className="text-sm text-slate-700 whitespace-pre-wrap">{fb.feedback_text}</p>
                        </div>
                      ))}
                    </div>
                  ) : null
                )}
              </div>
            )}

            {/* Refer to Doctor Section — Patient Only */}
            {!isDoctor && currentReport && (
              <div className="mt-4 bg-white p-4 rounded-lg shadow-sm">
                <div className="flex items-center justify-between mb-3">
                  <h3 className="flex items-center text-sm font-semibold text-slate-700">
                    <UserPlus className="mr-1.5 h-4 w-4 text-[var(--mh-primary)]" />
                    Refer to Doctor
                  </h3>
                  {currentReport.referred_doctor_info && (
                    <span className="inline-flex items-center rounded-full bg-emerald-100 px-2.5 py-0.5 text-xs font-semibold text-emerald-700">
                      Referred to Dr. {currentReport.referred_doctor_info.name || currentReport.referred_doctor_info.email}
                    </span>
                  )}
                </div>

                {referSuccess && (
                  <div className="mb-3 rounded-lg border border-emerald-200 bg-emerald-50 p-3">
                    <p className="flex items-center text-sm text-emerald-700">
                      <CheckCircle className="mr-1.5 h-4 w-4" /> {referSuccess}
                    </p>
                  </div>
                )}

                {!showReferForm ? (
                  <Button
                    variant="outline"
                    onClick={() => setShowReferForm(true)}
                    className="text-sm"
                  >
                    <UserPlus className="h-4 w-4 mr-1.5" />
                    {currentReport.referred_doctor_info ? 'Change Doctor' : 'Refer to a Doctor'}
                  </Button>
                ) : (
                  <div className="space-y-3">
                    <p className="text-xs text-slate-500">
                      Enter the registered email of your doctor to share this report with them.
                    </p>
                    <div className="flex gap-2">
                      <input
                        type="email"
                        placeholder="doctor@example.com"
                        value={referEmail}
                        onChange={(e) => setReferEmail(e.target.value)}
                        className="flex-1 rounded-xl border border-[var(--mh-border)] bg-white px-3 py-2 text-sm text-slate-900 placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-[var(--mh-primary-soft)] focus:border-[var(--mh-primary)] transition-colors"
                      />
                      <Button
                        onClick={handleReferToDoctor}
                        disabled={referSaving || !referEmail.trim()}
                        className="text-sm"
                      >
                        {referSaving ? (
                          <><Loader className="h-4 w-4 animate-spin mr-1" /> Sending...</>
                        ) : (
                          'Refer'
                        )}
                      </Button>
                      <Button
                        variant="outline"
                        onClick={() => { setShowReferForm(false); setReferError(null); }}
                        className="text-sm"
                      >
                        Cancel
                      </Button>
                    </div>
                    {referError && (
                      <p className="text-sm text-red-600">{referError}</p>
                    )}
                  </div>
                )}
              </div>
            )}
          </div>

          {/* Right Column: Findings & Chat */}
          <div className="lg:w-1/2 flex flex-col h-full min-h-[600px] lg:min-h-0">
            <div className="bg-white rounded-t-lg shadow-sm border-b border-gray-200 flex">
              <button
                onClick={() => setActiveTab('report')}
                className={`flex-1 py-4 text-center text-sm font-medium ${activeTab === 'report'
                  ? 'text-teal-600 border-b-2 border-teal-600'
                  : 'text-gray-500 hover:text-gray-700'
                  }`}
              >
                <div className="flex items-center justify-center">
                  <FileText className="w-4 h-4 mr-2" /> Findings
                </div>
              </button>
              <button
                onClick={() => setActiveTab('chat')}
                className={`flex-1 py-4 text-center text-sm font-medium ${activeTab === 'chat'
                  ? 'text-teal-600 border-b-2 border-teal-600'
                  : 'text-gray-500 hover:text-gray-700'
                  }`}
              >
                <div className="flex items-center justify-center">
                  <MessageSquare className="w-4 h-4 mr-2" /> Ask AI
                </div>
              </button>
            </div>

            <div className="flex-grow overflow-hidden flex flex-col min-h-0 bg-white shadow-sm border border-t-0 border-gray-200 rounded-b-lg relative">

              {/* TAB: REPORT */}
              {activeTab === 'report' && (
                <div className="p-6 overflow-y-auto h-full">
                  {currentReport.file_type === 'image' && (
                    <div className="mb-5 rounded-lg border border-slate-200 bg-slate-50 p-3">
                      <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">CNN Conclusion</p>
                      <p className="mt-1 text-sm text-slate-800">{getCnnConclusionText(currentReport)}</p>
                    </div>
                  )}

                  {analysisLoading ? (
                    <div className="flex items-center justify-center h-full">
                      <Loader className="h-8 w-8 animate-spin text-teal-600" />
                    </div>
                  ) : analysis ? (
                    <>
                      <div className="mb-6">
                        <h3 className="text-lg font-bold text-gray-900 mb-2">Summary</h3>
                        <FormattedText text={analysis.summary || ''} />
                      </div>

                      <div className="mb-6">
                        <h3 className="text-lg font-bold text-gray-900 mb-2">Key Findings</h3>
                        <div className="space-y-2">
                          {analysis.findings?.map((finding, idx) => (
                            <div key={idx} className="flex items-start">
                              <span className="flex-shrink-0 h-1.5 w-1.5 rounded-full bg-teal-500 mt-2 mr-2"></span>
                              <div className="text-gray-700 flex-1">
                                <FormattedText text={finding} />
                              </div>
                            </div>
                          ))}
                        </div>
                      </div>

                      {analysis.concerns && analysis.concerns.length > 0 && (
                        <div className="mb-6">
                          <h3 className="text-lg font-bold text-gray-900 mb-2">Areas of Concern</h3>
                          <div className="space-y-2">
                            {analysis.concerns.map((concern, idx) => (
                              <div key={idx} className="flex items-start">
                                <span className="flex-shrink-0 h-1.5 w-1.5 rounded-full bg-yellow-500 mt-2 mr-2"></span>
                                <div className="text-gray-700 flex-1">
                                  <FormattedText text={concern} />
                                </div>
                              </div>
                            ))}
                          </div>
                        </div>
                      )}

                      {analysis.recommendations && analysis.recommendations.length > 0 && (
                        <div className="mb-6">
                          <h3 className="text-lg font-bold text-gray-900 mb-2">Recommendations</h3>
                          <div className="space-y-2">
                            {analysis.recommendations.map((rec, idx) => (
                              <div key={idx} className="flex items-start">
                                <span className="flex-shrink-0 h-1.5 w-1.5 rounded-full bg-blue-500 mt-2 mr-2"></span>
                                <div className="text-gray-700 flex-1">
                                  <FormattedText text={rec} />
                                </div>
                              </div>
                            ))}
                          </div>
                        </div>
                      )}

                      <div className="mb-4">
                        <p className="text-sm text-gray-500">
                          Confidence Score: <span className="font-semibold text-teal-600">
                            {((analysis.confidence_score || 0) * 100).toFixed(0)}%
                          </span>
                        </p>
                      </div>

                      <div className="mt-8 p-4 bg-yellow-50 rounded-md border border-yellow-101">
                        <div className="flex">
                          <AlertTriangle className="h-5 w-5 text-yellow-600 mr-2 flex-shrink-0" />
                          <div className="text-sm text-yellow-700">
                            <strong>Disclaimer:</strong> {analysis.disclaimer}
                          </div>
                        </div>
                      </div>
                    </>
                  ) : (
                    <div className="flex flex-col items-center justify-center h-full text-center">
                      <FileText className="h-12 w-12 text-gray-300 mb-4" />
                      <h3 className="text-lg font-medium text-gray-900 mb-2">No Analysis Yet</h3>
                      <p className="text-gray-500 mb-4">
                        Click "Generate Analysis" to have AI analyze this report.
                      </p>
                      <Button onClick={generateAnalysis} disabled={analysisLoading}>
                        Generate Analysis
                      </Button>
                    </div>
                  )}
                </div>
              )}

              {/* TAB: CHAT */}
              {activeTab === 'chat' && (
                <div className="flex flex-col h-full">
                  {/* Chat Messages Area - flex-grow with proper scrolling */}
                  <div className="flex-1 overflow-y-auto p-4 space-y-4 bg-gradient-to-b from-gray-50 to-white min-h-0">
                    {/* Empty State */}
                    {displayMessages.length === 0 && (
                      <div className="flex flex-col items-center justify-center h-full text-center">
                        <div className="w-16 h-16 bg-teal-100 rounded-full flex items-center justify-center mb-4">
                          <MessageSquare className="h-8 w-8 text-teal-600" />
                        </div>
                        <h3 className="text-lg font-semibold text-gray-900 mb-2">Ask About Your X-Ray</h3>
                        <p className="text-gray-500 text-sm max-w-xs mb-6">
                          Get detailed answers about your lung X-ray findings, concerns, or recommendations.
                        </p>

                        {/* Suggested Questions */}
                        <div className="space-y-2 w-full max-w-sm">
                          <p className="text-xs text-gray-400 uppercase tracking-wide mb-2">Suggested Questions</p>
                          {[
                            "What does this X-ray show about my lung health?",
                            "Are there any signs of concern I should know about?",
                            "What should I discuss with my doctor?"
                          ].map((q, idx) => (
                            <button
                              key={idx}
                              onClick={() => {
                                setInputMessage(q);
                              }}
                              className="w-full text-left px-4 py-3 bg-white border border-gray-200 rounded-lg text-sm text-gray-700 hover:border-teal-300 hover:bg-teal-50/50 transition-all duration-200 shadow-sm"
                            >
                              {q}
                            </button>
                          ))}
                        </div>
                      </div>
                    )}

                    {/* Messages */}
                    {displayMessages.length > 0 && (
                      <div className="space-y-4">
                        {displayMessages.map((msg) => (
                          <div
                            key={msg.id}
                            className={`flex items-end gap-2 ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
                          >
                            {/* AI Avatar */}
                            {msg.role === 'assistant' && (
                              <div className="flex-shrink-0 w-8 h-8 bg-gradient-to-br from-teal-500 to-teal-600 rounded-full flex items-center justify-center shadow-sm">
                                <Activity className="w-4 h-4 text-white" />
                              </div>
                            )}

                            <div
                              className={`max-w-[75%] rounded-2xl px-4 py-3 ${msg.role === 'user'
                                ? 'bg-gradient-to-r from-teal-600 to-teal-500 text-white rounded-br-md shadow-md'
                                : 'bg-white text-gray-800 border border-gray-100 rounded-bl-md shadow-sm'
                                }`}
                            >
                              {msg.isLoading ? (
                                <div className="flex items-center gap-1.5 py-1">
                                  <div className="w-2 h-2 bg-teal-400 rounded-full animate-bounce"></div>
                                  <div className="w-2 h-2 bg-teal-400 rounded-full animate-bounce" style={{ animationDelay: '0.15s' }}></div>
                                  <div className="w-2 h-2 bg-teal-400 rounded-full animate-bounce" style={{ animationDelay: '0.3s' }}></div>
                                </div>
                              ) : msg.role === 'user' ? (
                                <p className="text-sm leading-relaxed text-white">
                                  {msg.content}
                                </p>
                              ) : (
                                <div className="text-sm leading-relaxed">
                                  <FormattedText text={msg.content} />
                                </div>
                              )}
                            </div>

                            {/* User Avatar */}
                            {msg.role === 'user' && (
                              <div className="flex-shrink-0 w-8 h-8 bg-gradient-to-br from-gray-600 to-gray-700 rounded-full flex items-center justify-center shadow-sm">
                                <span className="text-white text-xs font-medium">You</span>
                              </div>
                            )}
                          </div>
                        ))}
                        <div ref={chatEndRef} />
                      </div>
                    )}
                  </div>

                  {/* Input Area - Fixed at bottom */}
                  <div className="flex-shrink-0 p-4 border-t border-gray-100 bg-white">
                    {chatError && (
                      <div className="flex items-center gap-2 text-sm text-red-600 mb-3 bg-red-50 px-3 py-2 rounded-lg">
                        <AlertTriangle className="w-4 h-4" />
                        {chatError.message}
                      </div>
                    )}
                    <div className="flex items-end gap-3">
                      <div className="flex-1 relative">
                        <input
                          type="text"
                          className="w-full border border-gray-200 rounded-xl px-4 py-3 pr-12 focus:ring-2 focus:ring-teal-500/20 focus:border-teal-400 outline-none transition-all duration-200 bg-gray-50/50 placeholder-gray-400"
                          placeholder="Ask anything about your X-ray..."
                          value={inputMessage}
                          onChange={(e) => setInputMessage(e.target.value)}
                          onKeyPress={(e) => e.key === 'Enter' && !e.shiftKey && handleSendMessage()}
                          disabled={chatLoading}
                        />
                      </div>
                      <button
                        onClick={handleSendMessage}
                        disabled={!inputMessage.trim() || chatLoading}
                        className={`flex-shrink-0 w-12 h-12 rounded-xl flex items-center justify-center transition-all duration-200 ${inputMessage.trim() && !chatLoading
                          ? 'bg-gradient-to-r from-teal-600 to-teal-500 text-white shadow-lg shadow-teal-500/30 hover:shadow-xl hover:shadow-teal-500/40 hover:scale-105'
                          : 'bg-gray-100 text-gray-400 cursor-not-allowed'
                          }`}
                      >
                        <Send className={`w-5 h-5 ${chatLoading ? 'animate-pulse' : ''}`} />
                      </button>
                    </div>
                    <p className="text-xs text-gray-400 mt-2 text-center">
                      AI responses are for informational purposes only. Always consult your healthcare provider.
                    </p>
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default Analysis;
