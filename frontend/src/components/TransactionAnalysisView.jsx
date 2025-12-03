import React, { useState, useEffect } from 'react';
import {
  ArrowLeft,
  Filter,
  Search,
  Download,
  TrendingUp,
  TrendingDown,
  Calendar,
  RefreshCw,
  AlertCircle,
  BarChart3,
  Eye,
} from 'lucide-react';
import TransactionDetailsModal from './TransactionDetailsModal';

const API_BASE_URL = 'http://localhost:5003';

export default function TransactionAnalysisView({ dataset, onBack }) {
  // State management
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [summary, setSummary] = useState(null);
  const [analysisData, setAnalysisData] = useState(null);
  const [transactions, setTransactions] = useState([]);
  const [selectedTransaction, setSelectedTransaction] = useState(null);
  const [showDetailsModal, setShowDetailsModal] = useState(false);

  // Filter states
  const [filters, setFilters] = useState({
    category: '',
    searchQuery: '',
    transactionType: 'outflow',
    startDate: '',
    endDate: '',
    topN: 10,
  });

  // Pagination
  const [currentPage, setCurrentPage] = useState(1);
  const itemsPerPage = 20;

  useEffect(() => {
    if (dataset?.session_id) {
      fetchData();
    }
  }, [dataset]);

  const fetchData = async () => {
    try {
      setLoading(true);
      setError(null);
      const token = localStorage.getItem('access_token');

      // Fetch summary
      const summaryRes = await fetch(
        `${API_BASE_URL}/api/v1/statements/${dataset.session_id}/summary`,
        {
          headers: { Authorization: `Bearer ${token}` },
        }
      );

      if (summaryRes.ok) {
        const summaryData = await summaryRes.json();
        setSummary(summaryData);
      }

      // Fetch initial analysis
      await fetchAnalysis();
    } catch (err) {
      console.error('Error fetching data:', err);
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const fetchAnalysis = async () => {
    try {
      const token = localStorage.getItem('access_token');

      const response = await fetch(
        `${API_BASE_URL}/api/v1/analysis/${dataset.session_id}/summary`,
        {
          method: 'POST',
          headers: {
            Authorization: `Bearer ${token}`,
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({
            category: filters.category || undefined,
            transaction_type: filters.transactionType,
            search_query: filters.searchQuery || undefined,
            start_date: filters.startDate || undefined,
            end_date: filters.endDate || undefined,
            top_n: filters.topN,
          }),
        }
      );

      if (!response.ok) {
        throw new Error('Failed to fetch analysis');
      }

      const data = await response.json();
      setAnalysisData(data);
    } catch (err) {
      console.error('Error fetching analysis:', err);
      setError(err.message);
    }
  };

  const handleFilterChange = (key, value) => {
    setFilters((prev) => ({ ...prev, [key]: value }));
  };

  const handleApplyFilters = () => {
    fetchAnalysis();
    setCurrentPage(1);
  };

  const handleClearFilters = () => {
    setFilters({
      category: '',
      searchQuery: '',
      transactionType: 'outflow',
      startDate: '',
      endDate: '',
      topN: 10,
    });
    setTimeout(() => fetchAnalysis(), 0);
  };

  const handleViewDetails = async (transaction) => {
    try {
      const token = localStorage.getItem('access_token');

      // Fetch detailed transactions for this merchant/category
      const response = await fetch(
        `${API_BASE_URL}/api/v1/analysis/${dataset.session_id}/transactions`,
        {
          method: 'POST',
          headers: {
            Authorization: `Bearer ${token}`,
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({
            category: transaction.Category,
            merchant: transaction.Name,
            transaction_type: filters.transactionType,
            period_type: 'current',
            start_date: filters.startDate || undefined,
            end_date: filters.endDate || undefined,
          }),
        }
      );

      if (!response.ok) {
        throw new Error('Failed to fetch transaction details');
      }

      const data = await response.json();

      // Transform to match modal format
      const detailsForModal = {
        ...transaction,
        category: transaction.Category,
        name: transaction.Name,
        amount: formatCurrency(transaction.Amount),
        count: transaction.No_of_trans,
        totalAmount: formatCurrency(transaction.Amount),
        type: filters.transactionType,
        details: data.transactions.map((tx) => ({
          date: tx.transaction_date,
          channel: tx.channel,
          details: tx.details,
          amount: formatCurrency(
            filters.transactionType === 'inflow' ? tx.credit : tx.debit
          ),
          balance: formatCurrency(tx.balance),
        })),
      };

      setSelectedTransaction(detailsForModal);
      setShowDetailsModal(true);
    } catch (err) {
      console.error('Error fetching details:', err);
      alert('Failed to load transaction details');
    }
  };

  const formatCurrency = (amount) => {
    return `₦${Math.abs(amount).toLocaleString('en-US', {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    })}`;
  };

  const exportToCSV = () => {
    if (!analysisData?.table_data) return;

    const headers = ['Category', 'Name', 'Amount', 'Transactions'];
    const rows = analysisData.table_data.map((row) => [
      row.Category,
      row.Name,
      row.Amount,
      row.No_of_trans,
    ]);

    const csvContent = [
      headers.join(','),
      ...rows.map((row) => row.map((cell) => `"${cell}"`).join(',')),
    ].join('\n');

    const blob = new Blob([csvContent], { type: 'text/csv' });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `analysis_${dataset.session_id}.csv`;
    a.click();
  };

  // Pagination
  const paginatedData = analysisData?.table_data?.slice(
    (currentPage - 1) * itemsPerPage,
    currentPage * itemsPerPage
  );
  const totalPages = Math.ceil(
    (analysisData?.table_data?.length || 0) / itemsPerPage
  );

  if (loading) {
    return (
      <div className="p-4 md:p-8 min-h-screen bg-gray-50">
        <button
          onClick={onBack}
          className="flex items-center gap-2 text-blue-600 hover:text-blue-700 font-medium mb-6"
        >
          <ArrowLeft className="w-4 h-4" />
          Back to Statements
        </button>
        <div className="flex items-center justify-center min-h-96">
          <div className="text-center">
            <div className="w-12 h-12 border-4 border-blue-200 border-t-blue-600 rounded-full animate-spin mx-auto mb-4"></div>
            <p className="text-gray-600">Loading analysis...</p>
          </div>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="p-4 md:p-8 min-h-screen bg-gray-50">
        <button
          onClick={onBack}
          className="flex items-center gap-2 text-blue-600 hover:text-blue-700 font-medium mb-6"
        >
          <ArrowLeft className="w-4 h-4" />
          Back to Statements
        </button>
        <div className="bg-red-50 border border-red-200 rounded-xl p-6 flex items-start gap-3">
          <AlertCircle className="w-5 h-5 text-red-600 flex-shrink-0" />
          <div>
            <h3 className="font-semibold text-red-900 mb-1">Error</h3>
            <p className="text-red-700 text-sm">{error}</p>
            <button
              onClick={fetchData}
              className="mt-3 px-4 py-2 bg-red-600 text-white rounded-lg text-sm hover:bg-red-700"
            >
              Retry
            </button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="p-4 md:p-8 min-h-screen bg-gray-50">
      {/* Header */}
      <button
        onClick={onBack}
        className="flex items-center gap-2 text-blue-600 hover:text-blue-700 font-medium mb-6"
      >
        <ArrowLeft className="w-4 h-4" />
        Back to Statements
      </button>

      <div className="mb-6">
        <h1 className="text-3xl font-bold text-gray-900 mb-2">
          Transaction Analysis
        </h1>
        <p className="text-gray-600">{dataset.name}</p>
      </div>

      {/* Summary Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-6">
        <div className="bg-gradient-to-br from-green-50 to-green-100 rounded-xl shadow-sm border border-green-200 p-6">
          <div className="flex items-center justify-between mb-2">
            <p className="text-sm text-green-700 font-medium">Total Inflow</p>
            <TrendingUp className="w-5 h-5 text-green-600" />
          </div>
          <p className="text-3xl font-bold text-green-700">
            {formatCurrency(analysisData?.cards?.total_inflow || 0)}
          </p>
        </div>

        <div className="bg-gradient-to-br from-red-50 to-red-100 rounded-xl shadow-sm border border-red-200 p-6">
          <div className="flex items-center justify-between mb-2">
            <p className="text-sm text-red-700 font-medium">Total Outflow</p>
            <TrendingDown className="w-5 h-5 text-red-600" />
          </div>
          <p className="text-3xl font-bold text-red-700">
            {formatCurrency(analysisData?.cards?.total_outflow || 0)}
          </p>
        </div>

        <div className="bg-gradient-to-br from-blue-50 to-blue-100 rounded-xl shadow-sm border border-blue-200 p-6">
          <div className="flex items-center justify-between mb-2">
            <p className="text-sm text-blue-700 font-medium">Net Flow</p>
            <BarChart3 className="w-5 h-5 text-blue-600" />
          </div>
          <p
            className={`text-3xl font-bold ${
              (analysisData?.cards?.net_flow || 0) >= 0
                ? 'text-blue-700'
                : 'text-orange-700'
            }`}
          >
            {formatCurrency(analysisData?.cards?.net_flow || 0)}
          </p>
        </div>
      </div>

      {/* Filters */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6 mb-6">
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center gap-2">
            <Filter className="w-5 h-5 text-gray-600" />
            <h3 className="font-semibold text-gray-900">Filters</h3>
          </div>
          <button
            onClick={exportToCSV}
            className="px-4 py-2 bg-green-600 text-white rounded-lg text-sm hover:bg-green-700 flex items-center gap-2"
          >
            <Download className="w-4 h-4" />
            Export CSV
          </button>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-4">
          {/* Search */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Search Merchant
            </label>
            <div className="relative">
              <Search className="w-4 h-4 text-gray-400 absolute left-3 top-1/2 transform -translate-y-1/2" />
              <input
                type="text"
                placeholder="e.g. OPAY, GTB..."
                value={filters.searchQuery}
                onChange={(e) =>
                  handleFilterChange('searchQuery', e.target.value)
                }
                className="w-full pl-10 pr-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
              />
            </div>
          </div>

          {/* Transaction Type */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Type
            </label>
            <select
              value={filters.transactionType}
              onChange={(e) =>
                handleFilterChange('transactionType', e.target.value)
              }
              className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500"
            >
              <option value="outflow">Outflow</option>
              <option value="inflow">Inflow</option>
            </select>
          </div>

          {/* Start Date */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Start Date
            </label>
            <input
              type="date"
              value={filters.startDate}
              onChange={(e) => handleFilterChange('startDate', e.target.value)}
              className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500"
            />
          </div>

          {/* End Date */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              End Date
            </label>
            <input
              type="date"
              value={filters.endDate}
              onChange={(e) => handleFilterChange('endDate', e.target.value)}
              className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500"
            />
          </div>
        </div>

        <div className="flex gap-3">
          <button
            onClick={handleApplyFilters}
            className="px-6 py-2 bg-blue-600 text-white rounded-lg font-medium hover:bg-blue-700"
          >
            Apply Filters
          </button>
          <button
            onClick={handleClearFilters}
            className="px-6 py-2 bg-gray-100 text-gray-700 rounded-lg font-medium hover:bg-gray-200"
          >
            Clear
          </button>
        </div>
      </div>

      {/* Results Table */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="bg-gray-50 border-b border-gray-200">
                <th className="px-6 py-4 text-left font-semibold text-gray-700">
                  Category
                </th>
                <th className="px-6 py-4 text-left font-semibold text-gray-700">
                  Merchant/Name
                </th>
                <th className="px-6 py-4 text-right font-semibold text-gray-700">
                  Amount
                </th>
                <th className="px-6 py-4 text-right font-semibold text-gray-700">
                  Transactions
                </th>
                <th className="px-6 py-4 text-center font-semibold text-gray-700">
                  Actions
                </th>
              </tr>
            </thead>
            <tbody>
              {!paginatedData || paginatedData.length === 0 ? (
                <tr>
                  <td colSpan="5" className="px-6 py-8 text-center text-gray-500">
                    No results found. Try adjusting your filters.
                  </td>
                </tr>
              ) : (
                paginatedData.map((row, idx) => (
                  <tr
                    key={idx}
                    className="border-b border-gray-100 hover:bg-gray-50"
                  >
                    <td className="px-6 py-4 text-gray-900 font-medium">
                      {row.Category}
                    </td>
                    <td className="px-6 py-4 text-gray-700">{row.Name}</td>
                    <td className="px-6 py-4 text-right font-bold text-gray-900">
                      {formatCurrency(row.Amount)}
                    </td>
                    <td className="px-6 py-4 text-right text-gray-700">
                      {row.No_of_trans.toLocaleString()}
                    </td>
                    <td className="px-6 py-4 text-center">
                      <button
                        onClick={() => handleViewDetails(row)}
                        className="inline-flex items-center gap-1 px-3 py-1.5 bg-blue-600 text-white rounded-lg text-xs hover:bg-blue-700"
                      >
                        <Eye className="w-3 h-3" />
                        View Details
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {/* Pagination */}
        {totalPages > 1 && (
          <div className="px-6 py-4 border-t border-gray-200 flex items-center justify-between">
            <p className="text-sm text-gray-600">
              Showing {(currentPage - 1) * itemsPerPage + 1} to{' '}
              {Math.min(
                currentPage * itemsPerPage,
                analysisData?.table_data?.length || 0
              )}{' '}
              of {analysisData?.table_data?.length || 0} results
            </p>
            <div className="flex gap-2">
              <button
                onClick={() => setCurrentPage((p) => Math.max(1, p - 1))}
                disabled={currentPage === 1}
                className="px-4 py-2 bg-white border border-gray-300 rounded-lg text-sm font-medium hover:bg-gray-50 disabled:opacity-50"
              >
                Previous
              </button>
              <span className="px-4 py-2 bg-gray-50 border border-gray-300 rounded-lg text-sm font-medium">
                {currentPage} / {totalPages}
              </span>
              <button
                onClick={() =>
                  setCurrentPage((p) => Math.min(totalPages, p + 1))
                }
                disabled={currentPage === totalPages}
                className="px-4 py-2 bg-white border border-gray-300 rounded-lg text-sm font-medium hover:bg-gray-50 disabled:opacity-50"
              >
                Next
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Transaction Details Modal */}
      {showDetailsModal && selectedTransaction && (
        <TransactionDetailsModal
          transaction={selectedTransaction}
          onClose={() => {
            setShowDetailsModal(false);
            setSelectedTransaction(null);
          }}
        />
      )}
    </div>
  );
}
