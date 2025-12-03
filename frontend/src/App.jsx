import React, { useState, useMemo, useEffect, useCallback } from 'react';
// Regular user components
import DashboardListView from './components/DashboardView';
import TransactionAnalysisView from './components/TransactionAnalysisView';
import InsightsView from './components/InsightsView';
import VisualizeView from './components/VisualizeView';
import UploadView from './components/UploadView';
import ReportsView from './components/ReportsView';
import TeamView from './components/TeamView';
import SettingsView from './components/SettingsView';
import ChatbotWidget from './components/ChatbotWidget';
import LoginPage from './components/LoginPage';

// Super Admin components
import SuperAdminDashboard from './components/SuperAdminDashboard';
import ClientsManagementView from './components/ClientsManagementView';
import UsersManagementView from './components/UsersManagementView';
import DeploymentLogsView from './components/DeploymentLogsView';
import ClientDetailsView from './components/ClientDetailsView';
import DeployClientModal from './components/DeployClientModal';

import ChangePasswordModal from './components/ChangePasswordModal';
import apiService from './auth/authService';
import {
  LayoutDashboard,
  BarChart3,
  FileText,
  Users,
  Settings,
  Search,
  Bell,
  ChevronDown,
  Lightbulb,
  UploadCloud,
  Menu,
  X,
  Zap,
  LogOut,
  UserCog,
  Building2,
  FileStack,
  Shield,
  Key,
} from 'lucide-react';

