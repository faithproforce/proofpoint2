import React, { useState, useEffect } from 'react';
import {
  ArrowLeft,
  Building2,
  Mail,
  Phone,
  MapPin,
  Calendar,
  Shield,
  Users,
  FileText,
  Power,
  PlusCircle,
  AlertTriangle,
  RefreshCw,
} from 'lucide-react';
import adminService from '../services/adminService';

const ClientDetailsView = ({ client, onBack }) => {
  const [clientData, setClientData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [showExtendModal, setShowExtendModal] = useState(false);
  const [extendMonths, setExtendMonths] = useState(12);

  useEffect(() => {
    if (client && client.id) {
      fetchClientDetails();
    }
  }, [client]);

  const fetchClientDetails = async () => {
    setLoading(true);
    setError('');

    const token = localStorage.getItem('access_token');
    const result = await adminService.getClientDetails(token, client.id);

    if (result.success) {
      setClientData(result.data);
    } else {
      setError(result.error || 'Failed to load client details');
    }

    setLoading(false);
  };

  const handleToggleStatus = async () => {
    const token = localStorage.getItem('access_token');
    const result = await adminService.toggleClientStatus(token, client.id);

    if (result.success) {
      fetchClientDetails();
    } else {
      alert(`Error: ${result.error}`);
    }
  };

  const handleExtendLicense = async () => {
    const token = localStorage.getItem('access_token');
    const result = await adminService.extendLicense(
      token,
      client.id,
      extendMonths
    );

    if (result.success) {
      setShowExtendModal(false);
      fetchClientDetails();
      alert(`License extended by ${extendMonths} months successfully`);
    } else {
      alert(`Error: ${result.error}`);
    }
  };

  const handleSuspendLicense = async () => {
    if (
      !window.confirm(
        'Are you sure you want to suspend this license? The organization will be deactivated.'
      )
    ) {
      return;
    }

    const token = localStorage.getItem('access_token');
    const result = await adminService.suspendLicense(token, client.id);

    if (result.success) {
      fetchClientDetails();
      alert('License suspended successfully');
    } else {
      alert(`Error: ${result.error}`);
    }
  };

  const handleReactivateLicense = async () => {
    const token = localStorage.getItem('access_token');
    const result = await adminService.reactivateLicense(token, client.id);

    if (result.success) {
      fetchClientDetails();
      alert('License reactivated successfully');
    } else {
      alert(`Error: ${result.error}`);
    }
  };

  if (loading) {
    return (
      <div className="p-4 md:p-8">
        <button
          onClick={onBack}
          className="mb-6 flex items-center gap-2 text-blue-600 hover:text-blue-700 font-medium"
        >
          <ArrowLeft className="w-5 h-5" />
          Back to Clients
        </button>
        <div className="flex items-center justify-center h-96">
          <div className="text-center">
            <div className="w-12 h-12 border-4 border-blue-200 border-t-blue-600 rounded-full animate-spin mx-auto mb-4"></div>
            <p className="text-gray-600">Loading client details...</p>
          </div>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="p-4 md:p-8">
        <button
          onClick={onBack}
          className="mb-4 flex items-center gap-2 text-blue-600 hover:text-blue-700"
        >
          <ArrowLeft className="w-5 h-5" />
          Back to Clients
        </button>
        <div className="bg-red-50 border border-red-200 rounded-lg p-6 flex items-start gap-3">
          <AlertTriangle className="w-5 h-5 text-red-600 flex-shrink-0 mt-0.5" />
          <div>
            <h3 className="font-semibold text-red-900 mb-1">Error Loading Client</h3>
            <p className="text-sm text-red-800">{error}</p>
            <button
              onClick={fetchClientDetails}
              className="mt-3 px-4 py-2 bg-red-600 text-white rounded-lg text-sm hover:bg-red-700 flex items-center gap-2"
            >
              <RefreshCw className="w-4 h-4" />
              Retry
            </button>
          </div>
        </div>
      </div>
    );
  }

  if (!clientData) {
    return (
      <div className="p-4 md:p-8">
        <button
          onClick={onBack}
          className="mb-4 flex items-center gap-2 text-blue-600 hover:text-blue-700"
        >
          <ArrowLeft className="w-5 h-5" />
          Back to Clients
        </button>
        <div className="bg-gray-50 border border-gray-200 rounded-lg p-6 text-center">
          <p className="text-gray-600">No client data available</p>
        </div>
      </div>
    );
  }

  const org = clientData.organization;
  const license = clientData.license;
  const users = clientData.users || [];
  const stats = clientData.statistics || {};

  return (
    <div className="p-4 md:p-8">
      <button
        onClick={onBack}
        className="mb-6 flex items-center gap-2 text-blue-600 hover:text-blue-700 font-medium"
      >
        <ArrowLeft className="w-5 h-5" />
        Back to Clients
      </button>

      {/* Organization Header */}
      <div className="bg-white rounded-xl shadow-md border border-gray-200 p-6 mb-6">
        <div className="flex flex-col md:flex-row md:items-start md:justify-between gap-4">
          <div className="flex items-start gap-4">
            <div className="w-16 h-16 bg-blue-100 rounded-xl flex items-center justify-center flex-shrink-0">
              <Building2 className="w-8 h-8 text-blue-600" />
            </div>
            <div>
              <h1 className="text-3xl font-bold text-gray-900 mb-2">
                {org.name}
              </h1>
              <div className="flex items-center gap-4 text-sm text-gray-600 flex-wrap">
                <span className="flex items-center gap-1">
                  <Calendar className="w-4 h-4" />
                  Created: {new Date(org.created_at).toLocaleDateString()}
                </span>
                <span
                  className={`inline-flex items-center px-3 py-1 rounded-full text-xs font-medium ${
                    org.is_active
                      ? 'bg-green-100 text-green-800'
                      : 'bg-red-100 text-red-800'
                  }`}
                >
                  {org.is_active ? 'Active' : 'Inactive'}
                </span>
              </div>
            </div>
          </div>

          <div className="flex gap-2">
            <button
              onClick={handleToggleStatus}
              className={`px-4 py-2 rounded-lg font-medium transition-colors flex items-center gap-2 ${
                org.is_active
                  ? 'bg-red-50 text-red-600 hover:bg-red-100'
                  : 'bg-green-50 text-green-600 hover:bg-green-100'
              }`}
            >
              <Power className="w-4 h-4" />
              {org.is_active ? 'Deactivate' : 'Activate'}
            </button>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mt-6">
          <div className="flex items-center gap-3 p-4 bg-gray-50 rounded-lg">
            <Mail className="w-5 h-5 text-gray-400 flex-shrink-0" />
            <div className="min-w-0">
              <p className="text-xs text-gray-500">Contact Email</p>
              <p className="text-sm font-medium text-gray-900 truncate">
                {org.contact_email}
              </p>
            </div>
          </div>

          {org.contact_phone && (
            <div className="flex items-center gap-3 p-4 bg-gray-50 rounded-lg">
              <Phone className="w-5 h-5 text-gray-400 flex-shrink-0" />
              <div>
                <p className="text-xs text-gray-500">Contact Phone</p>
                <p className="text-sm font-medium text-gray-900">
                  {org.contact_phone}
                </p>
              </div>
            </div>
          )}

          {org.address && (
            <div className="flex items-center gap-3 p-4 bg-gray-50 rounded-lg">
              <MapPin className="w-5 h-5 text-gray-400 flex-shrink-0" />
              <div className="min-w-0">
                <p className="text-xs text-gray-500">Address</p>
                <p className="text-sm font-medium text-gray-900 truncate">
                  {org.address}
                </p>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Statistics Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-6">
        <div className="bg-white rounded-xl shadow-md border border-gray-200 p-6">
          <div className="flex items-center gap-3 mb-2">
            <Users className="w-5 h-5 text-blue-600" />
            <h3 className="font-semibold text-gray-900">Users</h3>
          </div>
          <p className="text-3xl font-bold text-gray-900">
            {stats.active_users || 0}
          </p>
          <p className="text-sm text-gray-500 mt-1">
            {stats.total_users || 0} total (
            {(stats.total_users || 0) - (stats.active_users || 0)} inactive)
          </p>
        </div>

        <div className="bg-white rounded-xl shadow-md border border-gray-200 p-6">
          <div className="flex items-center gap-3 mb-2">
            <FileText className="w-5 h-5 text-green-600" />
            <h3 className="font-semibold text-gray-900">Statements</h3>
          </div>
          <p className="text-3xl font-bold text-gray-900">
            {stats.total_statements || 0}
          </p>
          <p className="text-sm text-gray-500 mt-1">Total processed</p>
        </div>

        <div className="bg-white rounded-xl shadow-md border border-gray-200 p-6">
          <div className="flex items-center gap-3 mb-2">
            <Shield className="w-5 h-5 text-purple-600" />
            <h3 className="font-semibold text-gray-900">License Status</h3>
          </div>
          {license ? (
            <>
              <p
                className={`text-3xl font-bold ${
                  license.status === 'active'
                    ? 'text-green-600'
                    : 'text-red-600'
                }`}
              >
                {license.status.toUpperCase()}
              </p>
              <p className="text-sm text-gray-500 mt-1">
                {license.current_users}/{license.max_users} users
              </p>
            </>
          ) : (
            <p className="text-lg text-gray-500">No active license</p>
          )}
        </div>
      </div>

      {/* License Details */}
      {license && (
        <div className="bg-white rounded-xl shadow-md border border-gray-200 p-6 mb-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-xl font-bold text-gray-900">
              License Information
            </h2>
            <div className="flex gap-2">
              {license.status === 'active' ? (
                <>
                  <button
                    onClick={() => setShowExtendModal(true)}
                    className="px-4 py-2 bg-blue-50 text-blue-600 rounded-lg font-medium hover:bg-blue-100 transition-colors flex items-center gap-2"
                  >
                    <PlusCircle className="w-4 h-4" />
                    Extend
                  </button>
                  <button
                    onClick={handleSuspendLicense}
                    className="px-4 py-2 bg-red-50 text-red-600 rounded-lg font-medium hover:bg-red-100 transition-colors flex items-center gap-2"
                  >
                    <AlertTriangle className="w-4 h-4" />
                    Suspend
                  </button>
                </>
              ) : (
                <button
                  onClick={handleReactivateLicense}
                  className="px-4 py-2 bg-green-50 text-green-600 rounded-lg font-medium hover:bg-green-100 transition-colors"
                >
                  Reactivate License
                </button>
              )}
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            <div className="p-4 bg-gray-50 rounded-lg">
              <p className="text-xs text-gray-500 mb-1">License Key</p>
              <p className="text-sm font-mono font-medium text-gray-900 break-all">
                {license.license_key}
              </p>
            </div>

            <div className="p-4 bg-gray-50 rounded-lg">
              <p className="text-xs text-gray-500 mb-1">Start Date</p>
              <p className="text-sm font-medium text-gray-900">
                {new Date(license.start_date).toLocaleDateString()}
              </p>
            </div>

            <div className="p-4 bg-gray-50 rounded-lg">
              <p className="text-xs text-gray-500 mb-1">End Date</p>
              <p className="text-sm font-medium text-gray-900">
                {new Date(license.end_date).toLocaleDateString()}
              </p>
            </div>

            <div className="p-4 bg-gray-50 rounded-lg">
              <p className="text-xs text-gray-500 mb-1">User Limit</p>
              <p className="text-sm font-medium text-gray-900">
                {license.current_users} / {license.max_users}
              </p>
            </div>
          </div>
        </div>
      )}

      {/* Users List */}
      <div className="bg-white rounded-xl shadow-md border border-gray-200 p-6">
        <h2 className="text-xl font-bold text-gray-900 mb-4">
          Users ({users.length})
        </h2>

        {users.length === 0 ? (
          <p className="text-center text-gray-500 py-8">No users found</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead className="bg-gray-50">
                <tr>
                  <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                    User
                  </th>
                  <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                    Email
                  </th>
                  <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                    Role
                  </th>
                  <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                    Status
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-200">
                {users.map((user) => (
                  <tr key={user.id} className="hover:bg-gray-50">
                    <td className="px-4 py-3">
                      <div>
                        <p className="font-medium text-gray-900">
                          {user.first_name} {user.last_name}
                        </p>
                        <p className="text-xs text-gray-500">
                          @{user.username}
                        </p>
                      </div>
                    </td>
                    <td className="px-4 py-3 text-sm text-gray-600">
                      {user.email}
                    </td>
                    <td className="px-4 py-3">
                      <span className="inline-flex items-center px-2 py-1 rounded-full text-xs font-medium bg-blue-100 text-blue-800 capitalize">
                        {user.role}
                      </span>
                    </td>
                    <td className="px-4 py-3">
                      <span
                        className={`inline-flex items-center px-2 py-1 rounded-full text-xs font-medium ${
                          user.is_active
                            ? 'bg-green-100 text-green-800'
                            : 'bg-red-100 text-red-800'
                        }`}
                      >
                        {user.is_active ? 'Active' : 'Inactive'}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Extend License Modal */}
      {showExtendModal && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
          <div className="bg-white rounded-xl shadow-2xl max-w-md w-full p-6">
            <h3 className="text-xl font-bold text-gray-900 mb-4">
              Extend License
            </h3>
            <p className="text-gray-600 mb-6">
              Current expiry: {new Date(license.end_date).toLocaleDateString()}
            </p>

            <div className="mb-6">
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Additional Months
              </label>
              <input
                type="number"
                value={extendMonths}
                onChange={(e) => setExtendMonths(parseInt(e.target.value) || 1)}
                min="1"
                max="60"
                className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
              />
              <p className="text-xs text-gray-500 mt-2">
                New expiry date:{' '}
                {new Date(
                  new Date(license.end_date).setMonth(
                    new Date(license.end_date).getMonth() + (extendMonths || 0)
                  )
                ).toLocaleDateString()}
              </p>
            </div>

            <div className="flex gap-3">
              <button
                onClick={() => setShowExtendModal(false)}
                className="flex-1 px-4 py-2 border border-gray-300 text-gray-700 rounded-lg font-medium hover:bg-gray-50"
              >
                Cancel
              </button>
              <button
                onClick={handleExtendLicense}
                className="flex-1 px-4 py-2 bg-blue-600 text-white rounded-lg font-medium hover:bg-blue-700"
              >
                Extend License
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default ClientDetailsView;
