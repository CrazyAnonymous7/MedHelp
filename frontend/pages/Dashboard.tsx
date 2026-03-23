/**
 * MedHelp Dashboard Page
 * Displays user's reports with real backend data.
 */

import React from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../src/context/AuthContext';
import { useReports } from '../src/hooks/useReport';
import { Card, Button, Badge } from '../components/ui/UIComponents';
import { AppRoute } from '../src/types';
import {
  Plus,
  FileText,
  Calendar,
  AlertCircle,
  Trash2,
  Download,
  Loader,
  CheckCircle2,
  Clock3,
  Activity,
  User,
  RefreshCw,
} from 'lucide-react';
import reportService from '../src/services/reportService';

export const Dashboard: React.FC = () => {
  const { user } = useAuth();
  const { reports, isLoading, error, hasMore, loadMore, refresh, deleteReport } = useReports();
  const navigate = useNavigate();

  const handleDelete = async (id: number, e: React.MouseEvent) => {
    e.preventDefault();
    e.stopPropagation();

    if (window.confirm('Are you sure you want to delete this report?')) {
      await deleteReport(id);
    }
  };

  const handleDownload = async (id: number, filename: string, e: React.MouseEvent) => {
    e.preventDefault();
    e.stopPropagation();

    try {
      const blob = await reportService.downloadReport(id);
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${filename}-report.pdf`;
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);
    } catch (err) {
      console.error('Download failed:', err);
    }
  };

  const getStatusBadge = (status: string) => {
    const statusMap: Record<string, 'success' | 'warning' | 'error'> = {
      completed: 'success',
      processing: 'warning',
      pending: 'warning',
      failed: 'error',
    };
    return statusMap[status] || 'warning';
  };

  const formatDate = (dateStr: string) => {
    return new Date(dateStr).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
    });
  };

  const completedCount = reports.filter((report) => report.ai_status === 'completed').length;
  const processingCount = reports.filter((report) => report.ai_status === 'processing' || report.ai_status === 'pending').length;

  const stats = [
    {
      label: 'Total Reports',
      value: reports.length,
      detail: 'Uploaded reports in your account',
      icon: FileText,
    },
    {
      label: 'Completed Analyses',
      value: completedCount,
      detail: 'Ready for review and download',
      icon: CheckCircle2,
    },
    {
      label: 'In Progress',
      value: processingCount,
      detail: 'Currently processing or pending',
      icon: Clock3,
    },
    {
      label: 'Last Scan',
      value: reports.length > 0 ? formatDate(reports[0].created_at) : 'N/A',
      detail: user?.is_verified ? 'Verified account' : 'Account active',
      icon: Activity,
    },
  ];

  return (
    <div className="mx-auto w-full max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
      <section className="rounded-2xl border border-[var(--mh-border)] bg-white p-6 shadow-sm sm:p-8">
        <div className="flex flex-col gap-5 lg:flex-row lg:items-center lg:justify-between">
          <div className="min-w-0">
            <p className="text-sm font-semibold uppercase tracking-[0.14em] text-[var(--mh-primary)]">Dashboard</p>
            <h2 className="mt-2 text-2xl font-bold text-slate-900 sm:text-3xl">Welcome back, {user?.name || user?.email}</h2>
            <p className="mt-2 text-slate-600">
              Your report history, analysis status, and quick actions are consolidated here.
            </p>
          </div>
          <div className="flex flex-col gap-2 sm:flex-row">
            <Button variant="outline" onClick={refresh} disabled={isLoading}>
              <RefreshCw className={`h-4 w-4 ${isLoading ? 'animate-spin' : ''}`} />
              Refresh
            </Button>
            <Link to={AppRoute.ANALYSIS}>
              <Button>
                <Plus className="h-4 w-4" />
                New Upload
              </Button>
            </Link>
          </div>
        </div>
      </section>

      <section className="mt-6 grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {stats.map((stat) => (
          <Card key={stat.label} className="h-full">
            <div className="flex items-start justify-between">
              <div>
                <p className="text-sm font-medium text-slate-500">{stat.label}</p>
                <p className="mt-1 text-2xl font-bold text-slate-900">{stat.value}</p>
                <p className="mt-1 text-xs text-slate-500">{stat.detail}</p>
              </div>
              <div className="inline-flex h-10 w-10 items-center justify-center rounded-lg bg-[var(--mh-primary-soft)]">
                <stat.icon className="h-5 w-5 text-[var(--mh-primary-deep)]" />
              </div>
            </div>
          </Card>
        ))}
      </section>

      <section className="mt-6 grid grid-cols-1 gap-4 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <h3 className="text-lg font-semibold text-slate-900">Quick Actions</h3>
          <p className="mt-1 text-sm text-slate-600">Reference-inspired shortcuts to your most common workflows.</p>
          <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-2">
            <Link
              to={AppRoute.ANALYSIS}
              className="flex items-center gap-3 rounded-xl border border-[var(--mh-border)] bg-[var(--mh-surface-soft)] px-4 py-3 text-sm font-medium text-slate-800 transition-colors hover:border-[var(--mh-primary)] hover:bg-white"
            >
              <Activity className="h-4 w-4 text-[var(--mh-primary)]" />
              Analyze New X-Ray
            </Link>
            <Link
              to={AppRoute.PROFILE}
              className="flex items-center gap-3 rounded-xl border border-[var(--mh-border)] bg-[var(--mh-surface-soft)] px-4 py-3 text-sm font-medium text-slate-800 transition-colors hover:border-[var(--mh-primary)] hover:bg-white"
            >
              <User className="h-4 w-4 text-[var(--mh-primary)]" />
              Review Profile
            </Link>
          </div>
        </Card>

        <Card className="bg-[var(--mh-surface-soft)]">
          <h3 className="text-lg font-semibold text-slate-900">Account</h3>
          <p className="mt-2 text-sm text-slate-600">Status and access health for your current workspace.</p>
          <div className="mt-4">
            <Badge type="success">{user?.is_verified ? 'Verified Account' : 'Active Account'}</Badge>
          </div>
          <p className="mt-3 text-xs text-slate-500">Security and session policies are managed by your current auth configuration.</p>
        </Card>
      </section>

      {error && (
        <div className="mt-6 rounded-xl border border-red-200 bg-red-50 p-4">
          <p className="text-sm text-red-700">{error.message}</p>
          <button onClick={refresh} className="mt-2 text-sm font-medium text-red-600 underline">
            Try again
          </button>
        </div>
      )}

      <section className="mt-6">
        <Card className="p-0 overflow-hidden">
          <div className="flex items-center justify-between border-b border-[var(--mh-border)] px-5 py-4">
            <h3 className="text-lg font-semibold text-slate-900">Recent Reports</h3>
            <Badge type="neutral">{reports.length} total</Badge>
          </div>

          {isLoading && reports.length === 0 ? (
            <div className="flex items-center justify-center p-10 text-slate-500">
              <Loader className="mr-2 h-5 w-5 animate-spin" />
              Loading history...
            </div>
          ) : reports.length === 0 ? (
            <div className="p-12 text-center">
              <FileText className="mx-auto h-12 w-12 text-slate-300" />
              <h3 className="mt-3 text-base font-semibold text-slate-900">No reports yet</h3>
              <p className="mt-1 text-sm text-slate-500">Get started by uploading your first X-ray.</p>
              <div className="mt-5">
                <Link to={AppRoute.ANALYSIS}>
                  <Button variant="secondary">Upload X-Ray</Button>
                </Link>
              </div>
            </div>
          ) : (
            <>
              <ul className="divide-y divide-[var(--mh-border)]">
                {reports.map((report) => (
                  <li
                    key={report.id}
                    className="cursor-pointer transition-colors hover:bg-slate-50"
                    onClick={() => navigate(`${AppRoute.ANALYSIS}?id=${report.id}`)}
                  >
                    <div className="px-5 py-4 sm:px-6">
                      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
                        <div className="flex min-w-0 items-center">
                          <div className="flex h-11 w-11 flex-shrink-0 items-center justify-center rounded-lg bg-[var(--mh-surface-soft)]">
                            <FileText className="h-5 w-5 text-[var(--mh-primary)]" />
                          </div>
                          <div className="ml-4 min-w-0">
                            <p className="truncate text-sm font-semibold text-slate-900">{report.original_filename}</p>
                            <p className="mt-1 flex items-center text-xs text-slate-500">
                              <Calendar className="mr-1 h-3.5 w-3.5" />
                              {formatDate(report.created_at)}
                            </p>
                          </div>
                        </div>

                        <div className="flex items-center gap-2">
                          <Badge type={getStatusBadge(report.ai_status)}>
                            {report.ai_status.charAt(0).toUpperCase() + report.ai_status.slice(1)}
                          </Badge>

                          {report.ai_status === 'completed' && (
                            <button
                              onClick={(e) => handleDownload(report.id, report.original_filename, e)}
                              className="inline-flex h-8 w-8 items-center justify-center rounded-lg text-slate-500 transition-colors hover:bg-emerald-50 hover:text-emerald-600"
                              title="Download PDF"
                              aria-label="Download PDF"
                            >
                              <Download className="h-4 w-4" />
                            </button>
                          )}

                          <button
                            onClick={(e) => handleDelete(report.id, e)}
                            className="inline-flex h-8 w-8 items-center justify-center rounded-lg text-slate-500 transition-colors hover:bg-red-50 hover:text-red-600"
                            title="Delete report"
                            aria-label="Delete report"
                          >
                            <Trash2 className="h-4 w-4" />
                          </button>
                        </div>
                      </div>

                      {report.has_analysis && (
                        <div className="mt-2">
                          <p className="flex items-center text-xs text-emerald-700">
                            <AlertCircle className="mr-1.5 h-3.5 w-3.5" />
                            AI Analysis Available
                          </p>
                        </div>
                      )}
                    </div>
                  </li>
                ))}
              </ul>

              {hasMore && (
                <div className="border-t border-[var(--mh-border)] p-4 text-center">
                  <button
                    onClick={loadMore}
                    disabled={isLoading}
                    className="text-sm font-medium text-[var(--mh-primary-deep)] transition-colors hover:text-[var(--mh-primary)] disabled:cursor-not-allowed disabled:opacity-50"
                  >
                    {isLoading ? 'Loading...' : 'Load more'}
                  </button>
                </div>
              )}
            </>
          )}
        </Card>
      </section>
    </div>
  );
};
