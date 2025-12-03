const API_BASE_URL = 'http://localhost:5003';

class AdminService {
  getAuthHeaders(token) {
    return {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${token}`,
    };
  }

  async superAdminLogin(email, password) {
    try {
      const response = await fetch(`${API_BASE_URL}/api/v1/admin/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, password }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.error || 'Login failed');
      }

      return { success: true, data };
    } catch (error) {
      return { success: false, error: error.message };
    }
  }

  async deployClient(token, clientData) {
    try {
      const response = await fetch(`${API_BASE_URL}/api/v1/admin/deploy-client`, {
        method: 'POST',
        headers: this.getAuthHeaders(token),
        body: JSON.stringify(clientData),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.error || 'Deployment failed');
      }

      return { success: true, data };
    } catch (error) {
      return { success: false, error: error.message };
    }
  }

  async listClients(token, status = null) {
    try {
      const url = status
        ? `${API_BASE_URL}/api/v1/admin/clients?status=${status}`
        : `${API_BASE_URL}/api/v1/admin/clients`;

      const response = await fetch(url, {
        method: 'GET',
        headers: this.getAuthHeaders(token),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.error || 'Failed to fetch clients');
      }

      return { success: true, data };
    } catch (error) {
      return { success: false, error: error.message };
    }
  }

  async getClientDetails(token, clientId) {
    try {
      const response = await fetch(`${API_BASE_URL}/api/v1/admin/clients/${clientId}`, {
        method: 'GET',
        headers: this.getAuthHeaders(token),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.error || 'Failed to fetch client details');
      }

      return { success: true, data };
    } catch (error) {
      return { success: false, error: error.message };
    }
  }

  async toggleClientStatus(token, clientId, adminEmail) {
    try {
      const response = await fetch(`${API_BASE_URL}/api/v1/admin/clients/${clientId}/toggle`, {
        method: 'PATCH',
        headers: {
          ...this.getAuthHeaders(token),
          'X-Admin-Email': adminEmail,
        },
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.error || 'Failed to toggle client status');
      }

      return { success: true, data };
    } catch (error) {
      return { success: false, error: error.message };
    }
  }

  async extendLicense(token, clientId, months, adminEmail) {
    try {
      const response = await fetch(`${API_BASE_URL}/api/v1/admin/clients/${clientId}/extend-license`, {
        method: 'POST',
        headers: {
          ...this.getAuthHeaders(token),
          'X-Admin-Email': adminEmail,
        },
        body: JSON.stringify({ months }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.error || 'Failed to extend license');
      }

      return { success: true, data };
    } catch (error) {
      return { success: false, error: error.message };
    }
  }

  async suspendLicense(token, clientId) {
    try {
      const response = await fetch(`${API_BASE_URL}/api/v1/admin/clients/${clientId}/license/suspend`, {
        method: 'PATCH',
        headers: this.getAuthHeaders(token),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.error || 'Failed to suspend license');
      }

      return { success: true, data };
    } catch (error) {
      return { success: false, error: error.message };
    }
  }

  async reactivateLicense(token, clientId) {
    try {
      const response = await fetch(`${API_BASE_URL}/api/v1/admin/clients/${clientId}/license/reactivate`, {
        method: 'PATCH',
        headers: this.getAuthHeaders(token),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.error || 'Failed to reactivate license');
      }

      return { success: true, data };
    } catch (error) {
      return { success: false, error: error.message };
    }
  }

  async getDashboardStats(token) {
    try {
      const response = await fetch(`${API_BASE_URL}/api/v1/admin/dashboard/stats`, {
        method: 'GET',
        headers: this.getAuthHeaders(token),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.error || 'Failed to fetch dashboard stats');
      }

      return { success: true, data };
    } catch (error) {
      return { success: false, error: error.message };
    }
  }

  async getDeploymentLogs(token, params = {}) {
    try {
      const queryParams = new URLSearchParams();
      if (params.limit) queryParams.append('limit', params.limit);
      if (params.offset) queryParams.append('offset', params.offset);
      if (params.organization_id) queryParams.append('organization_id', params.organization_id);

      const url = `${API_BASE_URL}/api/v1/admin/logs/deployments?${queryParams.toString()}`;

      const response = await fetch(url, {
        method: 'GET',
        headers: this.getAuthHeaders(token),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.error || 'Failed to fetch deployment logs');
      }

      return { success: true, data };
    } catch (error) {
      return { success: false, error: error.message };
    }
  }

  async listAllUsers(token, filters = {}) {
    try {
      const queryParams = new URLSearchParams();
      if (filters.role) queryParams.append('role', filters.role);
      if (filters.active !== undefined) queryParams.append('active', filters.active);

      const url = `${API_BASE_URL}/api/v1/admin/users?${queryParams.toString()}`;

      const response = await fetch(url, {
        method: 'GET',
        headers: this.getAuthHeaders(token),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.error || 'Failed to fetch users');
      }

      return { success: true, data };
    } catch (error) {
      return { success: false, error: error.message };
    }
  }

  async toggleUserStatus(token, userId) {
    try {
      const response = await fetch(`${API_BASE_URL}/api/v1/admin/users/${userId}/toggle`, {
        method: 'PATCH',
        headers: this.getAuthHeaders(token),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.error || 'Failed to toggle user status');
      }

      return { success: true, data };
    } catch (error) {
      return { success: false, error: error.message };
    }
  }

  async listClientLicenses(token, clientId) {
    try {
      const response = await fetch(`${API_BASE_URL}/api/v1/admin/clients/${clientId}/licenses`, {
        method: 'GET',
        headers: this.getAuthHeaders(token),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.error || 'Failed to fetch client licenses');
      }

      return { success: true, data };
    } catch (error) {
      return { success: false, error: error.message };
    }
  }
}

export default new AdminService();
