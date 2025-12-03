"""
B2B Admin API - Simplified for In-House Deployment
Only internal super admin endpoints (no public subscription)

File: api/v1/admin.py
"""
from flask import Blueprint, request, jsonify
from src.deployment_service import DeploymentService
from src.auth_service import AuthService
from functools import wraps
import sqlite3
import bcrypt
import jwt
from datetime import datetime
import logging
import json

logger = logging.getLogger(__name__)

admin_bp = Blueprint('admin', __name__, url_prefix='/api/v1/admin')


def super_admin_required(f):
    """Decorator to protect super admin routes"""
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None

        if 'Authorization' in request.headers:
            auth_header = request.headers['Authorization']
            try:
                token = auth_header.split(' ')[1]
            except IndexError:
                return jsonify({'error': 'Invalid token format'}), 401

        if not token:
            return jsonify({'error': 'Authentication token is missing'}), 401

        try:
            from flask import current_app
            payload = jwt.decode(
                token,
                current_app.config['JWT_SECRET_KEY'],
                algorithms=[current_app.config['JWT_ALGORITHM']]
            )

            if payload.get('role') != 'super_admin':
                return jsonify({'error': 'Super admin access required'}), 403

            conn = sqlite3.connect('bank_statements.db')
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM super_admins WHERE id = ? AND is_active = 1',
                          (payload['user_id'],))
            super_admin = cursor.fetchone()
            conn.close()

            if not super_admin:
                return jsonify({'error': 'Super admin not found'}), 401

            return f(*args, **kwargs)

        except jwt.ExpiredSignatureError:
            return jsonify({'error': 'Token has expired'}), 401
        except jwt.InvalidTokenError:
            return jsonify({'error': 'Invalid token'}), 401
        except Exception as e:
            logger.error(f"Super admin auth error: {e}")
            return jsonify({'error': 'Authentication failed'}), 401

    return decorated


@admin_bp.route('/login', methods=['POST'])
def super_admin_login():
    """
    Super admin login (for your internal team)

    Request Body:
    {
        "email": "admin@yourcompany.com",
        "password": "SecurePass123"
    }
    """
    try:
        data = request.get_json()

        if 'email' not in data or 'password' not in data:
            return jsonify({'error': 'Email and password are required'}), 400

        conn = sqlite3.connect('bank_statements.db')
        cursor = conn.cursor()

        cursor.execute('''
            SELECT id, email, username, password_hash, first_name, last_name, is_active
            FROM super_admins WHERE email = ?
        ''', (data['email'],))

        row = cursor.fetchone()

        if not row:
            conn.close()
            return jsonify({'error': 'Invalid credentials'}), 401

        if not row[6]:
            conn.close()
            return jsonify({'error': 'Account is disabled'}), 401

        if not bcrypt.checkpw(data['password'].encode('utf-8'), row[3].encode('utf-8')):
            conn.close()
            return jsonify({'error': 'Invalid credentials'}), 401

        cursor.execute('UPDATE super_admins SET last_login = ? WHERE id = ?',
                      (datetime.utcnow(), row[0]))
        conn.commit()
        conn.close()

        from flask import current_app
        from datetime import timedelta

        payload = {
            'user_id': row[0],
            'email': row[1],
            'username': row[2],
            'role': 'super_admin',
            'exp': datetime.utcnow() + timedelta(hours=8),
            'iat': datetime.utcnow()
        }

        token = jwt.encode(
            payload,
            current_app.config['JWT_SECRET_KEY'],
            algorithm=current_app.config['JWT_ALGORITHM']
        )

        logger.info(f"✅ Super admin logged in: {row[1]}")

        return jsonify({
            'message': 'Login successful',
            'access_token': token,
            'token_type': 'Bearer',
            'super_admin': {
                'id': row[0],
                'email': row[1],
                'username': row[2],
                'first_name': row[4],
                'last_name': row[5]
            }
        }), 200

    except Exception as e:
        logger.error(f"❌ Super admin login error: {e}")
        return jsonify({'error': 'Login failed'}), 500


