from flask import Blueprint, request, jsonify
from src.auth_service import AuthService, token_required, admin_required
import logging

logger = logging.getLogger(__name__)

auth_bp = Blueprint('auth', __name__, url_prefix='/api/v1/auth')


@auth_bp.route('/register', methods=['POST'])
def register():
    """
    Register the first admin user (only works if no users exist)

    Request Body:
    {
        "email": "admin@example.com",
        "username": "admin",
        "password": "SecurePass123",
        "first_name": "John",
        "last_name": "Doe"
    }
    """
    try:
        data = request.get_json()

        # Validate required fields
        required_fields = ['email', 'username', 'password']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'Missing required field: {field}'}), 400

        auth_service = AuthService()

        # Check if any users exist
        import sqlite3
        conn = sqlite3.connect(auth_service.db_path)
        cursor = conn.cursor()
        cursor.execute('SELECT COUNT(*) FROM users')
        user_count = cursor.fetchone()[0]
        conn.close()

        if user_count > 0:
            return jsonify({'error': 'Registration closed. Contact your admin for an account.'}), 403

        # First user is always an admin
        user, error = auth_service.register_user(
            email=data['email'],
            username=data['username'],
            password=data['password'],
            first_name=data.get('first_name', ''),
            last_name=data.get('last_name', ''),
            role='admin',
            created_by=None
        )

        if error:
            return jsonify({'error': error}), 400

        logger.info(f"✅ First admin registered: {user.email}")

        return jsonify({
            'message': 'Admin registered successfully',
            'user': user.to_dict()
        }), 201

    except Exception as e:
        logger.error(f"❌ Registration error: {e}")
        return jsonify({'error': 'Registration failed'}), 500


@auth_bp.route('/create-analyst', methods=['POST'])
@admin_required
def create_analyst(current_user):
    """
    Admin creates a new analyst account

    Headers:
    Authorization: Bearer <admin_access_token>

    Request Body:
    {
        "email": "analyst@example.com",
        "username": "analyst1",
        "password": "SecurePass123",
        "first_name": "Jane",
        "last_name": "Smith"
    }
    """
    try:
        data = request.get_json()

        # Validate required fields
        required_fields = ['email', 'username', 'password']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'Missing required field: {field}'}), 400

        auth_service = AuthService()

        # Create analyst with current admin as creator
        user, error = auth_service.register_user(
            email=data['email'],
            username=data['username'],
            password=data['password'],
            first_name=data.get('first_name', ''),
            last_name=data.get('last_name', ''),
            role='analyst',
            created_by=current_user.id
        )

        if error:
            return jsonify({'error': error}), 400

        logger.info(f"✅ Analyst created by {current_user.email}: {user.email}")

        return jsonify({
            'message': 'Analyst created successfully',
            'user': user.to_dict()
        }), 201

    except Exception as e:
        logger.error(f"❌ Create analyst error: {e}")
        return jsonify({'error': 'Failed to create analyst'}), 500


@auth_bp.route('/team', methods=['GET'])
@admin_required
def get_my_team(current_user):
    """
    Get all analysts created by the current admin

    Headers:
    Authorization: Bearer <admin_access_token>
    """
    try:
        auth_service = AuthService()
        team = auth_service.get_team_members(current_user.id)

        return jsonify({
            'team': [member.to_dict() for member in team],
            'total': len(team)
        }), 200

    except Exception as e:
        logger.error(f"❌ Get team error: {e}")
        return jsonify({'error': 'Failed to get team members'}), 500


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

        # Check if this analyst belongs to the current admin
        if analyst.created_by != current_user.id:
            return jsonify({'error': 'You can only manage analysts you created'}), 403

        if analyst.role != 'analyst':
            return jsonify({'error': 'Can only toggle analyst accounts'}), 400

        # Toggle status
        import sqlite3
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


@auth_bp.route('/login', methods=['POST'])
def login():
    """
    Authenticate user and return tokens

    Request Body:
    {
        "email": "user@example.com",
        "password": "SecurePass123"
    }
    """
    try:
        data = request.get_json()

        # Validate required fields
        if 'email' not in data or 'password' not in data:
            return jsonify({'error': 'Email and password are required'}), 400

        auth_service = AuthService()

        user, error = auth_service.authenticate_user(
            email=data['email'],
            password=data['password']
        )

        if error:
            return jsonify({'error': error}), 401

        # Generate tokens
        tokens = auth_service.generate_tokens(user)

        logger.info(f"✅ User logged in: {user.email} (Role: {user.role})")

        return jsonify({
            'message': 'Login successful',
            'user': user.to_dict(),
            'tokens': tokens
        }), 200

    except Exception as e:
        logger.error(f"❌ Login error: {e}")
        return jsonify({'error': 'Login failed'}), 500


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
        return jsonify({
            'user': current_user.to_dict()
        }), 200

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

        import sqlite3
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
