import React, { useState } from 'react';
import {
  X,
  CheckCircle,
  Copy,
  Download,
  Eye,
  EyeOff,
  AlertTriangle,
  Mail,
  Key,
  Building2,
  User,
} from 'lucide-react';

const DeploymentSuccessModal = ({ deployment, onClose }) => {
  const [showPassword, setShowPassword] = useState(false);
  const [copiedField, setCopiedField] = useState(null);
  const [acknowledged, setAcknowledged] = useState(false);

  // Handle both 'credentials' and 'admin_credentials' (backend uses admin_credentials)
  const credentials =
    deployment?.admin_credentials || deployment?.credentials || {};
  const organization = deployment?.organization || {};
  const license = deployment?.license || {};
  const adminUser = deployment?.admin_user || {};

  const copyToClipboard = (text, field) => {
    navigator.clipboard.writeText(text).then(() => {
      setCopiedField(field);
      setTimeout(() => setCopiedField(null), 2000);
    });
  };

  const downloadCredentials = () => {
    const content = `
==============================================
CLIENT DEPLOYMENT CREDENTIALS
==============================================

ORGANIZATION INFORMATION
------------------------
Organization Name: ${organization.name || 'N/A'}
Contact Email: ${organization.contact_email || 'N/A'}
Organization ID: ${organization.id || 'N/A'}

LICENSE INFORMATION
-------------------
License Key: ${license.license_key || 'N/A'}
Status: ${license.status || 'N/A'}
Valid Until: ${license.end_date ? new Date(license.end_date).toLocaleDateString() : 'N/A'}
Max Users: ${license.max_users || 'N/A'}

ADMINISTRATOR CREDENTIALS
-------------------------
Username: ${credentials.username || adminUser.username || 'N/A'}
Temporary Password: ${credentials.password || 'N/A'}
Email: ${adminUser.email || 'N/A'}
Name: ${adminUser.first_name || ''} ${adminUser.last_name || ''}

IMPORTANT NOTES
---------------
1. Share these credentials securely with the client administrator
2. The admin MUST change their password upon first login
3. Keep the license key safe - it's required for activation
4. This information will NOT be shown again

Generated: ${new Date().toLocaleString()}
==============================================
    `.trim();

    const blob = new Blob([content], { type: 'text/plain' });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${(organization.name || 'client').replace(/\s+/g, '_')}_credentials.txt`;
    a.click();
    window.URL.revokeObjectURL(url);
  };

  const handleClose = () => {
    if (!acknowledged) {
      if (
        window.confirm(
          'Are you sure? This information will NOT be shown again. Make sure you have copied or downloaded the credentials!'
        )
      ) {
        onClose();
      }
    } else {
      onClose();
    }
  };

  return (
    <div className="fixed inset-0 bg-black bg-opacity-60 z-50 flex items-center justify-center p-4">
      <div className="bg-white rounded-2xl shadow-2xl max-w-3xl w-full max-h-[90vh] overflow-y-auto">
        {/* Header */}
        <div className="bg-gradient-to-r from-green-500 to-emerald-600 text-white p-6">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <CheckCircle className="w-8 h-8" />
              <div>
                <h2 className="text-2xl font-bold">
                  Client Deployed Successfully!
                </h2>
                <p className="text-green-50 mt-1">
                  Organization and admin account created
                </p>
              </div>
            </div>
            <button
              onClick={handleClose}
              className="text-white hover:bg-white hover:bg-opacity-20 p-2 rounded-lg transition-colors"
            >
              <X className="w-6 h-6" />
            </button>
          </div>
        </div>

        {/* Warning Banner */}
        <div className="bg-orange-50 border-l-4 border-orange-500 p-4 mx-6 mt-6">
          <div className="flex items-start gap-3">
            <AlertTriangle className="w-5 h-5 text-orange-600 flex-shrink-0 mt-0.5" />
            <div>
              <p className="font-semibold text-orange-900 mb-1">
                ⚠️ IMPORTANT: Save These Credentials Now!
              </p>
              <p className="text-sm text-orange-800">
                This information will <strong>NOT</strong> be shown again.
                Please copy or download the credentials before closing this
                window.
              </p>
            </div>
          </div>
        </div>

        {/* Content */}
        <div className="p-6 space-y-6">
          {/* Organization Info */}
          <div className="bg-gradient-to-br from-blue-50 to-blue-100 rounded-lg p-4 border border-blue-200">
            <div className="flex items-center gap-2 mb-3">
              <Building2 className="w-5 h-5 text-blue-600" />
              <h3 className="font-semibold text-gray-900">
                Organization Details
              </h3>
            </div>
            <div className="space-y-2 text-sm">
              <div className="flex justify-between">
                <span className="text-gray-600">Name:</span>
                <span className="font-medium text-gray-900">
                  {organization.name}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-600">Contact Email:</span>
                <span className="font-medium text-gray-900">
                  {organization.contact_email}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-600">Organization ID:</span>
                <span className="font-medium text-gray-900">
                  {organization.id}
                </span>
              </div>
            </div>
          </div>

          {/* License Info */}
          <div className="bg-gradient-to-br from-purple-50 to-purple-100 rounded-lg p-4 border border-purple-200">
            <div className="flex items-center gap-2 mb-3">
              <Key className="w-5 h-5 text-purple-600" />
              <h3 className="font-semibold text-gray-900">
                License Information
              </h3>
            </div>
            <div className="space-y-3">
              <div>
                <label className="block text-xs text-gray-600 mb-1">
                  License Key
                </label>
                <div className="flex items-center gap-2">
                  <code className="flex-1 bg-white px-3 py-2 rounded border border-purple-300 font-mono text-sm text-gray-900">
                    {license.license_key}
                  </code>
                  <button
                    onClick={() =>
                      copyToClipboard(license.license_key, 'license')
                    }
                    className="p-2 bg-purple-600 text-white rounded hover:bg-purple-700 transition-colors"
                    title="Copy license key"
                  >
                    {copiedField === 'license' ? (
                      <CheckCircle className="w-4 h-4" />
                    ) : (
                      <Copy className="w-4 h-4" />
                    )}
                  </button>
                </div>
              </div>
              <div className="grid grid-cols-2 gap-4 text-sm">
                <div>
                  <span className="text-gray-600">Status:</span>
                  <span className="ml-2 px-2 py-0.5 bg-green-100 text-green-700 rounded text-xs font-medium">
                    {license.status}
                  </span>
                </div>
                <div>
                  <span className="text-gray-600">Max Users:</span>
                  <span className="ml-2 font-medium text-gray-900">
                    {license.max_users}
                  </span>
                </div>
              </div>
              <div className="text-sm">
                <span className="text-gray-600">Valid Until:</span>
                <span className="ml-2 font-medium text-gray-900">
                  {new Date(license.end_date).toLocaleDateString('en-US', {
                    year: 'numeric',
                    month: 'long',
                    day: 'numeric',
                  })}
                </span>
              </div>
            </div>
          </div>

          {/* Admin Credentials */}
          <div className="bg-gradient-to-br from-red-50 to-red-100 rounded-lg p-4 border-2 border-red-300">
            <div className="flex items-center gap-2 mb-3">
              <User className="w-5 h-5 text-red-600" />
              <h3 className="font-semibold text-gray-900">
                Administrator Credentials
              </h3>
              <span className="ml-auto px-2 py-0.5 bg-red-200 text-red-800 text-xs font-bold rounded">
                CONFIDENTIAL
              </span>
            </div>

            <div className="space-y-3">
              {/* Username */}
              <div>
                <label className="block text-xs text-gray-600 mb-1">
                  Username
                </label>
                <div className="flex items-center gap-2">
                  <code className="flex-1 bg-white px-3 py-2 rounded border border-red-300 font-mono text-sm text-gray-900">
                    {credentials.username || adminUser.username || 'N/A'}
                  </code>
                  <button
                    onClick={() =>
                      copyToClipboard(
                        credentials.username || adminUser.username,
                        'username'
                      )
                    }
                    className="p-2 bg-red-600 text-white rounded hover:bg-red-700 transition-colors"
                    title="Copy username"
                  >
                    {copiedField === 'username' ? (
                      <CheckCircle className="w-4 h-4" />
                    ) : (
                      <Copy className="w-4 h-4" />
                    )}
                  </button>
                </div>
              </div>

              {/* Password */}
              <div>
                <label className="block text-xs text-gray-600 mb-1">
                  Temporary Password
                  <span className="ml-2 text-red-600 font-semibold">
                    (Must be changed on first login)
                  </span>
                </label>
                <div className="flex items-center gap-2">
                  <code
                    className={`flex-1 bg-white px-3 py-2 rounded border-2 border-red-400 font-mono text-sm ${
                      showPassword
                        ? 'text-gray-900'
                        : 'text-transparent bg-clip-text'
                    }`}
                    style={
                      !showPassword
                        ? {
                            backgroundImage:
                              'repeating-linear-gradient(90deg, #000 0px, #000 8px, transparent 8px, transparent 12px)',
                          }
                        : {}
                    }
                  >
                    {credentials.password}
                  </code>
                  <button
                    onClick={() => setShowPassword(!showPassword)}
                    className="p-2 bg-gray-600 text-white rounded hover:bg-gray-700 transition-colors"
                    title={showPassword ? 'Hide password' : 'Show password'}
                  >
                    {showPassword ? (
                      <EyeOff className="w-4 h-4" />
                    ) : (
                      <Eye className="w-4 h-4" />
                    )}
                  </button>
                  <button
                    onClick={() =>
                      copyToClipboard(credentials.password, 'password')
                    }
                    className="p-2 bg-red-600 text-white rounded hover:bg-red-700 transition-colors"
                    title="Copy password"
                  >
                    {copiedField === 'password' ? (
                      <CheckCircle className="w-4 h-4" />
                    ) : (
                      <Copy className="w-4 h-4" />
                    )}
                  </button>
                </div>
              </div>

              {/* Email */}
              <div>
                <label className="block text-xs text-gray-600 mb-1">
                  Email
                </label>
                <div className="flex items-center gap-2">
                  <code className="flex-1 bg-white px-3 py-2 rounded border border-red-300 font-mono text-sm text-gray-900">
                    {adminUser.email}
                  </code>
                  <button
                    onClick={() => copyToClipboard(adminUser.email, 'email')}
                    className="p-2 bg-red-600 text-white rounded hover:bg-red-700 transition-colors"
                    title="Copy email"
                  >
                    {copiedField === 'email' ? (
                      <CheckCircle className="w-4 h-4" />
                    ) : (
                      <Copy className="w-4 h-4" />
                    )}
                  </button>
                </div>
              </div>

              {/* Admin Name */}
              {(adminUser.first_name || adminUser.last_name) && (
                <div className="text-sm">
                  <span className="text-gray-600">Name:</span>
                  <span className="ml-2 font-medium text-gray-900">
                    {adminUser.first_name} {adminUser.last_name}
                  </span>
                </div>
              )}
            </div>
          </div>

          {/* Instructions */}
          <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
            <h4 className="font-semibold text-blue-900 mb-2 flex items-center gap-2">
              <Mail className="w-4 h-4" />
              Next Steps
            </h4>
            <ol className="text-sm text-blue-800 space-y-1 list-decimal list-inside">
              <li>
                Copy or download these credentials using the buttons above
              </li>
              <li>
                Share the credentials <strong>securely</strong> with the client
                administrator
              </li>
              <li>
                Inform them to change their password immediately upon first
                login
              </li>
              <li>Provide the license key for system activation</li>
            </ol>
          </div>

          {/* Acknowledgment Checkbox */}
          <div className="bg-gray-50 border border-gray-200 rounded-lg p-4">
            <label className="flex items-start gap-3 cursor-pointer">
              <input
                type="checkbox"
                checked={acknowledged}
                onChange={(e) => setAcknowledged(e.target.checked)}
                className="mt-1 w-4 h-4 text-blue-600 border-gray-300 rounded focus:ring-blue-500"
              />
              <span className="text-sm text-gray-700">
                <strong>
                  I confirm that I have copied or downloaded these credentials.
                </strong>{' '}
                I understand that this information will not be shown again and I
                am responsible for securely sharing it with the client.
              </span>
            </label>
          </div>
        </div>

        {/* Footer Actions */}
        <div className="border-t border-gray-200 p-6 bg-gray-50">
          <div className="flex flex-col sm:flex-row gap-3">
            <button
              onClick={downloadCredentials}
              className="flex-1 px-6 py-3 bg-green-600 text-white rounded-lg font-medium hover:bg-green-700 transition-colors flex items-center justify-center gap-2"
            >
              <Download className="w-5 h-5" />
              Download Credentials
            </button>
            <button
              onClick={handleClose}
              disabled={!acknowledged}
              className={`flex-1 px-6 py-3 rounded-lg font-medium transition-colors flex items-center justify-center gap-2 ${
                acknowledged
                  ? 'bg-blue-600 text-white hover:bg-blue-700'
                  : 'bg-gray-300 text-gray-500 cursor-not-allowed'
              }`}
            >
              {acknowledged ? 'Close' : 'Acknowledge to Close'}
            </button>
          </div>
          {!acknowledged && (
            <p className="text-center text-sm text-red-600 mt-3 font-medium">
              ⚠️ You must acknowledge that you've saved the credentials before
              closing
            </p>
          )}
        </div>
      </div>
    </div>
  );
};

export default DeploymentSuccessModal;