export default function App() {
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [currentUser, setCurrentUser] = useState(null);
  const [organizationInfo, setOrganizationInfo] = useState(null);
  const [activeView, setActiveView] = useState('dashboard');
  const [isSidebarOpen, setIsSidebarOpen] = useState(false);
  const [selectedDataset, setSelectedDataset] = useState(null);
  const [inAnalysisView, setInAnalysisView] = useState(false);
  const [showUserMenu, setShowUserMenu] = useState(false);
  const [showChangePasswordModal, setShowChangePasswordModal] = useState(false);

  // Super Admin specific states
  const [selectedClient, setSelectedClient] = useState(null);
  const [showDeployModal, setShowDeployModal] = useState(false);

  const handleLogout = useCallback(async () => {
    const token = localStorage.getItem('access_token');
    const userType = localStorage.getItem('user_type');

    if (token) {
      try {
        await apiService.logout(token, userType);
      } catch (err) {
        console.error('API Logout error:', err);
      }
    }

    localStorage.removeItem('access_token');
    localStorage.removeItem('refresh_token');
    localStorage.removeItem('user_type');
    localStorage.removeItem('user_info');
    localStorage.removeItem('organization_info');
    localStorage.removeItem('super_admin_token');

    setIsAuthenticated(false);
    setCurrentUser(null);
    setOrganizationInfo(null);
    setSelectedDataset(null);
    setInAnalysisView(false);
    setSelectedClient(null);
    setActiveView('dashboard');
  }, []);

  const verifyToken = useCallback(
    async (token) => {
      const userType = localStorage.getItem('user_type');

      // Super admin doesn't have a /me endpoint, so we load from localStorage
      if (userType === 'super_admin') {
        const userInfo = localStorage.getItem('user_info');
        if (userInfo) {
          try {
            const user = JSON.parse(userInfo);
            setCurrentUser(user);
            setOrganizationInfo(null);
            setIsAuthenticated(true);
            return;
          } catch (err) {
            handleLogout();
            return;
          }
        }
      }

      // Regular user - verify with backend
      try {
        const result = await apiService.getCurrentUser(token);
        if (result.user) {
          setCurrentUser(result.user);
          setOrganizationInfo(result.organization_info);
          setIsAuthenticated(true);
        } else {
          handleLogout();
        }
      } catch (err) {
        handleLogout();
      }
    },
    [handleLogout]
  );

  useEffect(() => {
    const token = localStorage.getItem('access_token');
    if (token) {
      verifyToken(token);
    }
  }, [verifyToken]);

  const handleLoginSuccess = (user, orgInfo) => {
    setCurrentUser(user);
    setOrganizationInfo(orgInfo);
    setIsAuthenticated(true);
  };

  const isSuperAdmin = useMemo(() => {
    return currentUser?.userType === 'super_admin';
  }, [currentUser]);

  const links = useMemo(() => {
    // Super Admin gets different navigation
    if (isSuperAdmin) {
      return [
        { name: 'Dashboard', key: 'super-dashboard', icon: LayoutDashboard },
        { name: 'Clients', key: 'clients', icon: Building2 },
        { name: 'Users', key: 'users', icon: UserCog },
        { name: 'Deployment Logs', key: 'logs', icon: FileStack },
      ];
    }

    // Regular users - check if admin or analyst
    const isAdmin = currentUser?.role === 'admin';

    const baseLinks = [
      { name: 'Dashboard', key: 'dashboard', icon: LayoutDashboard },
      { name: 'Upload Data', key: 'upload', icon: UploadCloud },
      { name: 'Insights', key: 'insights', icon: Lightbulb },
      { name: 'Visualize', key: 'visualize', icon: BarChart3 },
      { name: 'Reports', key: 'reports', icon: FileText },
    ];

    // Only admins can see Team Management
    if (isAdmin) {
      baseLinks.push({ name: 'Team', key: 'team', icon: Users });
    }

    return baseLinks;
  }, [currentUser, isSuperAdmin]);

  const handleBackFromAnalysis = () => {
    setSelectedDataset(null);
    setInAnalysisView(false);
    setActiveView('dashboard');
  };

  const handleSelectDataset = (dataset) => {
    setSelectedDataset(dataset);
    setInAnalysisView(true);
    if (window.innerWidth < 768) {
      setIsSidebarOpen(false);
    }
  };

  const handleUploadComplete = (dataset) => {
    console.log('🎯 Upload complete, dataset received:', dataset);
    setSelectedDataset(dataset);
    setInAnalysisView(true);
    setActiveView('dashboard');
  };

  const handleNavigation = (key) => {
    setActiveView(key);
    setSelectedDataset(null);
    setInAnalysisView(false);
    setSelectedClient(null);
    if (window.innerWidth < 768) {
      setIsSidebarOpen(false);
    }
  };

  const handleSelectClient = (client) => {
    setSelectedClient(client);
    setActiveView('client-details');
    if (window.innerWidth < 768) {
      setIsSidebarOpen(false);
    }
  };

  const handleBackFromClientDetails = () => {
    setSelectedClient(null);
    setActiveView('clients');
  };

  const handleDeployClient = () => {
    setShowDeployModal(true);
  };

  const handleDeploySuccess = () => {
    setShowDeployModal(false);
    // Refresh clients list if on clients view
    if (activeView === 'clients') {
      setActiveView('clients');
    }
  };

  const currentView = () => {
    // Handle analysis view for regular users
    if (inAnalysisView && selectedDataset) {
      return (
        <TransactionAnalysisView
          dataset={selectedDataset}
          onBack={handleBackFromAnalysis}
        />
      );
    }

    // Handle client details view for super admin
    if (selectedClient && activeView === 'client-details') {
      return (
        <ClientDetailsView
          client={selectedClient}
          onBack={handleBackFromClientDetails}
        />
      );
    }

    // Super Admin Views
    if (isSuperAdmin) {
      switch (activeView) {
        case 'super-dashboard':
          return <SuperAdminDashboard onDeployClient={handleDeployClient} />;
        case 'clients':
          return (
            <ClientsManagementView
              onSelectClient={handleSelectClient}
              onDeployClient={handleDeployClient}
            />
          );
        case 'users':
          return <UsersManagementView />;
        case 'logs':
          return <DeploymentLogsView />;
        case 'settings':
          return <SettingsView />;
        default:
          return <SuperAdminDashboard onDeployClient={handleDeployClient} />;
      }
    }

    // Regular User Views
    switch (activeView) {
      case 'upload':
        return <UploadView onNavigateToAnalysis={handleUploadComplete} />;
      case 'dashboard':
        return <DashboardListView onSelectDataset={handleSelectDataset} />;
      case 'insights':
        return <InsightsView />;
      case 'visualize':
        return <VisualizeView />;
      case 'reports':
        return <ReportsView />;
      case 'team':
        return <TeamView />;
      case 'settings':
        return <SettingsView />;
      default:
        return <DashboardListView onSelectDataset={handleSelectDataset} />;
    }
  };

  const SidebarLink = ({ link, isActive }) => (
    <button
      onClick={() => handleNavigation(link.key)}
      className={`flex items-center w-full px-4 py-3 rounded-xl transition-all duration-200 ${
        isActive
          ? 'bg-blue-600 text-white shadow-lg font-semibold'
          : 'text-gray-600 hover:bg-gray-100 hover:text-gray-900 font-medium'
      }`}
    >
      <link.icon className="w-5 h-5 mr-3" />
      <span className="text-sm">{link.name}</span>
    </button>
  );

  if (!isAuthenticated) {
    return <LoginPage onLoginSuccess={handleLoginSuccess} />;
  }

  const getUserInitials = () => {
    if (currentUser?.first_name && currentUser?.last_name) {
      return `${currentUser.first_name[0]}${currentUser.last_name[0]}`.toUpperCase();
    }
    return currentUser?.username?.substring(0, 2).toUpperCase() || 'U';
  };

  const getUserDisplayName = () => {
    if (currentUser?.first_name && currentUser?.last_name) {
      return `${currentUser.first_name} ${currentUser.last_name}`;
    }
    return currentUser?.username || 'User';
  };

  const getUserRoleDisplay = () => {
    if (isSuperAdmin) {
      return 'Super Admin';
    }
    if (currentUser?.role === 'admin') {
      return 'Administrator';
    }
    if (currentUser?.role === 'analyst') {
      return 'Analyst';
    }
    //return currentUser?.role || 'User';
  };

  const getPageTitle = () => {
    if (selectedClient && activeView === 'client-details') {
      return selectedClient.name || 'Client Details';
    }
    if (selectedDataset) {
      return 'Bank Statement Analysis';
    }

    const titleMap = {
      'super-dashboard': 'Dashboard',
      clients: 'Clients Management',
      users: 'Users Management',
      logs: 'Deployment Logs',
      'client-details': 'Client Details',
      dashboard: 'Dashboard',
      upload: 'Upload Data',
      insights: 'Insights',
      visualize: 'Visualize',
      reports: 'Reports',
      team: 'Team',
      settings: 'Settings',
    };

    return titleMap[activeView] || 'Dashboard';
  };

  return (
    <div className="flex h-screen bg-gray-50 font-sans antialiased">
      {/* Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 transform ${
          isSidebarOpen ? 'translate-x-0' : '-translate-x-full'
        } md:relative md:translate-x-0 transition duration-300 ease-in-out w-64 bg-white shadow-xl flex flex-col z-30 border-r border-gray-200`}
      >
        {/* Logo and Close Button */}
        <div className="flex items-center justify-between p-6 h-20 border-b border-gray-100">
          <div className="flex items-center">
            <Zap className="w-6 h-6 text-blue-600 mr-2" />
            <span className="text-xl font-extrabold text-gray-900 tracking-tight">
              Proofpoint
            </span>
          </div>
          <button
            onClick={() => setIsSidebarOpen(false)}
            className="md:hidden text-gray-500 hover:text-gray-900"
          >
            <X className="w-6 h-6" />
          </button>
        </div>

        {/* Organization Info - Only show for regular users */}
        {!isSuperAdmin && organizationInfo?.organization && (
          <div className="px-4 py-3 bg-blue-50 border-b border-blue-100">
            <p className="text-xs text-blue-600 font-medium uppercase tracking-wide mb-1">
              Organization
            </p>
            <p className="text-sm font-semibold text-gray-900 truncate">
              {organizationInfo.organization.name}
            </p>
          </div>
        )}

        {/* Super Admin Badge */}
        {isSuperAdmin && (
          <div className="px-4 py-3 bg-purple-50 border-b border-purple-100">
            <div className="flex items-center gap-2">
              <Shield className="w-5 h-5 text-purple-600" />
              <div>
                <p className="text-xs text-purple-600 font-medium uppercase tracking-wide">
                  Access Level
                </p>
                <p className="text-sm font-semibold text-gray-900">
                  Super Administrator
                </p>
              </div>
            </div>
          </div>
        )}

        {/* Navigation Links */}
        <nav className="flex-1 p-4 space-y-2 overflow-y-auto">
          {links.map((link) => (
            <SidebarLink
              key={link.key}
              link={link}
              isActive={
                activeView === link.key && !inAnalysisView && !selectedClient
              }
            />
          ))}
          <SidebarLink
            link={{ name: 'Settings', key: 'settings', icon: Settings }}
            isActive={activeView === 'settings'}
          />
        </nav>

        {/* License Status - Only show for regular users */}
        {!isSuperAdmin && organizationInfo?.license && (
          <div className="p-4 border-t border-gray-100">
            <div className="bg-gray-100 p-4 rounded-xl">
              <p className="text-sm font-semibold text-gray-900 mb-2">
                License Status
              </p>
              <div className="flex items-center text-xs text-green-600 mb-2">
                <span className="w-2 h-2 bg-green-500 rounded-full mr-2 animate-pulse"></span>
                {organizationInfo.license.status === 'active'
                  ? 'Active'
                  : organizationInfo.license.status}
              </div>
              <p className="text-xs text-gray-500">
                Expires:{' '}
                {new Date(
                  organizationInfo.license.expiry_date
                ).toLocaleDateString()}
              </p>
              <p className="text-xs text-gray-500">
                Users: {organizationInfo.license.current_users}/
                {organizationInfo.license.max_users}
              </p>
            </div>
          </div>
        )}
      </aside>

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col overflow-hidden">
        {/* Top Header/Navbar */}
        <header className="flex items-center justify-between p-4 md:p-6 bg-white shadow-md z-20 h-20">
          <div className="flex items-center">
            <button
              onClick={() => setIsSidebarOpen(true)}
              className="md:hidden p-2 text-gray-600 hover:bg-gray-100 rounded-full mr-3"
            >
              <Menu className="w-6 h-6" />
            </button>
            <h1 className="text-2xl font-semibold text-gray-800 hidden sm:block">
              {getPageTitle()}
            </h1>
          </div>

          <div className="flex items-center space-x-4">
            {/* Search Bar - Only for regular users */}
            {!isSuperAdmin && (
              <div className="relative hidden md:block">
                <Search className="w-4 h-4 text-gray-400 absolute left-3 top-1/2 transform -translate-y-1/2" />
                <input
                  type="text"
                  placeholder="Search datasets, insights..."
                  className="w-64 pl-10 pr-4 py-2 border border-gray-200 rounded-full focus:ring-blue-500 focus:border-blue-500 transition-colors bg-gray-50 text-sm"
                />
              </div>
            )}

            {/* Notifications */}
            <button className="p-2 text-gray-600 hover:bg-gray-100 rounded-full relative transition-colors">
              <Bell className="w-6 h-6" />
              <span className="absolute top-1 right-1 block w-2 h-2 bg-red-500 rounded-full ring-2 ring-white"></span>
            </button>

            {/* User Profile */}
            <div className="relative">
              <div
                onClick={() => setShowUserMenu(!showUserMenu)}
                className="flex items-center space-x-2 cursor-pointer p-1 rounded-full hover:bg-gray-100 transition-colors"
              >
                <div
                  className={`w-10 h-10 rounded-full flex items-center justify-center text-white font-semibold ${
                    isSuperAdmin ? 'bg-purple-500' : 'bg-blue-500'
                  }`}
                >
                  {getUserInitials()}
                </div>
                <div className="hidden sm:flex flex-col text-left">
                  <span className="text-sm font-medium text-gray-900">
                    {getUserDisplayName()}
                  </span>
                  <span className="text-xs text-gray-500 capitalize">
                    {getUserRoleDisplay()}
                  </span>
                </div>
                <ChevronDown className="w-4 h-4 text-gray-500 hidden sm:block" />
              </div>

              {/* User Menu Dropdown */}
              {showUserMenu && (
                <div className="absolute right-0 mt-2 w-56 bg-white rounded-xl shadow-lg border border-gray-200 py-2 z-50">
                  <div className="px-4 py-3 border-b border-gray-100">
                    <p className="text-sm font-medium text-gray-900">
                      {getUserDisplayName()}
                    </p>
                    <p className="text-xs text-gray-500">
                      {currentUser?.email}
                    </p>
                    {isSuperAdmin && (
                      <span className="inline-block mt-1 px-2 py-0.5 bg-purple-100 text-purple-700 text-xs font-medium rounded">
                        Super Admin
                      </span>
                    )}
                    {currentUser?.role === 'admin' && !isSuperAdmin && (
                      <span className="inline-block mt-1 px-2 py-0.5 bg-blue-100 text-blue-700 text-xs font-medium rounded">
                        Administrator
                      </span>
                    )}
                    {currentUser?.role === 'analyst' && (
                      <span className="inline-block mt-1 px-2 py-0.5 bg-green-100 text-green-700 text-xs font-medium rounded">
                        Analyst
                      </span>
                    )}
                  </div>

                  {/* Change Password Option - Available to all users except super admin */}
                  {!isSuperAdmin && (
                    <button
                      onClick={() => {
                        setShowChangePasswordModal(true);
                        setShowUserMenu(false);
                      }}
                      className="w-full px-4 py-2 text-left text-sm text-gray-700 hover:bg-gray-50 flex items-center gap-2"
                    >
                      <Key className="w-4 h-4" />
                      Change Password
                    </button>
                  )}

                  <button
                    onClick={handleLogout}
                    className="w-full px-4 py-2 text-left text-sm text-red-600 hover:bg-red-50 flex items-center gap-2"
                  >
                    <LogOut className="w-4 h-4" />
                    Sign Out
                  </button>
                </div>
              )}
            </div>
          </div>
        </header>

        {/* Main View Content */}
        <main className="flex-1 overflow-y-auto w-full">{currentView()}</main>
      </div>

      {/* Floating Chatbot Widget - Only for regular users */}
      {!isSuperAdmin && <ChatbotWidget />}

      {/* Deploy Client Modal - Only for super admin */}
      {isSuperAdmin && showDeployModal && (
        <DeployClientModal
          onClose={() => setShowDeployModal(false)}
          onSuccess={handleDeploySuccess}
        />
      )}
      {!isSuperAdmin && showChangePasswordModal && (
        <ChangePasswordModal
          onClose={() => setShowChangePasswordModal(false)}
          currentUser={currentUser}
        />
      )}
    </div>
  );
}