@admin_bp.route('/deploy-client', methods=['POST'])
@super_admin_required
def deploy_client():
    """
    Deploy a complete client setup (org + license + admin)
    """
    try:
        data = request.get_json()

        required_fields = [
            'organization_name',
            'contact_email',
            'admin_email',
            'admin_username',
            'license_duration_months',
            'max_users'
        ]
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'Missing required field: {field}'}), 400

        try:
            data['license_duration_months'] = int(data['license_duration_months'])
            data['max_users'] = int(data['max_users'])
        except ValueError:
            return jsonify({'error': 'license_duration_months and max_users must be integers'}), 400

        deployment_service = DeploymentService()

        deployment, error = deployment_service.deploy_complete_client(
            org_name=data['organization_name'],
            contact_email=data['contact_email'],
            contact_phone=data.get('contact_phone', ''),
            address=data.get('address', ''),
            admin_email=data['admin_email'],
            admin_username=data['admin_username'],
            admin_first_name=data.get('admin_first_name', ''),
            admin_last_name=data.get('admin_last_name', ''),
            license_duration_months=data['license_duration_months'],
            max_users=data['max_users'],
            issued_by=request.headers.get('X-Admin-Email', 'Super Admin')
        )

        if error:
            return jsonify({'error': error}), 400

        logger.info(f"✅ Client deployed: {data['organization_name']}")

        return jsonify({
            'message': 'Client deployed successfully',
            'deployment': deployment.to_dict()
        }), 201

    except Exception as e:
        logger.error(f"❌ Deploy client error: {e}")
        return jsonify({'error': 'Deployment failed'}), 500


@admin_bp.route('/clients', methods=['GET'])
@super_admin_required
def list_clients():
    """
    List all deployed clients

    Headers:
    Authorization: Bearer <super_admin_token>

    Query Parameters:
    status: active/inactive (optional)
    """
    try:
        deployment_service = DeploymentService()
        clients = deployment_service.get_all_clients()

        # Filter by status if provided
        status = request.args.get('status')
        if status:
            is_active = 1 if status == 'active' else 0
            clients = [c for c in clients if c['is_active'] == is_active]

        return jsonify({
            'clients': clients,
            'total': len(clients)
        }), 200

    except Exception as e:
        logger.error(f"❌ List clients error: {e}")
        return jsonify({'error': 'Failed to retrieve clients'}), 500


@admin_bp.route('/clients/<int:client_id>', methods=['GET'])
@super_admin_required
def get_client_details(client_id):
    """
    Get detailed information about a client

    Headers:
    Authorization: Bearer <super_admin_token>
    """
    try:
        conn = sqlite3.connect('bank_statements.db')
        cursor = conn.cursor()

        # ✅ Get organization details (updated — removed contact_person and notes)
        cursor.execute('''
            SELECT id, name, contact_email, contact_phone,
                   address, is_active, created_at
            FROM organizations WHERE id = ?
        ''', (client_id,))
        org = cursor.fetchone()

        if not org:
            conn.close()
            return jsonify({'error': 'Client not found'}), 404

        # ✅ Get active license
        cursor.execute('''
            SELECT id, license_key, status, start_date, end_date,
                   max_users, current_users
            FROM licenses
            WHERE organization_id = ? AND status = 'active'
            ORDER BY start_date DESC LIMIT 1
        ''', (client_id,))
        license_row = cursor.fetchone()

        # ✅ Get users
        cursor.execute('''
            SELECT id, email, username, first_name, last_name, role, is_active
            FROM users WHERE organization_id = ?
        ''', (client_id,))
        users = cursor.fetchall()

        # ✅ Get statements count
        cursor.execute('''
            SELECT COUNT(*) FROM statements WHERE organization_id = ?
        ''', (client_id,))
        statements_count = cursor.fetchone()[0]

        conn.close()

        # ✅ Build response
        client_data = {
            'organization': {
                'id': org[0],
                'name': org[1],
                'contact_email': org[2],
                'contact_phone': org[3],
                'address': org[4],
                'is_active': bool(org[5]),
                'created_at': org[6]
            },
            'license': {
                'id': license_row[0],
                'license_key': license_row[1],
                'status': license_row[2],
                'start_date': license_row[3],
                'end_date': license_row[4],
                'max_users': license_row[5],
                'current_users': license_row[6]
            } if license_row else None,
            'users': [
                {
                    'id': u[0],
                    'email': u[1],
                    'username': u[2],
                    'first_name': u[3],
                    'last_name': u[4],
                    'role': u[5],
                    'is_active': bool(u[6])
                } for u in users
            ],
            'statistics': {
                'total_users': len(users),
                'active_users': len([u for u in users if u[6]]),
                'total_statements': statements_count
            }
        }

        return jsonify(client_data), 200

    except Exception as e:
        logger.error(f"❌ Get client details error: {e}")
        return jsonify({'error': 'Failed to retrieve client details'}), 500


