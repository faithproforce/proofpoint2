import React from 'react';
import { X, Download, FileText } from 'lucide-react';

const TransactionDetailsModal = ({ transaction, onClose }) => {
  if (!transaction) return null;

  const handleDownloadCSV = () => {
    if (!transaction.details || transaction.details.length === 0) return;

    // Create CSV content
    const headers = ['Date', 'Channel', 'Details', 'Amount', 'Balance'];
    const rows = transaction.details.map((detail) => [
      detail.date,
      detail.channel,
      detail.details.replace(/,/g, ';'), // Replace commas to avoid CSV issues
      detail.amount,
      detail.balance,
    ]);

    const csvContent = [
      headers.join(','),
      ...rows.map((row) => row.join(',')),
    ].join('\n');

    // Create blob and download
    const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
    const link = document.createElement('a');
    const url = URL.createObjectURL(blob);

    link.setAttribute('href', url);
    link.setAttribute(
      'download',
      `${transaction.category}_${transaction.name}_transactions.csv`
    );
    link.style.visibility = 'hidden';
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  const handlePrint = () => {
    window.print();
  };

  return (
    <div className="fixed inset-0 bg-opacity-40 backdrop-blur-md z-50 flex items-center justify-center p-4 animate-in fade-in duration-200">
      <div className="bg-white rounded-2xl w-full max-w-5xl max-h-[90vh] overflow-hidden shadow-2xl animate-in slide-in-from-bottom duration-300">
        {/* Header */}
        <div className="bg-gradient-to-r from-blue-600 to-blue-700 text-white p-6 flex items-center justify-between print:bg-blue-600">
          <div className="flex items-center gap-3">
            <FileText className="w-6 h-6" />
            <div>
              <h2 className="text-2xl font-bold">Transaction Details</h2>
              <p className="text-blue-100 text-sm mt-1">
                {transaction.category}
              </p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <button
              onClick={handleDownloadCSV}
              className="text-white hover:bg-blue-800 p-2 rounded-lg transition-colors print:hidden"
              title="Download CSV"
            >
              <Download className="w-5 h-5" />
            </button>
            <button
              onClick={onClose}
              className="text-white hover:bg-blue-800 p-2 rounded-lg transition-colors print:hidden"
            >
              <X className="w-6 h-6" />
            </button>
          </div>
        </div>

        {/* Content */}
        <div className="p-8 overflow-y-auto max-h-[calc(90vh-180px)]">
          {/* Summary Section */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-8">
            <div className="bg-gradient-to-br from-blue-50 to-blue-100 border-l-4 border-blue-600 p-6 rounded-lg">
              <h3 className="text-lg font-semibold text-gray-900 mb-4">
                Summary
              </h3>
              <div className="space-y-3">
                <div>
                  <p className="text-sm text-gray-600 mb-1">Category</p>
                  <p className="text-xl font-bold text-gray-900">
                    {transaction.category}
                  </p>
                </div>
                <div>
                  <p className="text-sm text-gray-600 mb-1">Merchant/Name</p>
                  <p className="text-lg font-semibold text-gray-900">
                    {transaction.name}
                  </p>
                </div>
                <div>
                  <p className="text-sm text-gray-600 mb-1">Transaction Type</p>
                  <span
                    className={`inline-block px-3 py-1 rounded-full text-sm font-medium ${
                      transaction.type === 'inflow'
                        ? 'bg-green-100 text-green-700'
                        : 'bg-red-100 text-red-700'
                    }`}
                  >
                    {transaction.type === 'inflow' ? 'Inflow' : 'Outflow'}
                  </span>
                </div>
              </div>
            </div>

            <div className="bg-gradient-to-br from-purple-50 to-purple-100 border-l-4 border-purple-600 p-6 rounded-lg">
              <h3 className="text-lg font-semibold text-gray-900 mb-4">
                Statistics
              </h3>
              <div className="space-y-3">
                <div className="flex justify-between items-center">
                  <p className="text-sm text-gray-600">Total Amount</p>
                  <p className="text-2xl font-bold text-purple-700">
                    {transaction.totalAmount || transaction.amount}
                  </p>
                </div>
                <div className="flex justify-between items-center">
                  <p className="text-sm text-gray-600">Total Transactions</p>
                  <p className="text-xl font-bold text-gray-900">
                    {transaction.count}
                  </p>
                </div>
              </div>
            </div>
          </div>

          {/* Period Comparison */}
          {(transaction.amountBefore || transaction.amountAfter) && (
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-8">
              <div className="bg-gray-50 p-4 rounded-lg border border-gray-200">
                <p className="text-xs text-gray-600 uppercase tracking-wide mb-2">
                  Before Period
                </p>
                <p className="text-lg font-bold text-gray-900">
                  {transaction.amountBefore}
                </p>
                <p className="text-sm text-gray-600 mt-1">
                  {transaction.transBefore} transactions
                </p>
              </div>
              <div className="bg-blue-50 p-4 rounded-lg border border-blue-200">
                <p className="text-xs text-blue-600 uppercase tracking-wide mb-2">
                  Current Period
                </p>
                <p className="text-lg font-bold text-blue-700">
                  {transaction.amount}
                </p>
                <p className="text-sm text-blue-600 mt-1">
                  {transaction.count} transactions
                </p>
              </div>
              <div className="bg-gray-50 p-4 rounded-lg border border-gray-200">
                <p className="text-xs text-gray-600 uppercase tracking-wide mb-2">
                  After Period
                </p>
                <p className="text-lg font-bold text-gray-900">
                  {transaction.amountAfter}
                </p>
                <p className="text-sm text-gray-600 mt-1">
                  {transaction.transAfter} transactions
                </p>
              </div>
            </div>
          )}

          {/* Individual Transactions Table */}
          <div className="mb-4">
            <div className="flex items-center justify-between mb-4">
              <h4 className="font-semibold text-gray-900 text-lg flex items-center gap-2">
                <FileText className="w-5 h-5 text-blue-600" />
                Individual Transactions
                <span className="text-sm font-normal text-gray-600">
                  ({transaction.details?.length || 0} records)
                </span>
              </h4>
            </div>

            {!transaction.details || transaction.details.length === 0 ? (
              <div className="bg-gray-50 border border-gray-200 rounded-lg p-8 text-center">
                <FileText className="w-12 h-12 text-gray-400 mx-auto mb-3" />
                <p className="text-gray-600">
                  No detailed transactions available
                </p>
                <p className="text-sm text-gray-500 mt-1">
                  Click on a transaction in the main table to load details
                </p>
              </div>
            ) : (
              <div className="overflow-x-auto rounded-lg border border-gray-200 shadow-sm">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="bg-gradient-to-r from-gray-50 to-gray-100 border-b border-gray-200">
                      <th className="px-6 py-4 text-left font-semibold text-gray-700 whitespace-nowrap">
                        Date
                      </th>
                      <th className="px-6 py-4 text-left font-semibold text-gray-700 whitespace-nowrap">
                        Channel
                      </th>
                      <th className="px-6 py-4 text-left font-semibold text-gray-700">
                        Details
                      </th>
                      <th className="px-6 py-4 text-right font-semibold text-gray-700 whitespace-nowrap">
                        Amount
                      </th>
                      <th className="px-6 py-4 text-right font-semibold text-gray-700 whitespace-nowrap">
                        Balance
                      </th>
                    </tr>
                  </thead>
                  <tbody>
                    {transaction.details.map((detail, idx) => (
                      <tr
                        key={idx}
                        className="border-b border-gray-100 hover:bg-blue-50 transition-colors"
                      >
                        <td className="px-6 py-4 text-gray-900 font-medium whitespace-nowrap">
                          {detail.date}
                        </td>
                        <td className="px-6 py-4 text-gray-700 whitespace-nowrap">
                          {detail.channel}
                        </td>
                        <td className="px-6 py-4 text-gray-700">
                          <div className="max-w-md">{detail.details}</div>
                        </td>
                        <td className="px-6 py-4 text-right font-semibold text-gray-900 whitespace-nowrap">
                          {detail.amount}
                        </td>
                        <td className="px-6 py-4 text-right font-bold text-blue-700 whitespace-nowrap">
                          {detail.balance}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>

        {/* Footer Actions */}
        <div className="border-t border-gray-200 p-6 bg-gray-50 print:hidden">
          <div className="flex justify-end gap-3">
            <button
              onClick={handlePrint}
              className="px-6 py-2.5 border border-gray-300 text-gray-700 rounded-lg font-medium hover:bg-white transition-colors"
            >
              Print Report
            </button>
            <button
              onClick={handleDownloadCSV}
              className="px-6 py-2.5 bg-green-600 text-white rounded-lg font-medium hover:bg-green-700 transition-colors flex items-center gap-2"
            >
              <Download className="w-4 h-4" />
              Download CSV
            </button>
            <button
              onClick={onClose}
              className="px-6 py-2.5 bg-blue-600 text-white rounded-lg font-medium hover:bg-blue-700 transition-colors"
            >
              Close
            </button>
          </div>
        </div>
      </div>

      {/* Print Styles */}
      <style jsx>{`
        @media print {
          .print\\:hidden {
            display: none !important;
          }
          .print\\:bg-blue-600 {
            background-color: #2563eb !important;
            -webkit-print-color-adjust: exact;
            print-color-adjust: exact;
          }
        }
      `}</style>
    </div>
  );
};

export default TransactionDetailsModal;
