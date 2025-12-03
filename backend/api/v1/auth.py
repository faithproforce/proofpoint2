"""
Updated auth.py routes for B2B In-House Deployment Model
Removes public registration, keeps license validation
"""
from flask import Blueprint, request, jsonify
from src.auth_service import AuthService, token_required, admin_required
import sqlite3
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

auth_bp = Blueprint('auth', __name__, url_prefix='/api/v1/auth')


def validate_license(organization_id):
    """Validate organization has an active and unexpired license"""
    try:
        conn = sqlite3.connect('bank_statements.db')
        cursor = conn.cursor()

        cursor.execute('''
            SELECT id, status, end_date FROM licenses
            WHERE organization_id = ? AND status = 'active'
            ORDER BY end_date DESC LIMIT 1
        ''', (organization_id,))

        row = cursor.fetchone()
        conn.close()

        if not row:
            return False, "No active license found"

        license_id, status, end_date = row

        if status != 'active':
            return False, f"License status is {status}"

        # Check expiration
        if end_date:
            expiry = datetime.fromisoformat(end_date)
            if datetime.utcnow() > expiry:
                # Mark license as expired
                conn = sqlite3.connect('bank_statements.db')
                cursor = conn.cursor()
                cursor.execute(
                    "UPDATE licenses SET status = 'expired', updated_at = ? WHERE id = ?",
                    (datetime.utcnow(), license_id)
                )
                conn.commit()
                conn.close()
                return False, "License has expired"

        return True, None

    except Exception as e:
        logger.error(f"❌ License validation error: {e}")
        return False, str(e)


# ---------------------- LOGIN ----------------------
@auth_bp.route('/login', methods=['POST'])
def login():
    """Authenticate user and return tokens"""
    try:
        data = request.get_json()

        if 'email' not in data or 'password' not in data:
            return jsonify({'error': 'Email and password are required'}), 400

        auth_service = AuthService()
        user, error = auth_service.authenticate_user(data['email'], data['password'])

        if error:
            return jsonify({'error': error}), 401

        # Validate license
        if user.organization_id:
            is_valid, license_error = validate_license(user.organization_id)
            if not is_valid:
                return jsonify({'error': f'License validation failed: {license_error}'}), 403

        tokens = auth_service.generate_tokens(user)

        # Get organization and license info
        org_info = None
        if user.organization_id:
            conn = sqlite3.connect('bank_statements.db')
            cursor = conn.cursor()

            cursor.execute('SELECT name, contact_email FROM organizations WHERE id = ?', (user.organization_id,))
            org_row = cursor.fetchone()

            cursor.execute('''
                SELECT license_key, end_date, max_users, current_users, status
                FROM licenses WHERE organization_id = ? AND status = 'active'
                ORDER BY end_date DESC LIMIT 1
            ''', (user.organization_id,))
            license_row = cursor.fetchone()
            conn.close()

            org_info = {
                'organization': {
                    'name': org_row[0] if org_row else None,
                    'contact_email': org_row[1] if org_row else None
                },
                'license': {
                    'license_key': license_row[0],
                    'expiry_date': license_row[1],
                    'max_users': license_row[2],
                    'current_users': license_row[3],
                    'status': license_row[4]
                } if license_row else None
            }

        response = {
            'message': 'Login successful',
            'user': user.to_dict(),
            'tokens': tokens
        }
        if org_info:
            response['organization_info'] = org_info

        logger.info(f"✅ User logged in: {user.email} (Role: {user.role})")
        return jsonify(response), 200

    except Exception as e:
        logger.error(f"❌ Login error: {e}")
        return jsonify({'error': 'Login failed'}), 500


# ---------------------- CREATE ANALYST ----------------------
@auth_bp.route('/create-analyst', methods=['POST'])
@admin_required
def create_analyst(current_user):
    """Admin creates a new analyst account"""
    try:
        data = request.get_json()
        required_fields = ['email', 'username', 'password']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'Missing required field: {field}'}), 400

        if current_user.organization_id:
            is_valid, license_error = validate_license(current_user.organization_id)
            if not is_valid:
                return jsonify({'error': f'License validation failed: {license_error}'}), 403

            conn = sqlite3.connect('bank_statements.db')
            cursor = conn.cursor()

            cursor.execute('''
                SELECT max_users, current_users FROM licenses
                WHERE organization_id = ? AND status = 'active'
                ORDER BY end_date DESC LIMIT 1
            ''', (current_user.organization_id,))
            license_row = cursor.fetchone()
            conn.close()

            if license_row:
                max_users, current_users = license_row
                if current_users >= max_users:
                    return jsonify({'error': f'User limit reached ({max_users})'}), 403

        auth_service = AuthService()
        user, error = auth_service.register_user(
            email=data['email'],
            username=data['username'],
            password=data['password'],
            first_name=data.get('first_name', ''),
            last_name=data.get('last_name', ''),
            role='analyst',
            created_by=current_user.id,
            organization_id=current_user.organization_id
        )

        if error:
            return jsonify({'error': error}), 400

        logger.info(f"✅ Analyst created by {current_user.email}: {user.email}")
        return jsonify({'message': 'Analyst created successfully', 'user': user.to_dict()}), 201

    except Exception as e:
        logger.error(f"❌ Create analyst error: {e}")
        return jsonify({'error': 'Failed to create analyst'}), 500