@admin_bp.route('/clients/<int:client_id>/toggle', methods=['PATCH'])
@super_admin_required
def toggle_client_status(client_id):
    """
    Enable or disable a client organization

    Headers:
    Authorization: Bearer <super_admin_token>
    X-Admin-Email: superadmin@proforceintel.com
    """
    try:
        with sqlite3.connect('bank_statements.db') as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT is_active, name FROM organizations WHERE id = ?', (client_id,))
            row = cursor.fetchone()

            if not row:
                return jsonify({'error': 'Client not found'}), 404

            new_status = 0 if row[0] else 1
            cursor.execute(
                'UPDATE organizations SET is_active = ?, updated_at = ? WHERE id = ?',
                (new_status, datetime.utcnow(), client_id)
            )
            conn.commit()

        # Log action
        deployment_service = DeploymentService()
        action = 'Client Enabled' if new_status else 'Client Disabled'
        performed_by = request.headers.get('X-Admin-Email', 'Super Admin')
        deployment_service.log_deployment(
            organization_id=client_id,
            action=action,
            details=f"Status changed to {'active' if new_status else 'inactive'}",
            performed_by=performed_by
        )

        status_text = 'enabled' if new_status else 'disabled'
        logger.info(f"✅ Client {row[1]} {status_text}")

        return jsonify({
            'message': f'Client {row[1]} {status_text} successfully',
            'client_id': client_id,
            'name': row[1],
            'is_active': bool(new_status),
            'performed_by': performed_by
        }), 200

    except Exception as e:
        logger.error(f"❌ Toggle client status error: {e}")
        return jsonify({'error': 'Failed to update client status'}), 500


@admin_bp.route('/clients/<int:client_id>/extend-license', methods=['POST'])
@super_admin_required
def extend_client_license(client_id):
    """
    Extend client license

    Headers:
    Authorization: Bearer <super_admin_token>
    X-Admin-Email: superadmin@proforceintel.com

    Request Body:
    {
        "months": 12
    }
    """
    try:
        data = request.get_json()

        if 'months' not in data:
            return jsonify({'error': 'Months is required'}), 400

        months = int(data['months'])
        if months <= 0:
            return jsonify({'error': 'Months must be positive'}), 400

        performed_by = request.headers.get('X-Admin-Email', 'Super Admin')
        deployment_service = DeploymentService()

        success, error = deployment_service.extend_license(
            organization_id=client_id,
            additional_months=months,
            performed_by=performed_by
        )

        if not success:
            return jsonify({'error': error}), 400

        logger.info(f"✅ License extended for client {client_id} by {months} months")

        return jsonify({
            'message': f'License extended by {months} months successfully',
            'client_id': client_id,
            'performed_by': performed_by,
            'months_added': months
        }), 200

    except Exception as e:
        logger.error(f"❌ Extend license error: {e}")
        return jsonify({'error': 'Failed to extend license'}), 500

