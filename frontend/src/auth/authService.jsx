// API Configuration
const API_BASE_URL = 'http://localhost:5003/api/v1';

// API Service
const apiService = {
  login: async (email, password) => {
    // Step 1: Try super admin login first
    try {
      const superAdminResponse = await fetch(`${API_BASE_URL}/admin/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, password }),
      });

      const superAdminData = await superAdminResponse.json();

      // If super admin login succeeds
      if (superAdminResponse.ok && superAdminData.access_token) {
        console.log('✅ Logged in as Super Admin');

        return {
          success: true,
          user: {
            ...superAdminData.super_admin,
            role: 'super_admin',
            userType: 'super_admin', // Flag for frontend to know user type
          },
          tokens: {
            access_token: superAdminData.access_token,
            token_type: superAdminData.token_type,
          },
          organization_info: null, // Super admin has no organization
        };
      }
    } catch (superAdminError) {
      // Super admin login failed - that's okay, try regular user
      console.log('ℹ️ Not a super admin, trying regular user login...');
    }

    // Step 2: Try regular user (admin/analyst) login
    try {
      const userResponse = await fetch(`${API_BASE_URL}/auth/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, password }),
      });

      const userData = await userResponse.json();

      // If regular user login succeeds
      if (userResponse.ok && userData.tokens) {
        console.log(`✅ Logged in as ${userData.user.role}`);

        return {
          success: true,
          user: {
            ...userData.user,
            userType: 'regular', // Flag for frontend
          },
          tokens: userData.tokens,
          organization_info: userData.organization_info || null,
        };
      }

      // If we get here, login failed
      return {
        success: false,
        error: userData.error || 'Invalid credentials',
      };
    } catch (userError) {
      // Network error or backend down
      return {
        success: false,
        error: 'Connection error. Please check if the backend is running.',
      };
    }
  },

  /**
   * Logout function (works for both super admin and regular users)
   */
  logout: async (token, userType = 'regular') => {
    try {
      // Super admins don't have a logout endpoint in current implementation
      // Just clear tokens client-side
      if (userType === 'super_admin') {
        return { success: true };
      }

      // Regular users
      const response = await fetch(`${API_BASE_URL}/auth/logout`, {
        method: 'POST',
        headers: {
          Authorization: `Bearer ${token}`,
          'Content-Type': 'application/json',
        },
      });

      const data = await response.json();
      return { success: response.ok, ...data };
    } catch (error) {
      console.error('Logout error:', error);
      // Even if API call fails, clear local tokens
      return { success: true };
    }
  },

  /**
   * Get current user info (only for regular users)
   */
  getCurrentUser: async (token) => {
    try {
      const response = await fetch(`${API_BASE_URL}/auth/me`, {
        headers: { Authorization: `Bearer ${token}` },
      });

      const data = await response.json();

      if (response.ok) {
        return { success: true, ...data };
      }

      return { success: false, error: data.error };
    } catch (error) {
      return { success: false, error: 'Failed to get user info' };
    }
  },

  /**
   * Refresh access token (only for regular users)
   */
  refreshToken: async (refreshToken) => {
    try {
      const response = await fetch(`${API_BASE_URL}/auth/refresh`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ refresh_token: refreshToken }),
      });

      const data = await response.json();

      if (response.ok) {
        return { success: true, ...data };
      }

      return { success: false, error: data.error };
    } catch (error) {
      return { success: false, error: 'Failed to refresh token' };
    }
  },

  /**
   * Helper to check if user is super admin
   */
  isSuperAdmin: (user) => {
    return user && user.userType === 'super_admin';
  },

  /**
   * Helper to check if user is organization admin
   */
  isAdmin: (user) => {
    return user && user.role === 'admin' && user.userType === 'regular';
  },

  /**
   * Helper to check if user is analyst
   */
  isAnalyst: (user) => {
    return user && user.role === 'analyst' && user.userType === 'regular';
  },

  /**
   * Helper to get stored user type from localStorage
   */
  getStoredUserType: () => {
    return localStorage.getItem('user_type') || 'regular';
  },

  /**
   * Helper to get stored user info from localStorage
   */
  getStoredUser: () => {
    const userInfo = localStorage.getItem('user_info');
    if (userInfo) {
      try {
        return JSON.parse(userInfo);
      } catch (e) {
        return null;
      }
    }
    return null;
  },
};

export default apiService;
