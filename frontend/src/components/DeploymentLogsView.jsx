import React, { useState, useEffect } from 'react';
import {
  FileText,
  Search,
  Filter,
  RefreshCw,
  Calendar,
  User,
  Activity,
  Download,
} from 'lucide-react';
import adminService from '../services/adminService';

const DeploymentLogsView = () => {
  const [logs, setLogs] = useState([]);
  const [filteredLogs, setFilteredLogs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedOrg, setSelectedOrg] = useState('all');
  const [organizations, setOrganizations] = useState([]);
  const [error, setError] = useState('');
  const [pagination, setPagination] = useState({
    limit: 50,
    offset: 0,
  });

  useEffect(() => {
    fetchLogs();
    fetchOrganizations();
  }, []);

  useEffect(() => {
    filterLogs();
  }, [logs, searchTerm, selectedOrg]);

  const fetchLogs = async () => {
    setLoading(true);
    const token = localStorage.getItem('access_token');
    const result = await adminService.getDeploymentLogs(token, pagination);

    if (result.success) {
      setLogs(result.data.logs || []);
    } else {
      setError(result.error);
    }

    setLoading(false);
  };

  const fetchOrganizations = async () => {
    const token = localStorage.getItem('access_token');
    const result = await adminService.listClients(token);

    if (result.success) {
      setOrganizations(result.data.clients || []);
    }
  };

  const filterLogs = () => {
    let filtered = [...logs];

    if (selectedOrg !== 'all') {
      filtered = filtered.filter((log) => log.organization_id === parseInt(selectedOrg));
    }

    if (searchTerm) {
      const term = searchTerm.toLowerCase();
      filtered = filtered.filter(
        (log) =>
          log.action?.toLowerCase().includes(term) ||
          log.details?.toLowerCase().includes(term) ||
          log.performed_by?.toLowerCase().includes(term) ||
          log.organization_name?.toLowerCase().includes(term)
      );
    }

    setFilteredLogs(filtered);
  };

  const getActionColor = (action) => {
    const actionLower = action.toLowerCase();

    if (actionLower.includes('deploy') || actionLower.includes('activate') || actionLower.includes('reactivate')) {
      return 'bg-green-100 text-green-800';
    }
    if (actionLower.includes('suspend') || actionLower.includes('disable') || actionLower.includes('deactivate')) {
      return 'bg-red-100 text-red-800';
    }
    if (actionLower.includes('extend') || actionLower.includes('update')) {
      return 'bg-blue-100 text-blue-800';
    }
    return 'bg-gray-100 text-gray-800';
  };

  const exportLogs = () => {
    const csvContent = [
      ['Timestamp', 'Organization', 'Action', 'Details', 'Performed By'].join(','),
      ...filteredLogs.map((log) =>
        [
          new Date(log.created_at).toLocaleString(),
          log.organization_name || 'N/A',
          log.action,
          log.details,
          log.performed_by,
        ]
          .map((field) => `"${field}"`)
          .join(',')
      ),
    ].join('\n');

    const blob = new Blob([csvContent], { type: 'text/csv' });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `deployment_logs_${new Date().toISOString().split('T')[0]}.csv`;
    a.click();
    window.URL.revokeObjectURL(url);
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-96">
        <div className="w-12 h-12 border-4 border-blue-200 border-t-blue-600 rounded-full animate-spin"></div>
      </div>
    );
  }

  return (
    <div className="p-4 md:p-8">
      <div className="flex flex-col md:flex-row md:items-center md:justify-between mb-8">
        <div>
          <h1 className="text-3xl font-bold text-gray-900 mb-2">Deployment Logs</h1>
          <p className="text-gray-600">View all deployment and management activities</p>
        </div>
        <button
          onClick={exportLogs}
          className="mt-4 md:mt-0 bg-blue-600 text-white px-6 py-3 rounded-lg font-medium hover:bg-blue-700 transition-colors flex items-center gap-2"
        >
          <Download className="w-5 h-5" />
          Export CSV
        </button>
      </div>

      <div className="bg-white rounded-xl shadow-md border border-gray-200 mb-6">
        <div className="p-4 border-b border-gray-200">
          <div className="flex flex-col md:flex-row gap-4">
            <div className="flex-1 relative">
              <Search className="w-5 h-5 text-gray-400 absolute left-3 top-1/2 transform -translate-y-1/2" />
              <input
                type="text"
                placeholder="Search logs by action, details, or performer..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="w-full pl-10 pr-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
              />
            </div>

            <div className="flex items-center gap-2">
              <Filter className="w-5 h-5 text-gray-400" />
              <select
                value={selectedOrg}
                onChange={(e) => setSelectedOrg(e.target.value)}
                className="px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
              >
                <option value="all">All Organizations</option>
                {organizations.map((org) => (
                  <option key={org.id} value={org.id}>
                    {org.name}
                  </option>
                ))}
              </select>
            </div>

            <button
              onClick={fetchLogs}
              className="px-4 py-2 border border-gray-300 rounded-lg hover:bg-gray-50 transition-colors flex items-center gap-2"
            >
              <RefreshCw className="w-5 h-5" />
              Refresh
            </button>
          </div>
        </div>

        <div className="overflow-x-auto">
          {filteredLogs.length === 0 ? (
            <div className="px-6 py-12 text-center text-gray-500">
              No deployment logs found
            </div>
          ) : (
            <div className="divide-y divide-gray-200">
              {filteredLogs.map((log) => (
                <div key={log.id} className="px-6 py-4 hover:bg-gray-50 transition-colors">
                  <div className="flex items-start justify-between gap-4">
                    <div className="flex-1">
                      <div className="flex items-center gap-3 mb-2">
                        <span
                          className={`inline-flex items-center px-3 py-1 rounded-full text-xs font-medium ${getActionColor(
                            log.action
                          )}`}
                        >
                          <Activity className="w-3 h-3 mr-1" />
                          {log.action}
                        </span>
                        {log.organization_name && (
                          <span className="text-sm font-medium text-gray-900">
                            {log.organization_name}
                          </span>
                        )}
                      </div>
                      <p className="text-sm text-gray-600 mb-2">{log.details}</p>
                      <div className="flex items-center gap-4 text-xs text-gray-500">
                        <span className="flex items-center gap-1">
                          <User className="w-3 h-3" />
                          {log.performed_by}
                        </span>
                        <span className="flex items-center gap-1">
                          <Calendar className="w-3 h-3" />
                          {new Date(log.created_at).toLocaleString()}
                        </span>
                      </div>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="px-6 py-4 border-t border-gray-200 bg-gray-50">
          <p className="text-sm text-gray-600">
            Showing <span className="font-semibold">{filteredLogs.length}</span> of{' '}
            <span className="font-semibold">{logs.length}</span> logs
          </p>
        </div>
      </div>

      {error && (
        <div className="bg-red-50 border border-red-200 rounded-lg p-4">
          <p className="text-red-800">{error}</p>
        </div>
      )}
    </div>
  );
};

export default DeploymentLogsView;
