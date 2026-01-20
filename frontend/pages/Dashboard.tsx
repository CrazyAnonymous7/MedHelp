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
import { Plus, FileText, Calendar, AlertCircle, Trash2, Download, Loader } from 'lucide-react';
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

  const stats = [
    { label: 'Total Reports', value: reports.length },
    { label: 'Last Scan', value: reports.length > 0 ? formatDate(reports[0].created_at) : 'N/A' },
  ];

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      {/* Welcome Section */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between mb-8 gap-4">
        <div className="flex-1 min-w-0">
          <h2 className="text-2xl font-bold leading-7 text-gray-900 sm:text-3xl sm:truncate">
            Welcome back, {user?.name || user?.email}
          </h2>
          <p className="mt-1 text-gray-500">Here's an overview of your medical analysis history.</p>
        </div>
        <div className="sm:mt-0">
          <Link to={AppRoute.ANALYSIS}>
            <Button>
              <Plus className="-ml-1 mr-2 h-5 w-5" />
              New Upload
            </Button>
          </Link>
        </div>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3 mb-8">
        {stats.map((stat) => (
          <Card key={stat.label} className="bg-white">
            <dt className="text-sm font-medium text-gray-500 truncate">{stat.label}</dt>
            <dd className="mt-1 text-3xl font-semibold text-gray-900">{stat.value}</dd>
          </Card>
        ))}
        <Card className="bg-teal-50 border-teal-100">
          <dt className="text-sm font-medium text-teal-600 truncate">Status</dt>
          <dd className="mt-1 text-lg font-semibold text-teal-800 flex items-center">
            <span className="w-2 h-2 bg-green-400 rounded-full mr-2"></span>
            {user?.is_verified ? 'Verified Account' : 'Account Active'}
          </dd>
        </Card>
      </div>

      {/* Error Display */}
      {error && (
        <div className="mb-4 rounded-md bg-red-50 p-4">
          <p className="text-sm text-red-700">{error.message}</p>
          <button onClick={refresh} className="mt-2 text-sm text-red-600 underline">
            Try again
          </button>
        </div>
      )}

      {/* Reports List */}
      <div className="flex justify-between items-center mb-4">
        <h3 className="text-lg leading-6 font-medium text-gray-900">Recent Reports</h3>
        <button
          onClick={refresh}
          className="text-sm text-teal-600 hover:text-teal-700"
          disabled={isLoading}
        >
          Refresh
        </button>
      </div>

      <Card className="p-0 overflow-hidden">
        {isLoading && reports.length === 0 ? (
          <div className="p-8 text-center text-gray-500 flex items-center justify-center">
            <Loader className="animate-spin h-5 w-5 mr-2" />
            Loading history...
          </div>
        ) : reports.length === 0 ? (
          <div className="p-12 text-center">
            <FileText className="mx-auto h-12 w-12 text-gray-400" />
            <h3 className="mt-2 text-sm font-medium text-gray-900">No reports yet</h3>
            <p className="mt-1 text-sm text-gray-500">Get started by uploading your first X-ray.</p>
            <div className="mt-6">
              <Link to={AppRoute.ANALYSIS}>
                <Button variant="secondary">Upload X-Ray</Button>
              </Link>
            </div>
          </div>
        ) : (
          <>
            <ul className="divide-y divide-gray-200">
              {reports.map((report) => (
                <li
                  key={report.id}
                  className="hover:bg-gray-50 transition duration-150 ease-in-out cursor-pointer"
                  onClick={() => navigate(`${AppRoute.ANALYSIS}?id=${report.id}`)}
                >
                  <div className="px-4 py-4 sm:px-6">
                    <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
                      <div className="flex items-center">
                        <div className="flex-shrink-0 h-10 w-10 bg-gray-100 rounded-md flex items-center justify-center">
                          <FileText className="h-5 w-5 text-gray-400" />
                        </div>
                        <div className="ml-4">
                          <p className="text-sm font-medium text-teal-600 truncate">
                            {report.original_filename}
                          </p>
                          <p className="text-sm text-gray-500 flex items-center">
                            <Calendar className="h-4 w-4 mr-1" />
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
                            className="p-1 text-gray-400 hover:text-teal-600"
                            title="Download PDF"
                          >
                            <Download className="h-4 w-4" />
                          </button>
                        )}

                        <button
                          onClick={(e) => handleDelete(report.id, e)}
                          className="p-1 text-gray-400 hover:text-red-600"
                          title="Delete report"
                        >
                          <Trash2 className="h-4 w-4" />
                        </button>
                      </div>
                    </div>

                    {report.has_analysis && (
                      <div className="mt-2 sm:flex sm:justify-between">
                        <div className="sm:flex">
                          <p className="flex items-center text-sm text-gray-500">
                            <AlertCircle className="flex-shrink-0 mr-1.5 h-4 w-4 text-green-400" />
                            AI Analysis Available
                          </p>
                        </div>
                      </div>
                    )}
                  </div>
                </li>
              ))}
            </ul>

            {hasMore && (
              <div className="p-4 text-center border-t">
                <button
                  onClick={loadMore}
                  disabled={isLoading}
                  className="text-sm text-teal-600 hover:text-teal-700"
                >
                  {isLoading ? 'Loading...' : 'Load more'}
                </button>
              </div>
            )}
          </>
        )}
      </Card>
    </div>
  );
};