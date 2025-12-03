import React, { useState, useEffect } from 'react';
import {
  Users,
  UserPlus,
  MoreVertical,
  Mail,
  Shield,
  ShieldOff,
  Edit,
  Trash2,
  Loader2,
  AlertCircle,
  CheckCircle,
  X,
} from 'lucide-react';
import AddAnalystModal from './AddAnalystModal';
import EditAnalystModal from './EditAnalystModal';

const TeamView = () => {
  const [analysts, setAnalysts] = useState([]);
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [showAddModal, setShowAddModal] = useState(false);
  const [showEditModal, setShowEditModal] = useState(false);
  const [selectedAnalyst, setSelectedAnalyst] = useState(null);
  const [actionLoading, setActionLoading] = useState(false);
  const [successMessage, setSuccessMessage] = useState('');

  useEffect(() => {
    fetchAnalysts();
    fetchStats();
  }, []);

  const fetchAnalysts = async () => {
    try {
      const token = localStorage.getItem('access_token');
      const response = await fetch(
        'http://localhost:5003/api/v1/auth/analysts',
        {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      );

      const data = await response.json();

      if (response.ok) {
        setAnalysts(data.analysts);
      } else {
        setError(data.error || 'Failed to fetch analysts');
      }
    } catch (err) {
      setError('Failed to connect to server');
    } finally {
      setLoading(false);
    }
  };

  const fetchStats = async () => {
    try {
      const token = localStorage.getItem('access_token');
      const response = await fetch('http://localhost:5003/api/v1/auth/stats', {
        headers: {
          Authorization: `Bearer ${token}`,
        },
      });

      const data = await response.json();

      if (response.ok) {
        setStats(data);
      }
    } catch (err) {
      console.error('Failed to fetch stats:', err);
    }
  };

  const handleToggleStatus = async (analystId, currentStatus) => {
    setActionLoading(true);
    try {
      const token = localStorage.getItem('access_token');
      const response = await fetch(
        `http://localhost:5003/api/v1/auth/toggle-analyst-status/${analystId}`,
        {
          method: 'PATCH',
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      );

      const data = await response.json();

      if (response.ok) {
        setSuccessMessage(data.message);
        fetchAnalysts();
        fetchStats();
        setTimeout(() => setSuccessMessage(''), 3000);
      } else {
        setError(data.error || 'Failed to update analyst');
      }
    } catch (err) {
      setError('Failed to connect to server');
    } finally {
      setActionLoading(false);
    }
  };

  const handleDeleteAnalyst = async (analystId) => {
    if (!window.confirm('Are you sure you want to delete this analyst?')) {
      return;
    }

    setActionLoading(true);
    try {
      const token = localStorage.getItem('access_token');
      const response = await fetch(
        `http://localhost:5003/api/v1/auth/analysts/${analystId}`,
        {
          method: 'DELETE',
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      );

      const data = await response.json();

      if (response.ok) {
        setSuccessMessage(data.message);
        fetchAnalysts();
        fetchStats();
        setTimeout(() => setSuccessMessage(''), 3000);
      } else {
        setError(data.error || 'Failed to delete analyst');
      }
    } catch (err) {
      setError('Failed to connect to server');
    } finally {
      setActionLoading(false);
    }
  };

  const getAnalystInitials = (analyst) => {
    if (analyst.first_name && analyst.last_name) {
      return `${analyst.first_name[0]}${analyst.last_name[0]}`.toUpperCase();
    }
    return analyst.username?.substring(0, 2).toUpperCase() || 'AN';
  };

  const getAnalystDisplayName = (analyst) => {
    if (analyst.first_name && analyst.last_name) {
      return `${analyst.first_name} ${analyst.last_name}`;
    }
    return analyst.username;
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <Loader2 className="w-8 h-8 animate-spin text-blue-600" />
      </div>
    );
  }

  return (
    <div className="p-4 md:p-8">
      {/* Success Message */}
      {successMessage && (
        <div className="mb-6 p-4 bg-green-50 border border-green-200 rounded-lg flex items-center gap-3">
          <CheckCircle className="w-5 h-5 text-green-600" />
          <p className="text-sm text-green-800">{successMessage}</p>
          <button
            onClick={() => setSuccessMessage('')}
            className="ml-auto text-green-600 hover:text-green-800"
          >
            <X className="w-5 h-5" />
          </button>
        </div>
      )}

      {/* Error Message */}
      {error && (
        <div className="mb-6 p-4 bg-red-50 border border-red-200 rounded-lg flex items-center gap-3">
          <AlertCircle className="w-5 h-5 text-red-600" />
          <p className="text-sm text-red-800">{error}</p>
          <button
            onClick={() => setError('')}
            className="ml-auto text-red-600 hover:text-red-800"
          >
            <X className="w-5 h-5" />
          </button>
        </div>
      )}

      {/* Header */}
      <div className="mb-8 flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-gray-900 mb-2">
            Team Management
          </h1>
          <p className="text-gray-600">Manage analysts in your organization</p>
        </div>
        <button
          onClick={() => setShowAddModal(true)}
          className="bg-blue-600 text-white px-4 py-2 rounded-lg font-medium hover:bg-blue-700 transition-colors flex items-center shadow-lg"
        >
          <UserPlus className="w-4 h-4 mr-2" />
          Add Analyst
        </button>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
        <div className="bg-white rounded-xl shadow-lg p-6 border border-gray-100">
          <div className="text-3xl font-bold text-gray-900 mb-1">
            {stats?.total_analysts || 0}
          </div>
          <div className="text-sm text-gray-600">Total Analysts</div>
        </div>
        <div className="bg-white rounded-xl shadow-lg p-6 border border-gray-100">
          <div className="text-3xl font-bold text-green-600 mb-1">
            {stats?.active_analysts || 0}
          </div>
          <div className="text-sm text-gray-600">Active</div>
        </div>
        <div className="bg-white rounded-xl shadow-lg p-6 border border-gray-100">
          <div className="text-3xl font-bold text-gray-600 mb-1">
            {stats?.inactive_analysts || 0}
          </div>
          <div className="text-sm text-gray-600">Inactive</div>
        </div>
        <div className="bg-white rounded-xl shadow-lg p-6 border border-gray-100">
          <div className="text-3xl font-bold text-blue-600 mb-1">
            {stats?.license?.available_slots || 0}
          </div>
          <div className="text-sm text-gray-600">Available Slots</div>
        </div>
      </div>

      {/* Analysts List */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {analysts.map((analyst) => (
          <AnalystCard
            key={analyst.id}
            analyst={analyst}
            onToggleStatus={handleToggleStatus}
            onEdit={(a) => {
              setSelectedAnalyst(a);
              setShowEditModal(true);
            }}
            onDelete={handleDeleteAnalyst}
            actionLoading={actionLoading}
            getInitials={getAnalystInitials}
            getDisplayName={getAnalystDisplayName}
          />
        ))}
      </div>

      {/* Modals */}
      {showAddModal && (
        <AddAnalystModal
          onClose={() => setShowAddModal(false)}
          onSuccess={() => {
            setShowAddModal(false);
            fetchAnalysts();
            fetchStats();
            setSuccessMessage('Analyst added successfully');
            setTimeout(() => setSuccessMessage(''), 3000);
          }}
        />
      )}

      {showEditModal && selectedAnalyst && (
        <EditAnalystModal
          analyst={selectedAnalyst}
          onClose={() => {
            setShowEditModal(false);
            setSelectedAnalyst(null);
          }}
          onSuccess={() => {
            setShowEditModal(false);
            setSelectedAnalyst(null);
            fetchAnalysts();
            setSuccessMessage('Analyst updated successfully');
            setTimeout(() => setSuccessMessage(''), 3000);
          }}
        />
      )}
    </div>
  );
};

// Analyst Card Component
const AnalystCard = ({
  analyst,
  onToggleStatus,
  onEdit,
  onDelete,
  actionLoading,
  getInitials,
  getDisplayName,
}) => {
  const [showMenu, setShowMenu] = useState(false);

  return (
    <div className="bg-white rounded-xl shadow-lg p-6 hover:shadow-xl transition-shadow border border-gray-100">
      <div className="flex items-start justify-between mb-4">
        <div className="flex items-center">
          <div className="relative">
            <div
              className={`w-12 h-12 rounded-full flex items-center justify-center shadow-md ${
                analyst.is_active ? 'bg-blue-600' : 'bg-gray-400'
              }`}
            >
              <span className="text-white text-lg font-medium">
                {getInitials(analyst)}
              </span>
            </div>
            <span
              className={`absolute bottom-0 right-0 w-3 h-3 rounded-full border-2 border-white ${
                analyst.is_active ? 'bg-green-500' : 'bg-gray-400'
              }`}
            ></span>
          </div>
          <div className="ml-4">
            <h3 className="text-lg font-semibold text-gray-900">
              {getDisplayName(analyst)}
            </h3>
            <p className="text-sm text-gray-600 capitalize">{analyst.role}</p>
            <div className="flex items-center gap-1 mt-1">
              <Mail className="w-3 h-3 text-gray-400" />
              <p className="text-xs text-gray-500">{analyst.email}</p>
            </div>
          </div>
        </div>
        <div className="relative">
          <button
            onClick={() => setShowMenu(!showMenu)}
            className="text-gray-400 hover:text-gray-600 p-1 rounded-full hover:bg-gray-100"
          >
            <MoreVertical className="w-5 h-5" />
          </button>
          {showMenu && (
            <div className="absolute right-0 mt-2 w-48 bg-white rounded-lg shadow-lg border border-gray-200 py-2 z-10">
              <button
                onClick={() => {
                  onEdit(analyst);
                  setShowMenu(false);
                }}
                className="w-full px-4 py-2 text-left text-sm text-gray-700 hover:bg-gray-50 flex items-center gap-2"
              >
                <Edit className="w-4 h-4" />
                Edit Details
              </button>
              <button
                onClick={() => {
                  onToggleStatus(analyst.id, analyst.is_active);
                  setShowMenu(false);
                }}
                disabled={actionLoading}
                className="w-full px-4 py-2 text-left text-sm text-gray-700 hover:bg-gray-50 flex items-center gap-2"
              >
                {analyst.is_active ? (
                  <>
                    <ShieldOff className="w-4 h-4" />
                    Deactivate
                  </>
                ) : (
                  <>
                    <Shield className="w-4 h-4" />
                    Activate
                  </>
                )}
              </button>
              <button
                onClick={() => {
                  onDelete(analyst.id);
                  setShowMenu(false);
                }}
                disabled={actionLoading}
                className="w-full px-4 py-2 text-left text-sm text-red-600 hover:bg-red-50 flex items-center gap-2"
              >
                <Trash2 className="w-4 h-4" />
                Delete
              </button>
            </div>
          )}
        </div>
      </div>

      <div className="space-y-2">
        <div className="flex items-center justify-between text-sm">
          <span className="text-gray-600">Status</span>
          <span
            className={`px-2 py-1 rounded-full text-xs font-medium ${
              analyst.is_active
                ? 'bg-green-100 text-green-700'
                : 'bg-gray-100 text-gray-700'
            }`}
          >
            {analyst.is_active ? 'Active' : 'Inactive'}
          </span>
        </div>
        {analyst.last_login && (
          <div className="flex items-center justify-between text-sm">
            <span className="text-gray-600">Last Login</span>
            <span className="text-gray-900">
              {new Date(analyst.last_login).toLocaleDateString()}
            </span>
          </div>
        )}
        <div className="flex items-center justify-between text-sm">
          <span className="text-gray-600">Created</span>
          <span className="text-gray-900">
            {new Date(analyst.created_at).toLocaleDateString()}
          </span>
        </div>
      </div>
    </div>
  );
};

export default TeamView;