@auth_bp.route('/analysts', methods=['GET'])
@admin_required
def get_analysts(current_user):
    """Return all analysts in the current admin's organization."""
    try:
        org_id = current_user.organization_id
        if not org_id:
            return jsonify({'error': 'No organization found for current admin'}), 400

        conn = sqlite3.connect('bank_statements.db')
        cursor = conn.cursor()

        cursor.execute('''
            SELECT id, email, username, first_name, last_name, role, is_active, created_at, last_login
            FROM users
            WHERE organization_id = ? AND role = 'analyst'
            ORDER BY created_at DESC
        ''', (org_id,))
        rows = cursor.fetchall()
        conn.close()

        analysts = [
            {
                'id': row[0],
                'email': row[1],
                'username': row[2],
                'first_name': row[3],
                'last_name': row[4],
                'role': row[5],
                'is_active': bool(row[6]),
                'created_at': row[7],
                'last_login': row[8],
            }
            for row in rows
        ]

        return jsonify({'analysts': analysts}), 200

    except Exception as e:
        logger.error(f"❌ Error fetching analysts: {e}")
        return jsonify({'error': 'Failed to fetch analysts'}), 500


@auth_bp.route('/analysts/<int:analyst_id>', methods=['PUT'])
@admin_required
def update_analyst(current_user, analyst_id):
    """Update an analyst's details (email, first_name, last_name)."""
    try:
        data = request.get_json()
        if not data:
            return jsonify({'error': 'Missing request data'}), 400

        email = data.get('email')
        first_name = data.get('first_name', '')
        last_name = data.get('last_name', '')

        if not email:
            return jsonify({'error': 'Email is required'}), 400

        org_id = current_user.organization_id
        if not org_id:
            return jsonify({'error': 'No organization linked to admin'}), 400

        conn = sqlite3.connect('bank_statements.db')
        cursor = conn.cursor()

        # Verify analyst belongs to this admin’s organization
        cursor.execute(
            "SELECT id, email FROM users WHERE id = ? AND organization_id = ? AND role = 'analyst'",
            (analyst_id, org_id)
        )
        row = cursor.fetchone()
        if not row:
            conn.close()
            return jsonify({'error': 'Analyst not found in your organization'}), 404

        # Check for email conflict (if changing)
        if email != row[1]:
            cursor.execute(
                "SELECT id FROM users WHERE email = ? AND id != ?",
                (email, analyst_id)
            )
            if cursor.fetchone():
                conn.close()
                return jsonify({'error': 'Email already in use by another user'}), 409

        # Update record
        cursor.execute("""
            UPDATE users
            SET email = ?, first_name = ?, last_name = ?
            WHERE id = ? AND organization_id = ?
        """, (email, first_name, last_name, analyst_id, org_id))

        conn.commit()
        conn.close()

        logger.info(f"✅ Analyst {analyst_id} updated successfully by admin {current_user.id}")
        return jsonify({'message': 'Analyst updated successfully'}), 200

    except Exception as e:
        logger.error(f"❌ Error updating analyst: {e}")
        return jsonify({'error': 'Failed to update analyst'}), 500


