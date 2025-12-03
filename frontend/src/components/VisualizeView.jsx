import React from 'react';
import { BarChart3, Lightbulb, } from 'lucide-react';

const VisualizeView = () => (
  <div className="p-4 md:p-8">
    <h1 className="text-3xl font-bold text-gray-900 mb-6">
      Data Visualization Lab
    </h1>
    <p className="text-gray-600 mb-8">
      Interactive charts and dashboards for exploring data.
    </p>

    <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
      {/* Chart 1: Sales Performance */}
      <div className="bg-white rounded-xl shadow-lg p-6 border border-gray-100 lg:col-span-2">
        <h2 className="text-xl font-bold text-gray-900 mb-4">
          Sales Performance (YTD)
        </h2>
        <div className="aspect-video bg-gray-50 flex items-center justify-center rounded-lg h-80">
          <BarChart3 className="w-12 h-12 text-gray-300" />
          <p className="text-gray-500 ml-3">
            Placeholder: Bar Chart of Monthly Revenue
          </p>
        </div>
        <div className="mt-4 flex justify-between text-sm text-gray-600">
          <p>
            Total Revenue:{' '}
            <span className="font-semibold text-green-600">$1.2M</span>
          </p>
          <p>
            Target: <span className="font-semibold">$1.5M</span>
          </p>
        </div>
      </div>

      {/* Chart 2: User Activity */}
      <div className="bg-white rounded-xl shadow-lg p-6 border border-gray-100">
        <h2 className="text-xl font-bold text-gray-900 mb-4">
          Active Users Trend
        </h2>
        <div className="aspect-square bg-gray-50 flex items-center justify-center rounded-lg h-80">
          <Lightbulb className="w-12 h-12 text-gray-300" />
          <p className="text-gray-500 ml-3">
            Placeholder: Line Chart of Daily Logins
          </p>
        </div>
      </div>

      {/* Control Panel */}
      <div className="lg:col-span-3 bg-white rounded-xl shadow-lg p-6 border border-gray-100">
        <h2 className="text-xl font-bold text-gray-900 mb-4">
          Visualization Controls
        </h2>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Select Dataset
            </label>
            <select className="w-full px-3 py-2 border border-gray-300 rounded-lg">
              <option>Sales Data</option>
              <option>Inventory Logs</option>
              <option>Customer Feedback</option>
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Chart Type
            </label>
            <select className="w-full px-3 py-2 border border-gray-300 rounded-lg">
              <option>Bar Chart</option>
              <option>Line Graph</option>
              <option>Scatter Plot</option>
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Time Period
            </label>
            <input
              type="date"
              className="w-full px-3 py-2 border border-gray-300 rounded-lg"
              defaultValue="2025-10-01"
            />
          </div>
        </div>
        <button className="mt-6 bg-green-600 text-white px-6 py-2 rounded-lg font-medium hover:bg-green-700 transition-colors">
          Generate Visualization
        </button>
      </div>
    </div>
  </div>
);

export default VisualizeView;
