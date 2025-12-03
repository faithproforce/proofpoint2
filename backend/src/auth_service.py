"""
Authentication Service - B2B Compatible Version
Minimal changes to original - only adds organization_id support

File: src/auth_service.py (REPLACE EXISTING)
"""
import jwt
import bcrypt
from datetime import datetime, timedelta
from functools import wraps
from flask import request, jsonify, current_app
import sqlite3
from typing import Optional, Tuple, Dict

class User:
    """User model"""
    def __init__(self, id, email, username, password_hash, first_name='', last_name='',
                 role='analyst', is_active=True, created_at=None, created_by=None, organization_id=None):
        self.id = id
        self.email = email
        self.username = username
        self.password_hash = password_hash
        self.first_name = first_name
        self.last_name = last_name
        self.role = role
        self.is_active = is_active
        self.created_at = created_at or datetime.utcnow()
        self.created_by = created_by  # Track which admin created this user
        self.organization_id = organization_id  # NEW: Organization link

    def to_dict(self):
        """Convert user to dictionary"""
        return {
            'id': self.id,
            'email': self.email,
            'username': self.username,
            'first_name': self.first_name,
            'last_name': self.last_name,
            'role': self.role,
            'is_active': self.is_active,
            'organization_id': self.organization_id,
            'created_at': self.created_at.isoformat() if isinstance(self.created_at, datetime) else self.created_at,
            'created_by': self.created_by
        }


class AuthService:
    """Authentication service handling JWT tokens and user management"""

    def __init__(self, db_path='bank_statements.db'):
        self.db_path = db_path
        self.init_database()

    def init_database(self):
        """Initialize users table with role constraints"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT UNIQUE NOT NULL,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                first_name TEXT,
                last_name TEXT,
                role TEXT CHECK(role IN ('admin', 'analyst')) DEFAULT 'analyst',
                is_active INTEGER DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_login TIMESTAMP,
                created_by INTEGER,
                organization_id INTEGER,
                FOREIGN KEY (created_by) REFERENCES users(id),
                FOREIGN KEY (organization_id) REFERENCES organizations(id)
            )
        ''')

        conn.commit()
        conn.close()

    @staticmethod
    def hash_password(password: str) -> str:
        """Hash a password using bcrypt"""
        salt = bcrypt.gensalt(rounds=12)
        return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')

    @staticmethod
    def verify_password(password: str, password_hash: str) -> bool:
        """Verify a password against its hash"""
        return bcrypt.checkpw(password.encode('utf-8'), password_hash.encode('utf-8'))

    def register_user(self, email: str, username: str, password: str,
                      first_name: str = '', last_name: str = '',
                      role: str = 'analyst', created_by: Optional[int] = None,
                      organization_id: Optional[int] = None) -> Tuple[Optional[User], Optional[str]]:
        """
        Register a new user

        Args:
            email: User email
            username: Username
            password: Plain text password
            first_name: First name
            last_name: Last name
            role: 'admin' or 'analyst'
            created_by: ID of admin who created this user (None for first admin)
            organization_id: Organization ID (required for B2B model)
        """
        try:
            # Validate role
            if role not in ['admin', 'analyst']:
                return None, "Role must be either 'admin' or 'analyst'"

            # Validate password strength
            if len(password) < 8:
                return None, "Password must be at least 8 characters long"

            # Hash password
            password_hash = self.hash_password(password)

            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            # Check if user already exists
            cursor.execute('SELECT id FROM users WHERE email = ? OR username = ?',
                           (email, username))
            if cursor.fetchone():
                conn.close()
                return None, "Email or username already exists"

            # Insert new user
            cursor.execute('''
                INSERT INTO users (email, username, password_hash, first_name, last_name, role, created_by, organization_id)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (email, username, password_hash, first_name, last_name, role, created_by, organization_id))

            user_id = cursor.lastrowid
            conn.commit()
            conn.close()

            # Create user object
            user = User(user_id, email, username, password_hash, first_name, last_name, role, True, datetime.utcnow(), created_by, organization_id)
            return user, None

        except Exception as e:
            return None, f"Registration failed: {str(e)}"

    def authenticate_user(self, email: str, password: str) -> Tuple[Optional[User], Optional[str]]:
        """Authenticate user with email and password"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            # Find user by email or username (check both columns exist)
            cursor.execute("PRAGMA table_info(users)")
            columns = [column[1] for column in cursor.fetchall()]

            # Build query based on available columns
            if 'organization_id' in columns:
                query = '''
                    SELECT id, email, username, password_hash, first_name, last_name, role, is_active, created_at, created_by, organization_id
                    FROM users
                    WHERE email = ? OR username = ?
                '''
            else:
                query = '''
                    SELECT id, email, username, password_hash, first_name, last_name, role, is_active, created_at, created_by, NULL
                    FROM users
                    WHERE email = ? OR username = ?
                '''

            cursor.execute(query, (email, email))
            row = cursor.fetchone()

            if not row:
                conn.close()
                return None, "Invalid credentials"

            # Check if account is active
            if not row[7]:  # is_active
                conn.close()
                return None, "Account is disabled"

            # Verify password
            if not self.verify_password(password, row[3]):
                conn.close()
                return None, "Invalid credentials"

            # Update last login
            cursor.execute('UPDATE users SET last_login = ? WHERE id = ?',
                           (datetime.utcnow(), row[0]))
            conn.commit()
            conn.close()

            # Create user object
            user = User(row[0], row[1], row[2], row[3], row[4], row[5], row[6], row[7], row[8], row[9], row[10])
            return user, None

        except Exception as e:
            return None, f"Authentication failed: {str(e)}"

    def generate_token(self, user: User, token_type: str = 'access') -> str:
        """Generate JWT token"""
        expiration = datetime.utcnow() + (
            current_app.config['JWT_ACCESS_TOKEN_EXPIRES']
            if token_type == 'access'
            else current_app.config['JWT_REFRESH_TOKEN_EXPIRES']
        )

        payload = {
            'user_id': user.id,
            'email': user.email,
            'username': user.username,
            'role': user.role,
            'organization_id': user.organization_id,
            'type': token_type,
            'exp': expiration,
            'iat': datetime.utcnow()
        }

        token = jwt.encode(
            payload,
            current_app.config['JWT_SECRET_KEY'],
            algorithm=current_app.config['JWT_ALGORITHM']
        )

        return token

    def generate_tokens(self, user: User) -> Dict[str, str]:
        """Generate access and refresh tokens"""
        return {
            'access_token': self.generate_token(user, 'access'),
            'refresh_token': self.generate_token(user, 'refresh'),
            'token_type': 'Bearer'
        }

    def verify_token(self, token: str, token_type: str = 'access') -> Tuple[Optional[Dict], Optional[str]]:
        """Verify and decode JWT token"""
        try:
            payload = jwt.decode(
                token,
                current_app.config['JWT_SECRET_KEY'],
                algorithms=[current_app.config['JWT_ALGORITHM']]
            )

            # Check token type
            if payload.get('type') != token_type:
                return None, "Invalid token type"

            return payload, None

        except jwt.ExpiredSignatureError:
            return None, "Token has expired"
        except jwt.InvalidTokenError:
            return None, "Invalid token"
        except Exception as e:
            return None, f"Token verification failed: {str(e)}"

    def get_user_by_id(self, user_id: int) -> Optional[User]:
        """Get user by ID"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            # Check if organization_id column exists
            cursor.execute("PRAGMA table_info(users)")
            columns = [column[1] for column in cursor.fetchall()]

            if 'organization_id' in columns:
                query = '''
                    SELECT id, email, username, password_hash, first_name, last_name, role, is_active, created_at, created_by, organization_id
                    FROM users
                    WHERE id = ?
                '''
            else:
                query = '''
                    SELECT id, email, username, password_hash, first_name, last_name, role, is_active, created_at, created_by, NULL
                    FROM users
                    WHERE id = ?
                '''

            cursor.execute(query, (user_id,))
            row = cursor.fetchone()
            conn.close()

            if row:
                return User(row[0], row[1], row[2], row[3], row[4], row[5], row[6], row[7], row[8], row[9], row[10])

            return None

        except Exception:
            return None

    def get_team_members(self, admin_id: int) -> list:
        """Get all analysts created by a specific admin"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            # Check if organization_id column exists
            cursor.execute("PRAGMA table_info(users)")
            columns = [column[1] for column in cursor.fetchall()]

            if 'organization_id' in columns:
                query = '''
                    SELECT id, email, username, password_hash, first_name, last_name, role, is_active, created_at, created_by, organization_id
                    FROM users
                    WHERE created_by = ? AND role = 'analyst'
                    ORDER BY created_at DESC
                '''
            else:
                query = '''
                    SELECT id, email, username, password_hash, first_name, last_name, role, is_active, created_at, created_by, NULL
                    FROM users
                    WHERE created_by = ? AND role = 'analyst'
                    ORDER BY created_at DESC
                '''

            cursor.execute(query, (admin_id,))
            rows = cursor.fetchall()
            conn.close()

            team = []
            for row in rows:
                user = User(row[0], row[1], row[2], row[3], row[4], row[5], row[6], row[7], row[8], row[9], row[10])
                team.append(user)

            return team

        except Exception:
            return []