@auth_bp.route('/stats', methods=['GET'])
@admin_required
def get_organization_stats(current_user):
    """
    Returns organization-level statistics for dashboard display.

    Headers:
    Authorization: Bearer <admin_access_token>
    """
    try:
        org_id = current_user.organization_id
        if not org_id:
            return jsonify({'error': 'User is not associated with any organization'}), 400

        conn = sqlite3.connect('bank_statements.db')
        cursor = conn.cursor()

        # --- Count total analysts ---
        cursor.execute('''
            SELECT COUNT(*) FROM users
            WHERE organization_id = ? AND role = 'analyst'
        ''', (org_id,))
        total_analysts = cursor.fetchone()[0] or 0

        # --- Count active analysts ---
        cursor.execute('''
            SELECT COUNT(*) FROM users
            WHERE organization_id = ? AND role = 'analyst' AND is_active = 1
        ''', (org_id,))
        active_analysts = cursor.fetchone()[0] or 0

        # --- License info ---
        cursor.execute('''
            SELECT license_key, end_date, max_users, current_users, status
            FROM licenses
            WHERE organization_id = ? AND status = 'active'
            ORDER BY end_date DESC LIMIT 1
        ''', (org_id,))
        license_row = cursor.fetchone()

        license_info = None
        if license_row:
            license_info = {
                'license_key': license_row[0],
                'expiry_date': license_row[1],
                'max_users': license_row[2],
                'current_users': license_row[3],
                'status': license_row[4]
            }

        # --- Remaining license slots ---
        remaining_slots = 0
        if license_info:
            remaining_slots = max(0, license_info['max_users'] - (license_info['current_users'] or 0))

        conn.close()

        stats = {
            'organization_name': current_user.organization.name if hasattr(current_user, 'organization') else None,
            'total_analysts': total_analysts,
            'active_analysts': active_analysts,
            'inactive_analysts': total_analysts - active_analysts,
            'license': license_info,
            'remaining_slots': remaining_slots
        }

        return jsonify(stats), 200

    except Exception as e:
        logger.error(f"❌ Get organization stats error: {e}")
        return jsonify({'error': 'Failed to get organization stats'}), 500


@auth_bp.route('/analysts/<int:analyst_id>', methods=['DELETE'])
@admin_required
def delete_analyst(current_user, analyst_id):
    """Delete an analyst within the admin's organization."""
    try:
        org_id = current_user.organization_id
        if not org_id:
            return jsonify({'error': 'No organization linked to admin'}), 400

        conn = sqlite3.connect('bank_statements.db')
        cursor = conn.cursor()

        # Verify the analyst exists under this admin's organization
        cursor.execute("""
            SELECT id, email, username FROM users
            WHERE id = ? AND organization_id = ? AND role = 'analyst'
        """, (analyst_id, org_id))
        row = cursor.fetchone()

        if not row:
            conn.close()
            return jsonify({'error': 'Analyst not found in your organization'}), 404

        # Delete analyst
        cursor.execute("DELETE FROM users WHERE id = ? AND organization_id = ?", (analyst_id, org_id))
        conn.commit()
        conn.close()

        logger.info(f"🗑️ Analyst deleted: {row[1]} ({row[2]}) by admin ID {current_user.id}")
        return jsonify({'message': 'Analyst deleted successfully'}), 200

    except Exception as e:
        logger.error(f"❌ Error deleting analyst: {e}")
        return jsonify({'error': 'Failed to delete analyst'}), 500


@auth_bp.route('/toggle-analyst-status/<int:analyst_id>', methods=['PATCH'])
@admin_required
def toggle_analyst_status(current_user, analyst_id):
    """
    Admin activates or deactivates an analyst account

    Headers:
    Authorization: Bearer <admin_access_token>
    """
    try:
        auth_service = AuthService()

        # Get the analyst
        analyst = auth_service.get_user_by_id(analyst_id)

        if not analyst:
            return jsonify({'error': 'Analyst not found'}), 404

        # Check if this analyst belongs to the same organization
        if analyst.organization_id != current_user.organization_id:
            return jsonify({'error': 'You can only manage analysts in your organization'}), 403

        if analyst.role != 'analyst':
            return jsonify({'error': 'Can only toggle analyst accounts'}), 400

        # Toggle status
        conn = sqlite3.connect(auth_service.db_path)
        cursor = conn.cursor()

        new_status = 0 if analyst.is_active else 1
        cursor.execute('UPDATE users SET is_active = ? WHERE id = ?', (new_status, analyst_id))

        conn.commit()
        conn.close()

        status_text = 'activated' if new_status else 'deactivated'
        logger.info(f"✅ Analyst {status_text} by {current_user.email}: {analyst.email}")

        return jsonify({
            'message': f'Analyst {status_text} successfully',
            'analyst_id': analyst_id,
            'is_active': bool(new_status)
        }), 200

    except Exception as e:
        logger.error(f"❌ Toggle analyst status error: {e}")
        return jsonify({'error': 'Failed to update analyst status'}), 500


