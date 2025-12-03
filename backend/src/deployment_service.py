"""
B2B Deployment Service (In-house Version)
Handles client setup, license generation, and organization management.
"""

import sqlite3
import secrets
import string
from datetime import datetime, timedelta
from typing import Optional, Tuple, Dict
import logging

logger = logging.getLogger(__name__)


class ClientDeployment:
    """Model for client deployment package"""
    def __init__(self, organization, license, admin_user, credentials):
        self.organization = organization
        self.license = license
        self.admin_user = admin_user
        self.credentials = credentials

    def to_dict(self):
        return {
            'organization': self.organization,
            'license': self.license,
            'admin_user': self.admin_user,
            'admin_credentials': self.credentials
        }


class DeploymentService:
    """Handles full client deployment flow"""

    def __init__(self, db_path='bank_statements.db'):
        self.db_path = db_path

    # -----------------------------------------------------
    # Utility methods
    # -----------------------------------------------------

    @staticmethod
    def generate_license_key(org_name: Optional[str] = None) -> str:
        """Generate a random license key like 'XYZ-ABCD-1234-EFGH'."""
        chars = string.ascii_uppercase + string.digits
        prefix = ''.join(c.upper() for c in (org_name or '') if c.isalnum())[:3] or ''.join(secrets.choice(chars) for _ in range(3))
        parts = [prefix] + [''.join(secrets.choice(chars) for _ in range(4)) for _ in range(3)]
        return '-'.join(parts)

    @staticmethod
    def generate_password(length: int = 12) -> str:
        """Generate a secure random password."""
        chars = string.ascii_letters + string.digits + "!@#$%^&*"
        return ''.join(secrets.choice(chars) for _ in range(length))

    # -----------------------------------------------------
    # Organization creation
    # -----------------------------------------------------

    def create_organization(self, name: str, contact_email: str, contact_phone: str = '', address: str = '') -> Tuple[Optional[int], Optional[str]]:
        """Create a new organization."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            # Check for existing organization
            cursor.execute("SELECT id FROM organizations WHERE name = ?", (name,))
            if cursor.fetchone():
                conn.close()
                return None, f"Organization '{name}' already exists"

            cursor.execute('''
                INSERT INTO organizations (name, org_type, contact_email, contact_phone, address, is_active)
                VALUES (?, ?, ?, ?, ?, 1)
            ''', (name, 'team', contact_email, contact_phone, address))

            org_id = cursor.lastrowid
            conn.commit()
            conn.close()

            logger.info(f"✅ Organization created: {name} (ID: {org_id})")
            return org_id, None

        except Exception as e:
            logger.error(f"❌ Create organization error: {e}")
            return None, str(e)

    # -----------------------------------------------------
    # License issuance
    # -----------------------------------------------------

    def issue_license(self, organization_id: int, duration_months: int = 12, max_users: int = 5, issued_by: str = 'System') -> Tuple[Optional[Dict], Optional[str]]:
        """Issue a license record for an organization."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            # Verify organization exists
            cursor.execute("SELECT name FROM organizations WHERE id = ?", (organization_id,))
            org = cursor.fetchone()
            if not org:
                conn.close()
                return None, "Organization not found"

            # Generate license details
            license_key = self.generate_license_key(org[0])
            start_date = datetime.utcnow()
            end_date = start_date + timedelta(days=duration_months * 30)

            # plan_id is mandatory per schema — use 1 as default
            plan_id = 1

            cursor.execute('''
                INSERT INTO licenses (
                    organization_id, license_key, plan_id, status, start_date, end_date,
                    max_users, current_users, auto_renew
                )
                VALUES (?, ?, ?, 'active', ?, ?, ?, 0, 0)
            ''', (organization_id, license_key, plan_id, start_date, end_date, max_users))

            license_id = cursor.lastrowid
            conn.commit()
            conn.close()

            license_data = {
                'id': license_id,
                'license_key': license_key,
                'organization_id': organization_id,
                'status': 'active',
                'start_date': start_date.isoformat(),
                'end_date': end_date.isoformat(),
                'max_users': max_users
            }

            logger.info(f"✅ License issued: {license_key} for org ID {organization_id}")
            return license_data, None

        except Exception as e:
            logger.error(f"❌ Issue license error: {e}")
            return None, str(e)

    # -----------------------------------------------------
    # Admin user creation
    # -----------------------------------------------------

    def create_admin_user(self, email: str, username: str, organization_id: int,
                          first_name: str = '', last_name: str = '',
                          auto_generate_password: bool = True,
                          password: Optional[str] = None) -> Tuple[Optional[Dict], Optional[str]]:
        """Create admin user for organization."""
        try:
            from src.auth_service import AuthService
            auth_service = AuthService(self.db_path)

            # Generate password if needed
            if auto_generate_password:
                password = self.generate_password()
            elif not password:
                return None, "Password required when auto_generate_password=False"

            # Register user
            user, error = auth_service.register_user(
                email=email,
                username=username,
                password=password,
                first_name=first_name,
                last_name=last_name,
                role='admin',
                organization_id=organization_id,
                created_by=None
            )

            if error:
                return None, error

            user_data = {
                'id': user.id,
                'email': user.email,
                'username': user.username,
                'first_name': user.first_name,
                'last_name': user.last_name,
                'organization_id': user.organization_id,
                'password': password
            }

            logger.info(f"✅ Admin user created: {email}")
            return user_data, None

        except Exception as e:
            logger.error(f"❌ Create admin user error: {e}")
            return None, str(e)

    # -----------------------------------------------------
    # Full deployment
    # -----------------------------------------------------

    def deploy_complete_client(self, org_name: str, contact_email: str, admin_email: str,
                               admin_username: str, license_duration_months: int = 12,
                               max_users: int = 5, contact_phone: str = '', address: str = '',
                               admin_first_name: str = '', admin_last_name: str = '',
                               issued_by: str = 'System') -> Tuple[Optional[ClientDeployment], Optional[str]]:
        """Create organization, issue license, and set up admin in one call."""
        try:
            # Step 1: Create org
            org_id, error = self.create_organization(org_name, contact_email, contact_phone, address)
            if error:
                return None, f"Organization creation failed: {error}"

            # Step 2: Issue license
            license_data, error = self.issue_license(organization_id=org_id, duration_months=license_duration_months, max_users=max_users, issued_by=issued_by)
            if error:
                return None, f"License issuance failed: {error}"

            # Step 3: Admin user
            admin_data, error = self.create_admin_user(
                email=admin_email,
                username=admin_username,
                organization_id=org_id,
                first_name=admin_first_name,
                last_name=admin_last_name,
                auto_generate_password=True
            )
            if error:
                return None, f"Admin user creation failed: {error}"

            # Step 4: Log deployment
            self.log_deployment(org_id, "Client Deployed", f"License {license_data['license_key']} issued", issued_by)

            # Step 5: Package
            deployment = ClientDeployment(
                organization={'id': org_id, 'name': org_name, 'contact_email': contact_email},
                license=license_data,
                admin_user={
                    'email': admin_data['email'],
                    'username': admin_data['username'],
                    'first_name': admin_data['first_name'],
                    'last_name': admin_data['last_name']
                },
                credentials={
                    'username': admin_data['username'],
                    'password': admin_data['password'],
                    'license_key': license_data['license_key']
                }
            )

            logger.info(f"✅ Full deployment completed for {org_name}")
            return deployment, None

        except Exception as e:
            logger.error(f"❌ Complete deployment error: {e}")
            return None, str(e)

    # -----------------------------------------------------
    # Logs & License Extension
    # -----------------------------------------------------

    def log_deployment(self, organization_id: int, action: str, details: str = '', performed_by: str = 'System'):
        """Record deployment actions."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO deployment_logs (organization_id, action, details, performed_by)
                VALUES (?, ?, ?, ?)
            ''', (organization_id, action, details, performed_by))
            conn.commit()
            conn.close()
        except Exception as e:
            logger.error(f"❌ Log deployment error: {e}")

    def get_all_clients(self) -> list:
        """Get all deployed clients"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            cursor.execute('''
                SELECT
                    o.id,
                    o.name,
                    o.contact_email,
                    o.contact_phone,
                    o.is_active,
                    o.created_at,
                    l.license_key,
                    l.status,
                    l.end_date,
                    l.max_users,
                    COUNT(u.id) as user_count
                FROM organizations o
                LEFT JOIN licenses l ON o.id = l.organization_id AND l.status = 'active'
                LEFT JOIN users u ON o.id = u.organization_id AND u.is_active = 1
                GROUP BY o.id
                ORDER BY o.created_at DESC
            ''')

            rows = cursor.fetchall()
            conn.close()

            clients = []
            for row in rows:
                clients.append({
                    'id': row[0],
                    'name': row[1],
                    'contact_email': row[2],
                    'contact_phone': row[3],
                    'is_active': bool(row[4]),
                    'created_at': row[5],
                    'license_key': row[6],
                    'license_status': row[7],
                    'expiry_date': row[8],
                    'max_users': row[9],
                    'current_users': row[10]
                })

            return clients

        except Exception as e:
            logger.error(f"❌ Get clients error: {e}")
            return []


    def extend_license(self, organization_id: int, additional_months: int, performed_by: str = 'System') -> Tuple[bool, Optional[str]]:
        """Extend license expiry."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute('SELECT id, end_date FROM licenses WHERE organization_id = ? AND status = "active" ORDER BY end_date DESC LIMIT 1', (organization_id,))
            row = cursor.fetchone()

            if not row:
                conn.close()
                return False, "No active license found"

            license_id, end_date_str = row
            current_end = datetime.fromisoformat(end_date_str)
            new_end = current_end + timedelta(days=additional_months * 30)

            cursor.execute('UPDATE licenses SET end_date = ?, updated_at = ? WHERE id = ?', (new_end, datetime.utcnow(), license_id))
            conn.commit()
            conn.close()

            self.log_deployment(organization_id, 'License Extended', f'Extended by {additional_months} months', performed_by)
            logger.info(f"✅ License extended for org {organization_id}")
            return True, None

        except Exception as e:
            logger.error(f"❌ Extend license error: {e}")
            return False, str(e)