@admin_bp.route('/clients/<int:client_id>/license/suspend', methods=['PATCH'])
@super_admin_required
def suspend_license(client_id):
    """
    Suspend client's active license and optionally deactivate organization.

    Headers:
    Authorization: Bearer <super_admin_token>
    """
    try:
        conn = sqlite3.connect('bank_statements.db')
        cursor = conn.cursor()

        # Get active license
        cursor.execute('''
            SELECT id, license_key, status FROM licenses
            WHERE organization_id = ? AND status = 'active'
            ORDER BY end_date DESC LIMIT 1
        ''', (client_id,))
        license_row = cursor.fetchone()

        if not license_row:
            conn.close()
            return jsonify({'error': 'No active license found for this client'}), 404

        license_id, license_key, current_status = license_row

        # Suspend license
        cursor.execute('''
            UPDATE licenses
            SET status = 'suspended', updated_at = ?
            WHERE id = ?
        ''', (datetime.utcnow(), license_id))

        # Optionally deactivate the organization
        cursor.execute('UPDATE organizations SET is_active = 0, updated_at = ? WHERE id = ?',
                      (datetime.utcnow(), client_id))

        conn.commit()
        conn.close()

        # Log action
        deployment_service = DeploymentService()
        deployment_service.log_deployment(
            organization_id=client_id,
            action='License Suspended',
            details=f"License {license_key} suspended",
            performed_by=request.headers.get('X-Admin-Email', 'Super Admin')
        )

        logger.info(f"🚫 License suspended for org {client_id}")
        return jsonify({
            'message': 'License suspended successfully',
            'license_key': license_key,
            'status': 'suspended'
        }), 200

    except Exception as e:
        logger.error(f"❌ Suspend license error: {e}")
        return jsonify({'error': 'Failed to suspend license'}), 500


@admin_bp.route('/clients/<int:client_id>/license/reactivate', methods=['PATCH'])
@super_admin_required
def reactivate_license(client_id):
    """
    Reactivate client's suspended license and enable organization.

    Headers:
    Authorization: Bearer <super_admin_token>
    """
    try:
        conn = sqlite3.connect('bank_statements.db')
        cursor = conn.cursor()

        # Get suspended license
        cursor.execute('''
            SELECT id, license_key, status FROM licenses
            WHERE organization_id = ? AND status = 'suspended'
            ORDER BY updated_at DESC LIMIT 1
        ''', (client_id,))
        license_row = cursor.fetchone()

        if not license_row:
            conn.close()
            return jsonify({'error': 'No suspended license found for this client'}), 404

        license_id, license_key, current_status = license_row

        # Reactivate license
        cursor.execute('''
            UPDATE licenses
            SET status = 'active', updated_at = ?
            WHERE id = ?
        ''', (datetime.utcnow(), license_id))

        # Reactivate organization
        cursor.execute('UPDATE organizations SET is_active = 1, updated_at = ? WHERE id = ?',
                      (datetime.utcnow(), client_id))

        conn.commit()
        conn.close()

        # Log action
        deployment_service = DeploymentService()
        deployment_service.log_deployment(
            organization_id=client_id,
            action='License Reactivated',
            details=f"License {license_key} reactivated",
            performed_by=request.headers.get('X-Admin-Email', 'Super Admin')
        )

        logger.info(f"✅ License reactivated for org {client_id}")
        return jsonify({
            'message': 'License reactivated successfully',
            'license_key': license_key,
            'status': 'active'
        }), 200

    except Exception as e:
        logger.error(f"❌ Reactivate license error: {e}")
        return jsonify({'error': 'Failed to reactivate license'}), 500