@auth_bp.route('/refresh', methods=['POST'])
def refresh():
    """
    Refresh access token using refresh token

    Request Body:
    {
        "refresh_token": "eyJ0eXAiOiJKV1QiLCJhbGc..."
    }
    """
    try:
        data = request.get_json()

        if 'refresh_token' not in data:
            return jsonify({'error': 'Refresh token is required'}), 400

        auth_service = AuthService()

        # Verify refresh token
        payload, error = auth_service.verify_token(data['refresh_token'], 'refresh')

        if error:
            return jsonify({'error': error}), 401

        # Get user
        user = auth_service.get_user_by_id(payload['user_id'])

        if not user:
            return jsonify({'error': 'User not found'}), 401

        # Validate license if user has organization
        if user.organization_id:
            is_valid, license_error = validate_license(user.organization_id)
            if not is_valid:
                return jsonify({'error': f'License validation failed: {license_error}'}), 403

        # Generate new access token
        access_token = auth_service.generate_token(user, 'access')

        return jsonify({
            'message': 'Token refreshed successfully',
            'access_token': access_token,
            'token_type': 'Bearer'
        }), 200

    except Exception as e:
        logger.error(f"❌ Token refresh error: {e}")
        return jsonify({'error': 'Token refresh failed'}), 500


@auth_bp.route('/me', methods=['GET'])
@token_required
def get_current_user(current_user):
    """
    Get current authenticated user's information

    Headers:
    Authorization: Bearer <access_token>
    """
    try:
        response = {'user': current_user.to_dict()}

        # Include organization info if user has one
        if current_user.organization_id:
            conn = sqlite3.connect('bank_statements.db')
            cursor = conn.cursor()

            # Get organization
            cursor.execute('SELECT name, contact_email FROM organizations WHERE id = ?',
                          (current_user.organization_id,))
            org_row = cursor.fetchone()

            # Get license
            cursor.execute('''
                SELECT license_key, expiry_date, max_users, max_statements, status
                FROM licenses WHERE organization_id = ? AND status = 'active'
                ORDER BY issue_date DESC LIMIT 1
            ''', (current_user.organization_id,))
            license_row = cursor.fetchone()

            conn.close()

            if org_row:
                response['organization'] = {
                    'name': org_row[0],
                    'contact_email': org_row[1]
                }

            if license_row:
                response['license'] = {
                    'license_key': license_row[0],
                    'expiry_date': license_row[1],
                    'max_users': license_row[2],
                    'max_statements': license_row[3],
                    'status': license_row[4]
                }

        return jsonify(response), 200

    except Exception as e:
        logger.error(f"❌ Get current user error: {e}")
        return jsonify({'error': 'Failed to get user information'}), 500


@auth_bp.route('/change-password', methods=['POST'])
@token_required
def change_password(current_user):
    """
    Change user password

    Request Body:
    {
        "current_password": "OldPass123",
        "new_password": "NewPass456"
    }
    """
    try:
        data = request.get_json()

        # Validate required fields
        if 'current_password' not in data or 'new_password' not in data:
            return jsonify({'error': 'Current and new passwords are required'}), 400

        auth_service = AuthService()

        # Verify current password
        if not auth_service.verify_password(data['current_password'], current_user.password_hash):
            return jsonify({'error': 'Current password is incorrect'}), 401

        # Validate new password
        if len(data['new_password']) < 8:
            return jsonify({'error': 'Password must be at least 8 characters long'}), 400

        # Update password
        new_hash = auth_service.hash_password(data['new_password'])

        from datetime import datetime
        conn = sqlite3.connect(auth_service.db_path)
        cursor = conn.cursor()
        cursor.execute(
            'UPDATE users SET password_hash = ?, last_login = ? WHERE id = ?',
            (new_hash, datetime.utcnow(), current_user.id)
        )
        conn.commit()
        conn.close()

        logger.info(f"✅ Password changed for user: {current_user.email}")

        return jsonify({
            'message': 'Password changed successfully'
        }), 200

    except Exception as e:
        logger.error(f"❌ Password change error: {e}")
        return jsonify({'error': 'Password change failed'}), 500


@auth_bp.route('/logout', methods=['POST'])
@token_required
def logout(current_user):
    """
    Logout user (token invalidation handled client-side)

    Headers:
    Authorization: Bearer <access_token>
    """
    try:
        logger.info(f"✅ User logged out: {current_user.email}")

        return jsonify({
            'message': 'Logout successful'
        }), 200

    except Exception as e:
        logger.error(f"❌ Logout error: {e}")
        return jsonify({'error': 'Logout failed'}), 500
