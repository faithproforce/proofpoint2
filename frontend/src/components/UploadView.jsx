import React, { useState, useEffect } from 'react';
import {
  Upload,
  FileText,
  CheckCircle,
  AlertCircle,
  Eye,
  LayoutDashboard,
  RefreshCw,
  Building2,
} from 'lucide-react';

const API_BASE_URL = 'http://localhost:5003';

export default function UploadView({ onNavigateToAnalysis }) {
  const [dragActive, setDragActive] = useState(false);
  const [analyzing, setAnalyzing] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [error, setError] = useState(null);
  const [analysisResult, setAnalysisResult] = useState(null);
  const [selectedBank, setSelectedBank] = useState('');
  const [supportedBanks, setSupportedBanks] = useState([]);
  const [loadingBanks, setLoadingBanks] = useState(true);

  // Fetch supported banks on mount
  useEffect(() => {
    fetchSupportedBanks();
  }, []);

  const fetchSupportedBanks = async () => {
    try {
      const token = localStorage.getItem('access_token');
      if (!token) {
        console.warn('No token found, using default banks');
        setDefaultBanks();
        return;
      }

      const response = await fetch(`${API_BASE_URL}/api/v1/statements/banks`, {
        headers: {
          Authorization: `Bearer ${token}`,
        },
      });

      if (response.ok) {
        const data = await response.json();
        setSupportedBanks(data.banks || []);
      } else {
        console.warn('Failed to fetch banks, using defaults');
        setDefaultBanks();
      }
    } catch (err) {
      console.error('Error fetching banks:', err);
      setDefaultBanks();
    } finally {
      setLoadingBanks(false);
    }
  };

  const setDefaultBanks = () => {
    setSupportedBanks([
      {
        id: 'access',
        name: 'Access Bank',
        description: 'Access Bank format',
        icon: '🏦',
      },
      {
        id: 'gtb',
        name: 'GTBank',
        description: 'Guaranty Trust Bank',
        icon: '🏦',
      },
      {
        id: 'zenith',
        name: 'Zenith Bank',
        description: 'Zenith Bank format',
        icon: '🏦',
      },
      {
        id: 'first',
        name: 'First Bank',
        description: 'First Bank of Nigeria',
        icon: '🏦',
      },
      {
        id: 'uba',
        name: 'UBA',
        description: 'United Bank for Africa',
        icon: '🏦',
      },
      {
        id: 'union',
        name: 'Union Bank',
        description: 'Union Bank format',
        icon: '🏦',
      },
      {
        id: 'wema',
        name: 'Wema Bank',
        description: 'Wema Bank format',
        icon: '🏦',
      },
      {
        id: 'fidelity',
        name: 'Fidelity Bank',
        description: 'Fidelity Bank format',
        icon: '🏦',
      },
      {
        id: 'globus',
        name: 'Globus Bank',
        description: 'Globus Bank format',
        icon: '🏦',
      },
      {
        id: 'stanbic',
        name: 'Stanbic IBTC',
        description: 'Stanbic IBTC Bank format',
        icon: '🏦',
      },
      {
        id: 'opay',
        name: 'Opay',
        description: 'Opay Statement format',
        icon: '📱',
      },
      {
        id: 'mfb',
        name: 'Moniepoint MFB',
        description: 'Moniepoint Microfinance Bank',
        icon: '🏦',
      },
      {
        id: 'kuda',
        name: 'Kuda Bank',
        description: 'Kuda Bank format',
        icon: '📱',
      },
      {
        id: 'suntrust',
        name: 'SunTrust Bank',
        description: 'SunTrust Bank format',
        icon: '🏦',
      },
    ]);
    setLoadingBanks(false);
  };

  const handleDrag = (e) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === 'dragenter' || e.type === 'dragover') {
      setDragActive(true);
    } else if (e.type === 'dragleave') {
      setDragActive(false);
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);

    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      handleUpload(e.dataTransfer.files[0]);
    }
  };

  const handleFileInput = (e) => {
    if (e.target.files && e.target.files[0]) {
      handleUpload(e.target.files[0]);
    }
  };

  const handleUpload = async (file) => {
    setAnalyzing(true);
    setError(null);
    setUploadProgress(0);
    setAnalysisResult(null);

    if (!selectedBank) {
      setError('Please select a bank format before uploading.');
      setAnalyzing(false);
      return;
    }

    try {
      const token = localStorage.getItem('access_token');
      if (!token) {
        throw new Error('No authentication token found. Please log in again.');
      }

      const formData = new FormData();
      formData.append('file', file);
      formData.append('bank_type', selectedBank);

      const xhr = new XMLHttpRequest();

      xhr.upload.addEventListener('progress', (e) => {
        if (e.lengthComputable) {
          const percentComplete = (e.loaded / e.total) * 100;
          setUploadProgress(Math.round(percentComplete));
        }
      });

      xhr.addEventListener('load', async () => {
        if (xhr.status === 201) {
          try {
            const data = JSON.parse(xhr.responseText);

            if (!data.session_id || !data.total_transactions) {
              throw new Error('Invalid response from server');
            }

            console.log('✅ Upload successful:', data);

            // Set result with preview data
            const result = {
              success: true,
              fileName: data.filename || file.name,
              session_id: data.session_id,
              transactionCount: data.total_transactions,
              extractionMethod: data.extraction_method,
              bankType: data.bank_type || selectedBank,
              message: data.message,
              preview: data.preview || [],
              dateRange: data.date_range || { start: 'N/A', end: 'N/A' },
            };

            setAnalysisResult(result);
          } catch (parseError) {
            console.error('Error parsing response:', parseError);
            throw new Error('Failed to parse server response');
          }
        } else if (xhr.status === 400) {
          const errorData = JSON.parse(xhr.responseText);
          throw new Error(
            errorData.error || 'Invalid file or no transactions found'
          );
        } else if (xhr.status === 401) {
          throw new Error('Authentication failed. Please log in again.');
        } else {
          const errorData = JSON.parse(xhr.responseText);
          throw new Error(
            errorData.error || `Upload failed with status ${xhr.status}`
          );
        }
        setAnalyzing(false);
      });

      xhr.addEventListener('error', () => {
        setError(
          'Network error occurred during upload. Please check your connection.'
        );
        setAnalyzing(false);
      });

      xhr.addEventListener('timeout', () => {
        setError('Upload timed out. Please try again.');
        setAnalyzing(false);
      });

      xhr.timeout = 120000;
      xhr.open('POST', `${API_BASE_URL}/api/v1/statements/upload`);
      xhr.setRequestHeader('Authorization', `Bearer ${token}`);
      xhr.send(formData);
    } catch (err) {
      console.error('❌ Error uploading file:', err);
      setError(err.message || 'Failed to upload and analyze file');
      setAnalyzing(false);
      setUploadProgress(0);
    }
  };

  const handleViewDetailedAnalysis = () => {
    if (analysisResult?.session_id) {
      const dataset = {
        id: analysisResult.session_id,
        session_id: analysisResult.session_id,
        name: analysisResult.fileName,
        transactions: analysisResult.transactionCount,
        dateRange: analysisResult.dateRange,
        status: 'completed',
      };

      console.log('📊 Navigating to analysis with:', dataset);

      if (typeof onNavigateToAnalysis === 'function') {
        onNavigateToAnalysis(dataset);
      } else {
        console.warn('⚠️ onNavigateToAnalysis callback not provided');
        alert(
          'Navigation function not available. Please go to Dashboard to view the analysis.'
        );
      }
    }
  };

  const handleReset = () => {
    setAnalysisResult(null);
    setError(null);
    setUploadProgress(0);
    setSelectedBank('');
  };

  if (analysisResult) {
    return (
      <div className="max-w-6xl mx-auto p-6">
        <div className="bg-white rounded-2xl shadow-lg border border-gray-200 overflow-hidden">
          {/* Success Header */}
          <div className="bg-gradient-to-r from-green-500 to-emerald-600 p-6">
            <div className="flex items-center gap-3 text-white">
              <CheckCircle className="w-8 h-8" />
              <div>
                <h2 className="text-2xl font-bold">Upload Successful!</h2>
                <p className="text-green-50 mt-1">{analysisResult.message}</p>
              </div>
            </div>
          </div>

          {/* File Info */}
          <div className="p-6 border-b border-gray-200">
            <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
              <div className="bg-blue-50 rounded-lg p-4">
                <p className="text-sm text-blue-600 font-medium mb-1">
                  File Name
                </p>
                <p
                  className="text-gray-900 font-semibold truncate"
                  title={analysisResult.fileName}
                >
                  {analysisResult.fileName}
                </p>
              </div>
              <div className="bg-purple-50 rounded-lg p-4">
                <p className="text-sm text-purple-600 font-medium mb-1">
                  Total Transactions
                </p>
                <p className="text-gray-900 font-semibold text-2xl">
                  {analysisResult.transactionCount.toLocaleString()}
                </p>
              </div>
              <div className="bg-indigo-50 rounded-lg p-4">
                <p className="text-sm text-indigo-600 font-medium mb-1">
                  Date Range
                </p>
                <p className="text-gray-900 font-semibold text-sm">
                  {analysisResult.dateRange.start} -{' '}
                  {analysisResult.dateRange.end}
                </p>
              </div>
              <div className="bg-green-50 rounded-lg p-4">
                <p className="text-sm text-green-600 font-medium mb-1">
                  Bank Type
                </p>
                <p className="text-gray-900 font-semibold text-sm">
                  {supportedBanks.find((b) => b.id === analysisResult.bankType)
                    ?.name || analysisResult.bankType}
                </p>
              </div>
            </div>
          </div>

          {/* Info Banner */}
          <div className="bg-blue-50 border-l-4 border-blue-600 p-4 mx-6 mt-6 rounded-r-lg">
            <div className="flex items-start gap-3">
              <AlertCircle className="w-5 h-5 text-blue-600 flex-shrink-0 mt-0.5" />
              <div>
                <p className="text-sm font-semibold text-blue-900 mb-1">
                  This is a preview of your uploaded statement
                </p>
                <p className="text-sm text-blue-700">
                  Your statement has been saved and is ready for analysis. Go to
                  the Dashboard to view detailed insights, filter transactions,
                  and generate reports.
                </p>
              </div>
            </div>
          </div>

          {/* Preview Transactions */}
          <div className="p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">
              Transaction Preview (First 10 of {analysisResult.transactionCount}
              )
            </h3>
            <div className="overflow-x-auto rounded-lg border border-gray-200">
              <table className="w-full text-sm">
                <thead>
                  <tr className="bg-gray-50 border-b border-gray-200">
                    <th className="px-4 py-3 text-left font-semibold text-gray-700">
                      Date
                    </th>
                    <th className="px-4 py-3 text-left font-semibold text-gray-700">
                      Details
                    </th>
                    <th className="px-4 py-3 text-left font-semibold text-gray-700">
                      Channel
                    </th>
                    <th className="px-4 py-3 text-right font-semibold text-gray-700">
                      Debit
                    </th>
                    <th className="px-4 py-3 text-right font-semibold text-gray-700">
                      Credit
                    </th>
                    <th className="px-4 py-3 text-right font-semibold text-gray-700">
                      Balance
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {analysisResult.preview.map((tx, idx) => (
                    <tr
                      key={idx}
                      className="border-b border-gray-100 hover:bg-gray-50"
                    >
                      <td className="px-4 py-3 text-gray-700 whitespace-nowrap">
                        {tx.Transaction_Date}
                      </td>
                      <td className="px-4 py-3 text-gray-900">
                        <div className="max-w-xs truncate" title={tx.Details}>
                          {tx.Details}
                        </div>
                      </td>
                      <td className="px-4 py-3 text-gray-700">{tx.Channel}</td>
                      <td className="px-4 py-3 text-right font-medium text-red-600">
                        {tx.Debit > 0
                          ? `₦${tx.Debit.toLocaleString('en-US', {
                              minimumFractionDigits: 2,
                              maximumFractionDigits: 2,
                            })}`
                          : '-'}
                      </td>
                      <td className="px-4 py-3 text-right font-medium text-green-600">
                        {tx.Credit > 0
                          ? `₦${tx.Credit.toLocaleString('en-US', {
                              minimumFractionDigits: 2,
                              maximumFractionDigits: 2,
                            })}`
                          : '-'}
                      </td>
                      <td className="px-4 py-3 text-right font-medium text-gray-900">
                        ₦
                        {tx.Balance.toLocaleString('en-US', {
                          minimumFractionDigits: 2,
                          maximumFractionDigits: 2,
                        })}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p className="text-sm text-gray-500 mt-3 text-center">
              Showing 10 of {analysisResult.transactionCount} transactions
            </p>
          </div>

          {/* Action Buttons */}
          <div className="p-6 bg-gray-50 border-t border-gray-200">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <button
                onClick={handleReset}
                className="flex items-center justify-center gap-2 px-6 py-3 bg-white border-2 border-gray-300 text-gray-700 rounded-lg font-medium hover:bg-gray-50 hover:border-gray-400 transition-colors"
              >
                <RefreshCw className="w-5 h-5" />
                Upload Another Statement
              </button>

              {typeof onNavigateToAnalysis === 'function' ? (
                <button
                  onClick={handleViewDetailedAnalysis}
                  className="flex items-center justify-center gap-2 px-6 py-3 bg-blue-600 text-white rounded-lg font-medium hover:bg-blue-700 transition-colors shadow-md hover:shadow-lg"
                >
                  <Eye className="w-5 h-5" />
                  View Detailed Analysis
                </button>
              ) : (
                <div className="bg-blue-50 border border-blue-200 rounded-lg p-4 text-center">
                  <LayoutDashboard className="w-6 h-6 text-blue-600 mx-auto mb-2" />
                  <p className="text-sm font-medium text-blue-900 mb-1">
                    Ready to Analyze
                  </p>
                  <p className="text-xs text-blue-700">
                    Go to <span className="font-semibold">Dashboard</span> to
                    view detailed analysis
                  </p>
                </div>
              )}
            </div>

            {/* Helpful tip */}
            <div className="mt-4 text-center">
              <p className="text-sm text-gray-600">
                💡 <span className="font-medium">Tip:</span> Your statement is
                saved. You can access it anytime from the Dashboard.
              </p>
            </div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-3xl mx-auto p-6">
      <div className="text-center mb-8">
        <h1 className="text-3xl font-bold text-gray-900 mb-2">
          Upload Bank Statement
        </h1>
        <p className="text-gray-600">
          Upload a PDF bank statement to extract and analyze transactions
        </p>
      </div>

      {error && (
        <div className="mb-6 bg-red-50 border border-red-200 rounded-xl p-4 flex items-start gap-3">
          <AlertCircle className="w-5 h-5 text-red-600 flex-shrink-0 mt-0.5" />
          <div>
            <h3 className="font-semibold text-red-900 mb-1">Upload Error</h3>
            <p className="text-red-700 text-sm">{error}</p>
          </div>
        </div>
      )}

      {/* Bank Selection */}
      <div className="mb-6 bg-white rounded-xl shadow-sm border border-gray-200 p-6">
        <div className="flex items-center gap-2 mb-4">
          <Building2 className="w-5 h-5 text-blue-600" />
          <h3 className="text-lg font-semibold text-gray-900">
            Select Bank Format
          </h3>
        </div>

        {loadingBanks ? (
          <div className="flex items-center justify-center py-8">
            <div className="w-8 h-8 border-4 border-blue-200 border-t-blue-600 rounded-full animate-spin"></div>
          </div>
        ) : (
          <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 gap-3">
            {supportedBanks.map((bank) => (
              <button
                key={bank.id}
                onClick={() => setSelectedBank(bank.id)}
                disabled={analyzing}
                className={`p-4 rounded-lg border-2 transition-all ${
                  selectedBank === bank.id
                    ? 'border-blue-500 bg-blue-50 shadow-md'
                    : 'border-gray-200 bg-white hover:border-gray-300 hover:shadow-sm'
                } ${analyzing ? 'opacity-50 cursor-not-allowed' : 'cursor-pointer'}`}
              >
                <div className="text-2xl mb-2">{bank.icon}</div>
                <p
                  className={`text-sm font-semibold ${
                    selectedBank === bank.id ? 'text-blue-700' : 'text-gray-900'
                  }`}
                >
                  {bank.name}
                </p>
                <p className="text-xs text-gray-500 mt-1">{bank.description}</p>
              </button>
            ))}
          </div>
        )}

        <div className="mt-4 p-3 bg-blue-50 rounded-lg border border-blue-200">
          <p className="text-sm text-blue-800">
            <span className="font-semibold">Selected:</span>{' '}
            {supportedBanks.find((b) => b.id === selectedBank)?.name}
          </p>
        </div>
      </div>

      {/* File Upload Area */}
      <div
        onDragEnter={handleDrag}
        onDragLeave={handleDrag}
        onDragOver={handleDrag}
        onDrop={handleDrop}
        className={`relative border-2 border-dashed rounded-2xl p-12 text-center transition-all ${
          dragActive
            ? 'border-blue-500 bg-blue-50'
            : 'border-gray-300 hover:border-gray-400 bg-white'
        } ${analyzing ? 'pointer-events-none opacity-60' : ''}`}
      >
        <input
          type="file"
          id="file-upload"
          accept=".pdf"
          onChange={handleFileInput}
          disabled={analyzing}
          className="hidden"
        />

        {analyzing ? (
          <div className="space-y-4">
            <div className="w-16 h-16 border-4 border-blue-200 border-t-blue-600 rounded-full animate-spin mx-auto"></div>
            <div>
              <p className="text-lg font-semibold text-gray-900 mb-2">
                Analyzing your statement...
              </p>
              <p className="text-sm text-gray-600 mb-2">
                Extracting transactions using{' '}
                {supportedBanks.find((b) => b.id === selectedBank)?.name}
              </p>
              <div className="w-full bg-gray-200 rounded-full h-2 mb-2">
                <div
                  className="bg-blue-600 h-2 rounded-full transition-all duration-300"
                  style={{ width: `${uploadProgress}%` }}
                ></div>
              </div>
              <p className="text-sm text-gray-600">
                {uploadProgress}% complete
              </p>
            </div>
          </div>
        ) : (
          <>
            <Upload className="w-16 h-16 text-gray-400 mx-auto mb-4" />
            <h3 className="text-xl font-semibold text-gray-900 mb-2">
              Drop your PDF here
            </h3>
            <p className="text-gray-600 mb-6">or click to browse</p>
            <label
              htmlFor="file-upload"
              className="inline-flex items-center gap-2 px-6 py-3 bg-blue-600 text-white rounded-lg font-medium hover:bg-blue-700 cursor-pointer transition-colors shadow-md hover:shadow-lg"
            >
              <FileText className="w-5 h-5" />
              Select PDF File
            </label>
          </>
        )}
      </div>

      <div className="mt-6 text-center text-sm text-gray-500">
        <p>Supported format: PDF</p>
        <p className="mt-1">Maximum file size: 50MB</p>
      </div>
    </div>
  );
}
