import React from 'react';
import { FileText, Download, Users, Clock, Eye } from 'lucide-react';

const ReportsView = () => (
  <div className="p-4 md:p-8">
    <div className="mb-8 flex items-center justify-between">
      <div>
        <h1 className="text-3xl font-bold text-gray-900 mb-2">
          Reports & Documentation
        </h1>
        <p className="text-gray-600">Generate and manage analytical reports</p>
      </div>
      <button className="bg-blue-600 text-white px-4 py-2 rounded-lg font-medium hover:bg-blue-700 transition-colors flex items-center shadow-lg">
        <FileText className="w-4 h-4 mr-2" />
        Create New Report
      </button>
    </div>
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6 mb-8">
      <div className="bg-white rounded-xl shadow-lg p-6 border border-gray-100">
        <div className="flex items-center justify-between mb-4">
          <div className="w-12 h-12 bg-blue-100 rounded-xl flex items-center justify-center">
            <FileText className="w-6 h-6 text-blue-600" />
          </div>
          <span className="text-xs text-gray-500">Last 30 days</span>
        </div>
        <div className="text-3xl font-bold text-gray-900 mb-1">24</div>
        <div className="text-sm text-gray-600">Reports Generated</div>
      </div>
      <div className="bg-white rounded-xl shadow-lg p-6 border border-gray-100">
        <div className="flex items-center justify-between mb-4">
          <div className="w-12 h-12 bg-green-100 rounded-xl flex items-center justify-center">
            <Download className="w-6 h-6 text-green-600" />
          </div>
          <span className="text-xs text-gray-500">Total</span>
        </div>
        <div className="text-3xl font-bold text-gray-900 mb-1">156</div>
        <div className="text-sm text-gray-600">Downloads</div>
      </div>
      <div className="bg-white rounded-xl shadow-lg p-6 border border-gray-100">
        <div className="flex items-center justify-between mb-4">
          <div className="w-12 h-12 bg-purple-100 rounded-xl flex items-center justify-center">
            <Users className="w-6 h-6 text-purple-600" />
          </div>
          <span className="text-xs text-gray-500">Active</span>
        </div>
        <div className="text-3xl font-bold text-gray-900 mb-1">8</div>
        <div className="text-sm text-gray-600">Collaborators</div>
      </div>
    </div>
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-6">
      {[
        {
          title: 'Q3 Financial Analysis Report',
          date: '2025-10-08',
          type: 'Financial',
          pages: 45,
          status: 'completed',
        },
        {
          title: 'Fraud Detection Summary',
          date: '2025-10-06',
          type: 'Security',
          pages: 23,
          status: 'completed',
        },
        {
          title: 'Operational Efficiency Report',
          date: '2025-10-05',
          type: 'Operations',
          pages: 38,
          status: 'draft',
        },
        {
          title: 'Customer Insights Report',
          date: '2025-10-03',
          type: 'Analytics',
          pages: 31,
          status: 'completed',
        },
        {
          title: 'Data Quality Assessment',
          date: '2025-10-01',
          type: 'Quality',
          pages: 19,
          status: 'completed',
        },
        {
          title: 'Predictive Analysis Report',
          date: '2025-09-28',
          type: 'Forecasting',
          pages: 42,
          status: 'completed',
        },
      ].map((report, idx) => (
        <div
          key={idx}
          className="bg-white rounded-xl shadow-md p-6 hover:shadow-xl transition-shadow cursor-pointer border border-gray-100"
        >
          <div className="flex items-start justify-between mb-3">
            <div className="w-10 h-10 bg-gray-100 rounded-xl flex items-center justify-center">
              <FileText className="w-5 h-5 text-gray-600" />
            </div>
            <span
              className={`px-2 py-1 rounded-full text-xs font-medium ${
                report.status === 'completed'
                  ? 'bg-green-100 text-green-800'
                  : 'bg-yellow-100 text-yellow-800'
              }`}
            >
              {report.status}
            </span>
          </div>
          <h3 className="text-base font-semibold text-gray-900 mb-2 truncate">
            {report.title}
          </h3>
          <div className="flex items-center justify-between text-xs text-gray-500 mb-4">
            <span>{report.type}</span>
            <span>{report.pages} pages</span>
          </div>
          <div className="flex items-center text-xs text-gray-500 mb-4">
            <Clock className="w-3 h-3 mr-1" />
            <span>{report.date}</span>
          </div>
          <div className="flex items-center space-x-2">
            <button className="flex-1 bg-blue-600 text-white px-3 py-2 rounded-lg text-xs font-medium hover:bg-blue-700 transition-colors flex items-center justify-center shadow-md">
              <Eye className="w-3 h-3 mr-1" />
              View
            </button>
            <button className="flex-1 border border-gray-300 text-gray-700 px-3 py-2 rounded-lg text-xs font-medium hover:bg-gray-50 transition-colors flex items-center justify-center shadow-md">
              <Download className="w-3 h-3 mr-1" />
              Export
            </button>
          </div>
        </div>
      ))}
    </div>
  </div>
);

export default ReportsView;