# Decorator for protected routes
def token_required(f):
    """Decorator to protect routes with JWT authentication"""
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None

        # Get token from header
        if 'Authorization' in request.headers:
            auth_header = request.headers['Authorization']
            try:
                token = auth_header.split(' ')[1]  # Bearer <token>
            except IndexError:
                return jsonify({'error': 'Invalid token format'}), 401

        if not token:
            return jsonify({'error': 'Authentication token is missing'}), 401

        # Verify token
        auth_service = AuthService()
        payload, error = auth_service.verify_token(token, 'access')

        if error:
            return jsonify({'error': error}), 401

        # Get user from database
        current_user = auth_service.get_user_by_id(payload['user_id'])

        if not current_user:
            return jsonify({'error': 'User not found'}), 401

        if not current_user.is_active:
            return jsonify({'error': 'Account is disabled'}), 401

        return f(current_user, *args, **kwargs)

    return decorated


def admin_required(f):
    """Decorator to restrict access to admin only"""
    @wraps(f)
    @token_required
    def decorated(current_user, *args, **kwargs):
        if current_user.role != 'admin':
            return jsonify({'error': 'Admin access required'}), 403
        return f(current_user, *args, **kwargs)
    return decorated


def role_required(*allowed_roles):
    """Decorator to restrict access based on user role"""
    def decorator(f):
        @wraps(f)
        @token_required
        def decorated(current_user, *args, **kwargs):
            if current_user.role not in allowed_roles:
                return jsonify({'error': 'Insufficient permissions'}), 403
            return f(current_user, *args, **kwargs)
        return decorated
    return decorator
