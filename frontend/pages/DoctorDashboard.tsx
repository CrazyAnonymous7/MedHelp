/**
 * MedHelp Doctor Dashboard
 * Shows assigned cases, feedback stats, and links to view patient analyses.
 * Reuses existing UI patterns from patient Dashboard.
 */

import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Card, Badge, Button } from '../components/ui/UIComponents';
import { Stethoscope, FileText, MessageSquare, Clock, CheckCircle, AlertTriangle } from 'lucide-react';
import { useAuth } from '../src/context/AuthContext';
import doctorService from '../src/services/doctorService';
import type { XRayReport } from '../src/types';

export const DoctorDashboard: React.FC = () => {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [cases, setCases] = useState<XRayReport[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    loadCases();
  }, []);

  const loadCases = async () => {
    try {
      setLoading(true);
      setError(null);
      const data = await doctorService.getDoctorCases();
      setCases(data);
    } catch (err: any) {
      setError(err.message || 'Failed to load cases');
    } finally {
      setLoading(false);
    }
  };

  const getStatusBadge = (status: string) => {
    switch (status) {
      case 'completed':
        return <Badge type="success">Completed</Badge>;
      case 'processing':
        return <Badge type="warning">Processing</Badge>;
      case 'failed':
        return <Badge type="error">Failed</Badge>;
      default:
        return <Badge type="neutral">Pending</Badge>;
    }
  };

  const completedCases = cases.filter(c => c.ai_status === 'completed').length;
  const feedbackGiven = cases.filter(c => c.has_doctor_feedback).length;

  return (
    <div className="mx-auto w-[90%] px-4 py-8 sm:px-6 lg:px-8">
      {/* Header */}
      <div className="mb-8">
        <div className="flex items-center gap-3">
          <div className="inline-flex h-12 w-12 items-center justify-center rounded-xl bg-blue-100">
            <Stethoscope className="h-6 w-6 text-blue-600" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-slate-900">
              Doctor Dashboard
            </h1>
            <p className="text-sm text-slate-500">
              Welcome, Dr. {user?.name || user?.email}
            </p>
          </div>
        </div>
      </div>

      {/* Stats */}
      <div className="mb-8 grid grid-cols-1 gap-4 sm:grid-cols-3">
        <Card>
          <div className="flex items-center gap-4">
            <div className="inline-flex h-10 w-10 items-center justify-center rounded-lg bg-[var(--mh-primary-soft)]">
              <FileText className="h-5 w-5 text-[var(--mh-primary-deep)]" />
            </div>
            <div>
              <p className="text-2xl font-bold text-slate-900">{cases.length}</p>
              <p className="text-sm text-slate-500">Assigned Cases</p>
            </div>
          </div>
        </Card>

        <Card>
          <div className="flex items-center gap-4">
            <div className="inline-flex h-10 w-10 items-center justify-center rounded-lg bg-emerald-100">
              <CheckCircle className="h-5 w-5 text-emerald-600" />
            </div>
            <div>
              <p className="text-2xl font-bold text-slate-900">{completedCases}</p>
              <p className="text-sm text-slate-500">Analysis Ready</p>
            </div>
          </div>
        </Card>

        <Card>
          <div className="flex items-center gap-4">
            <div className="inline-flex h-10 w-10 items-center justify-center rounded-lg bg-blue-100">
              <MessageSquare className="h-5 w-5 text-blue-600" />
            </div>
            <div>
              <p className="text-2xl font-bold text-slate-900">{feedbackGiven}</p>
              <p className="text-sm text-slate-500">Feedback Given</p>
            </div>
          </div>
        </Card>
      </div>

      {/* Cases List */}
      <Card title="Assigned Patient Cases">
        {loading ? (
          <div className="flex items-center justify-center py-12">
            <div className="h-8 w-8 animate-spin rounded-full border-4 border-gray-200 border-t-[var(--mh-primary)]"></div>
          </div>
        ) : error ? (
          <div className="flex flex-col items-center py-12 text-center">
            <AlertTriangle className="h-12 w-12 text-red-400 mb-3" />
            <p className="text-sm text-red-600">{error}</p>
            <Button variant="outline" className="mt-4" onClick={loadCases}>
              Retry
            </Button>
          </div>
        ) : cases.length === 0 ? (
          <div className="flex flex-col items-center py-12 text-center">
            <Stethoscope className="h-12 w-12 text-slate-300 mb-3" />
            <h3 className="text-lg font-medium text-slate-900">No Cases Assigned</h3>
            <p className="mt-1 text-sm text-slate-500">
              When patients refer their reports to you, they will appear here.
            </p>
          </div>
        ) : (
          <div className="divide-y divide-[var(--mh-border)]">
            {cases.map((report) => (
              <div
                key={report.id}
                className="flex items-center justify-between py-4 first:pt-0 last:pb-0 cursor-pointer hover:bg-slate-50 -mx-5 px-5 sm:-mx-6 sm:px-6 transition-colors"
                onClick={() => navigate(`/analysis?id=${report.id}`)}
              >
                <div className="flex items-center gap-4 min-w-0">
                  <div className="inline-flex h-10 w-10 flex-shrink-0 items-center justify-center rounded-lg bg-[var(--mh-surface-soft)]">
                    <FileText className="h-5 w-5 text-[var(--mh-primary)]" />
                  </div>
                  <div className="min-w-0">
                    <p className="truncate text-sm font-semibold text-slate-900">
                      {report.original_filename || `Report #${report.id}`}
                    </p>
                    <p className="text-xs text-slate-500">
                      Patient: {report.patient_name || report.patient_email || 'Unknown'}
                    </p>
                    <div className="mt-1 flex items-center gap-2 text-xs text-slate-400">
                      <Clock className="h-3 w-3" />
                      {new Date(report.created_at).toLocaleDateString()}
                    </div>
                  </div>
                </div>

                <div className="flex items-center gap-3">
                  {report.has_doctor_feedback && (
                    <span className="inline-flex items-center rounded-full bg-blue-100 px-2 py-0.5 text-xs font-semibold text-blue-700">
                      Reviewed
                    </span>
                  )}
                  {getStatusBadge(report.ai_status)}
                </div>
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
};

export default DoctorDashboard;