@admin_bp.route('/dashboard/stats', methods=['GET'])
@super_admin_required
def get_dashboard_stats():
    """
    Get overall dashboard statistics for the Super Admin panel.

    Headers:
    Authorization: Bearer <super_admin_token>
    """
    try:
        conn = sqlite3.connect('bank_statements.db')
        cursor = conn.cursor()

        # === Clients ===
        cursor.execute('SELECT COUNT(*) FROM organizations')
        total_clients = cursor.fetchone()[0] or 0

        cursor.execute('SELECT COUNT(*) FROM organizations WHERE is_active = 1')
        active_clients = cursor.fetchone()[0] or 0

        # === Licenses ===
        cursor.execute('SELECT COUNT(*) FROM licenses')
        total_licenses = cursor.fetchone()[0] or 0

        cursor.execute('SELECT COUNT(*) FROM licenses WHERE status = "active"')
        active_licenses = cursor.fetchone()[0] or 0

        # === Users ===
        cursor.execute('SELECT COUNT(*) FROM users')
        total_users = cursor.fetchone()[0] or 0

        cursor.execute('SELECT COUNT(*) FROM users WHERE is_active = 1')
        active_users = cursor.fetchone()[0] or 0

        # === Statements ===
        cursor.execute('SELECT COUNT(*) FROM statements')
        total_statements = cursor.fetchone()[0] or 0

        conn.close()

        logger.info("✅ Dashboard stats fetched successfully")

        return jsonify({
            'clients': {
                'total': total_clients,
                'active': active_clients,
                'inactive': total_clients - active_clients
            },
            'licenses': {
                'total': total_licenses,
                'active': active_licenses
            },
            'users': {
                'total': total_users,
                'active': active_users
            },
            'statements': {
                'total': total_statements
            }
        }), 200

    except Exception as e:
        logger.error(f"❌ Get dashboard stats error: {e}")
        return jsonify({'error': 'Failed to retrieve statistics'}), 500


@admin_bp.route('/logs/deployments', methods=['GET'])
@super_admin_required
def get_deployment_logs():
    """
    Fetch all deployment logs (paginated optional)

    Headers:
    Authorization: Bearer <super_admin_token>

    Query Params:
        limit: number of results to return (default 50)
        offset: starting index (default 0)
        organization_id: filter by client organization (optional)
    """
    try:
        limit = int(request.args.get('limit', 50))
        offset = int(request.args.get('offset', 0))
        organization_id = request.args.get('organization_id')

        conn = sqlite3.connect('bank_statements.db')
        cursor = conn.cursor()

        if organization_id:
            cursor.execute('''
                SELECT d.id, d.organization_id, o.name, d.action, d.details,
                       d.performed_by, d.created_at
                FROM deployment_logs d
                LEFT JOIN organizations o ON d.organization_id = o.id
                WHERE d.organization_id = ?
                ORDER BY d.created_at DESC
                LIMIT ? OFFSET ?
            ''', (organization_id, limit, offset))
        else:
            cursor.execute('''
                SELECT d.id, d.organization_id, o.name, d.action, d.details,
                       d.performed_by, d.created_at
                FROM deployment_logs d
                LEFT JOIN organizations o ON d.organization_id = o.id
                ORDER BY d.created_at DESC
                LIMIT ? OFFSET ?
            ''', (limit, offset))

        rows = cursor.fetchall()
        conn.close()

        logs = [
            {
                'id': row[0],
                'organization_id': row[1],
                'organization_name': row[2],
                'action': row[3],
                'details': row[4],
                'performed_by': row[5],
                'created_at': row[6]
            } for row in rows
        ]

        return jsonify({
            'logs': logs,
            'count': len(logs)
        }), 200

    except Exception as e:
        logger.error(f"❌ Get deployment logs error: {e}")
        return jsonify({'error': 'Failed to retrieve deployment logs'}), 500


