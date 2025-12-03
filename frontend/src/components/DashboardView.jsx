import React, { useState, useEffect } from 'react';
import {
  CheckCircle,
  FileText,
  ChevronRight,
  AlertCircle,
  RefreshCw,
  Trash2,
  Calendar,
  TrendingUp,
  TrendingDown,
} from 'lucide-react';

const API_BASE_URL = 'http://localhost:5003';

const DashboardListView = ({ onSelectDataset }) => {
  const [datasets, setDatasets] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [deletingId, setDeletingId] = useState(null);

  useEffect(() => {
    fetchStatements();
  }, []);

  const fetchStatements = async () => {
    try {
      setLoading(true);
      setError(null);

      const token = localStorage.getItem('access_token');
      if (!token) {
        throw new Error('No authentication token found. Please log in again.');
      }

      const response = await fetch(`${API_BASE_URL}/api/v1/statements/`, {
        headers: {
          Authorization: `Bearer ${token}`,
        },
      });

      if (!response.ok) {
        if (response.status === 401) {
          throw new Error('Authentication failed. Please log in again.');
        }
        throw new Error(`Failed to fetch statements: ${response.statusText}`);
      }

      const data = await response.json();

      if (!data.statements || !Array.isArray(data.statements)) {
        throw new Error('Invalid response format from server');
      }

      // Transform backend data with summary fetching
      const transformedDatasets = await Promise.all(
        data.statements.map(async (statement) => {
          let totalInflow = 0;
          let totalOutflow = 0;
          let netFlow = 0;

          // Fetch summary for each statement
          try {
            const summaryResponse = await fetch(
              `${API_BASE_URL}/api/v1/statements/${statement.session_id}/summary`,
              {
                headers: {
                  Authorization: `Bearer ${token}`,
                },
              }
            );

            if (summaryResponse.ok) {
              const summary = await summaryResponse.json();
              totalInflow = summary.total_inflow || 0;
              totalOutflow = summary.total_outflow || 0;
              netFlow = summary.net_flow || 0;
            }
          } catch (summaryErr) {
            console.error(
              `Error fetching summary for ${statement.session_id}:`,
              summaryErr
            );
          }

          return {
            id: statement.session_id,
            session_id: statement.session_id,
            name: statement.filename || 'Bank Statement',
            uploadDate: statement.created_at || 'Unknown date',
            totalInflow,
            totalOutflow,
            netFlow,
            transactions: statement.total_transactions || 0,
            status: statement.status || 'completed',
            dateRange: {
              start: statement.date_range?.start || 'N/A',
              end: statement.date_range?.end || 'N/A',
            },
          };
        })
      );

      // Sort by creation date (most recent first)
      transformedDatasets.sort((a, b) => {
        return new Date(b.uploadDate) - new Date(a.uploadDate);
      });

      setDatasets(transformedDatasets);
    } catch (err) {
      console.error('Error fetching statements:', err);
      setError(err.message || 'Failed to load statements');
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async (e, sessionId) => {
    e.stopPropagation();

    if (
      !window.confirm(
        'Are you sure you want to delete this statement? This action cannot be undone.'
      )
    ) {
      return;
    }

    setDeletingId(sessionId);

    try {
      const token = localStorage.getItem('access_token');
      if (!token) {
        throw new Error('No authentication token found');
      }

      const response = await fetch(
        `${API_BASE_URL}/api/v1/statements/${sessionId}`,
        {
          method: 'DELETE',
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      );

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.error || 'Failed to delete statement');
      }

      setDatasets((prev) => prev.filter((d) => d.session_id !== sessionId));
      console.log('✅ Statement deleted successfully');
    } catch (err) {
      console.error('❌ Error deleting statement:', err);
      alert(err.message || 'Failed to delete statement');
    } finally {
      setDeletingId(null);
    }
  };

  const formatCurrency = (amount) => {
    return `₦${Math.abs(amount).toLocaleString('en-US', {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    })}`;
  };

  const formatDate = (dateString) => {
    try {
      const date = new Date(dateString);
      return date.toLocaleDateString('en-US', {
        year: 'numeric',
        month: 'short',
        day: 'numeric',
      });
    } catch {
      return dateString;
    }
  };

  if (loading) {
    return (
      <div className="p-4 md:p-8 flex items-center justify-center min-h-96">
        <div className="text-center">
          <div className="w-12 h-12 border-4 border-blue-200 border-t-blue-600 rounded-full animate-spin mx-auto mb-4"></div>
          <p className="text-gray-600">Loading statements...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="p-4 md:p-8">
        <div className="bg-red-50 border border-red-200 rounded-xl p-6 flex items-start gap-3">
          <AlertCircle className="w-5 h-5 text-red-600 flex-shrink-0 mt-0.5" />
          <div className="flex-1">
            <h3 className="font-semibold text-red-900 mb-1">
              Error Loading Statements
            </h3>
            <p className="text-red-700 text-sm">{error}</p>
            <button
              onClick={fetchStatements}
              className="mt-3 px-4 py-2 bg-red-600 text-white rounded-lg text-sm font-medium hover:bg-red-700 transition-colors flex items-center gap-2"
            >
              <RefreshCw className="w-4 h-4" />
              Retry
            </button>
          </div>
        </div>
      </div>
    );
  }

  if (datasets.length === 0) {
    return (
      <div className="p-4 md:p-8">
        <h1 className="text-3xl font-bold text-gray-900 mb-2">
          Bank Statements
        </h1>
        <p className="text-gray-600 mb-8">
          Click on any statement to view detailed analysis
        </p>
        <div className="bg-gray-50 border-2 border-dashed border-gray-300 rounded-xl p-12 text-center">
          <FileText className="w-16 h-16 text-gray-400 mx-auto mb-4" />
          <h3 className="text-lg font-semibold text-gray-900 mb-2">
            No Statements Yet
          </h3>
          <p className="text-gray-600 mb-4">
            Upload your first bank statement to get started with AI-powered
            analysis
          </p>
          <p className="text-sm text-gray-500">
            Go to "Upload Data" to begin analyzing your transactions
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="p-4 md:p-8">
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-3xl font-bold text-gray-900 mb-2">
            Bank Statements
          </h1>
          <p className="text-gray-600">
            {datasets.length} statement{datasets.length !== 1 ? 's' : ''}{' '}
            available • Click to view detailed analysis
          </p>
        </div>
        <button
          onClick={fetchStatements}
          disabled={loading}
          className="px-4 py-2 text-sm font-medium text-blue-600 hover:bg-blue-50 rounded-lg transition-colors flex items-center gap-2 disabled:opacity-50"
        >
          <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
          Refresh
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {datasets.map((dataset) => (
          <div
            key={dataset.id}
            onClick={() => onSelectDataset(dataset)}
            className="bg-white rounded-xl shadow-md border border-gray-200 p-6 hover:shadow-xl hover:border-blue-300 transition-all duration-200 cursor-pointer group"
          >
            {/* Header */}
            <div className="flex items-start justify-between mb-4">
              <div className="flex items-center gap-3 flex-1">
                <FileText className="w-6 h-6 text-blue-500 flex-shrink-0" />
                <div className="flex-1 min-w-0">
                  <h3 className="text-lg font-semibold text-gray-900 truncate">
                    {dataset.name}
                  </h3>
                  <div className="flex items-center gap-2 mt-1 flex-wrap">
                    <span className="px-2 py-0.5 bg-green-100 text-green-700 text-xs font-medium rounded-full flex items-center gap-1">
                      <CheckCircle className="w-3 h-3" />
                      {dataset.status}
                    </span>
                    <span className="text-xs text-gray-500">
                      {dataset.transactions.toLocaleString()} transactions
                    </span>
                  </div>
                </div>
              </div>

              <div className="flex items-center gap-2">
                <button
                  onClick={(e) => handleDelete(e, dataset.session_id)}
                  disabled={deletingId === dataset.session_id}
                  className="p-2 text-red-600 hover:bg-red-50 rounded-lg transition-colors disabled:opacity-50"
                  title="Delete statement"
                >
                  {deletingId === dataset.session_id ? (
                    <RefreshCw className="w-5 h-5 animate-spin" />
                  ) : (
                    <Trash2 className="w-5 h-5" />
                  )}
                </button>
                <ChevronRight className="w-6 h-6 text-gray-400 group-hover:text-blue-500 group-hover:translate-x-1 transition-all flex-shrink-0" />
              </div>
            </div>

            {/* Date Range */}
            <div className="flex items-center gap-2 text-sm text-gray-600 mb-4 bg-gray-50 rounded-lg p-3">
              <Calendar className="w-4 h-4" />
              <span>
                {dataset.dateRange.start} - {dataset.dateRange.end}
              </span>
            </div>

            {/* Financial Summary */}
            <div className="grid grid-cols-3 gap-4">
              <div className="text-center">
                <div className="flex items-center justify-center gap-1 text-xs text-green-600 mb-1">
                  <TrendingUp className="w-3 h-3" />
                  <span className="uppercase tracking-wide font-medium">
                    Inflow
                  </span>
                </div>
                <p className="text-lg font-bold text-green-600">
                  {formatCurrency(dataset.totalInflow)}
                </p>
              </div>
              <div className="text-center">
                <div className="flex items-center justify-center gap-1 text-xs text-red-600 mb-1">
                  <TrendingDown className="w-3 h-3" />
                  <span className="uppercase tracking-wide font-medium">
                    Outflow
                  </span>
                </div>
                <p className="text-lg font-bold text-red-600">
                  {formatCurrency(dataset.totalOutflow)}
                </p>
              </div>
              <div className="text-center">
                <p className="text-xs text-gray-600 uppercase tracking-wide mb-1 font-medium">
                  Net
                </p>
                <p
                  className={`text-lg font-bold ${
                    dataset.netFlow >= 0 ? 'text-blue-600' : 'text-orange-600'
                  }`}
                >
                  {formatCurrency(dataset.netFlow)}
                </p>
              </div>
            </div>

            {/* Upload Date */}
            <div className="mt-4 pt-4 border-t border-gray-100">
              <p className="text-xs text-gray-500">
                Uploaded: {formatDate(dataset.uploadDate)}
              </p>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

export default DashboardListView;