@admin_bp.route('/users', methods=['GET'])
@super_admin_required
def list_all_users():
    """
    Get all users across organizations (optionally filter by role or status)

    Headers:
    Authorization: Bearer <super_admin_token>

    Query Params:
        role: admin/analyst (optional)
        active: 1 or 0 (optional)
    """
    try:
        role = request.args.get('role')
        active = request.args.get('active')

        conn = sqlite3.connect('bank_statements.db')
        cursor = conn.cursor()

        query = '''
            SELECT u.id, u.email, u.username, u.first_name, u.last_name,
                   u.role, u.is_active, u.created_at, o.name
            FROM users u
            LEFT JOIN organizations o ON u.organization_id = o.id
            WHERE 1=1
        '''
        params = []

        if role:
            query += ' AND u.role = ?'
            params.append(role)

        if active is not None:
            query += ' AND u.is_active = ?'
            params.append(int(active))

        query += ' ORDER BY u.created_at DESC'

        cursor.execute(query, tuple(params))
        rows = cursor.fetchall()
        conn.close()

        users = [
            {
                'id': row[0],
                'email': row[1],
                'username': row[2],
                'first_name': row[3],
                'last_name': row[4],
                'role': row[5],
                'is_active': bool(row[6]),
                'created_at': row[7],
                'organization': row[8]
            } for row in rows
        ]

        return jsonify({
            'total_users': len(users),
            'users': users
        }), 200

    except Exception as e:
        logger.error(f"❌ List all users error: {e}")
        return jsonify({'error': 'Failed to retrieve user list'}), 500

@admin_bp.route('/users/<int:user_id>/toggle', methods=['PATCH'])
@super_admin_required
def toggle_user_status(user_id):
    """
    Toggle user active status

    Headers:
    Authorization: Bearer <super_admin_token>
    """
    try:
        conn = sqlite3.connect('bank_statements.db')
        cursor = conn.cursor()

        cursor.execute('SELECT is_active, email FROM users WHERE id = ?', (user_id,))
        row = cursor.fetchone()

        if not row:
            conn.close()
            return jsonify({'error': 'User not found'}), 404

        new_status = 0 if row[0] else 1
        cursor.execute('UPDATE users SET is_active = ?, last_login = ? WHERE id = ?',
                      (new_status, datetime.utcnow(), user_id))
        conn.commit()
        conn.close()

        action = 'User Activated' if new_status else 'User Deactivated'
        deployment_service = DeploymentService()
        deployment_service.log_deployment(
            organization_id=None,
            action=action,
            details=f"User {row[1]} status set to {'active' if new_status else 'inactive'}",
            performed_by=request.headers.get('X-Admin-Email', 'Super Admin')
        )

        return jsonify({
            'message': f"User {'activated' if new_status else 'deactivated'} successfully",
            'user_id': user_id,
            'is_active': bool(new_status)
        }), 200

    except Exception as e:
        logger.error(f"❌ Toggle user status error: {e}")
        return jsonify({'error': 'Failed to update user status'}), 500

@admin_bp.route('/clients/<int:client_id>/licenses', methods=['GET'])
@super_admin_required
def list_client_licenses(client_id):
    """
    List all licenses (active and inactive) for a given client organization.
    """
    try:
        conn = sqlite3.connect('bank_statements.db')
        cursor = conn.cursor()

        cursor.execute('''
            SELECT id, license_key, status, start_date, end_date, max_users, current_users, auto_renew
            FROM licenses
            WHERE organization_id = ?
            ORDER BY created_at DESC
        ''', (client_id,))

        rows = cursor.fetchall()
        conn.close()

        licenses = [
            {
                'id': row[0],
                'license_key': row[1],
                'status': row[2],
                'start_date': row[3],
                'end_date': row[4],
                'max_users': row[5],
                'current_users': row[6],
                'auto_renew': bool(row[7])
            } for row in rows
        ]

        return jsonify({
            'organization_id': client_id,
            'licenses': licenses,
            'total': len(licenses)
        }), 200

    except Exception as e:
        logger.error(f"❌ List client licenses error: {e}")
        return jsonify({'error': 'Failed to retrieve licenses'}), 500
