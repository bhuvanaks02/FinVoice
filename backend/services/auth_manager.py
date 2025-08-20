"""
Complete Authentication Manager for FinVoice
Handles JWT tokens, 2FA, wallet authentication, and role-based access control
"""

import os
import jwt
import redis
import bcrypt
import secrets
import json
import qrcode
import pyotp
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, List
from functools import wraps
from flask import request, jsonify, current_app
import psycopg2
from psycopg2.extras import RealDictCursor
from eth_account.messages import encode_defunct
from eth_account import Account
import re

logger = logging.getLogger(__name__)

class AuthenticationManager:
    """Complete authentication system with JWT, 2FA, and wallet auth"""
    
    def __init__(self, secret_key: str, redis_client: redis.Redis, db_connection_func):
        self.secret_key = secret_key
        self.redis_client = redis_client
        self.get_db_connection = db_connection_func
        self.access_token_expires = timedelta(hours=1)
        self.refresh_token_expires = timedelta(days=30)
        
        # Initialize database tables
        self._init_auth_tables()
    
    def _init_auth_tables(self):
        """Initialize authentication tables"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            # Enable UUID extension if not exists
            cursor.execute("CREATE EXTENSION IF NOT EXISTS \"uuid-ossp\"")
            
            # Create auth_users table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS auth_users (
                    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                    username VARCHAR(50) UNIQUE NOT NULL,
                    email VARCHAR(255) UNIQUE NOT NULL,
                    password_hash VARCHAR(255) NOT NULL,
                    full_name VARCHAR(255),
                    phone_number VARCHAR(20),
                    profile_picture_url TEXT,
                    wallet_address VARCHAR(42),
                    role VARCHAR(20) DEFAULT 'user',
                    is_verified BOOLEAN DEFAULT FALSE,
                    is_active BOOLEAN DEFAULT TRUE,
                    totp_secret VARCHAR(32),
                    backup_codes TEXT[],
                    last_login TIMESTAMP,
                    failed_login_attempts INTEGER DEFAULT 0,
                    account_locked_until TIMESTAMP,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Create auth_sessions table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS auth_sessions (
                    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                    user_id UUID NOT NULL REFERENCES auth_users(id) ON DELETE CASCADE,
                    session_token VARCHAR(255) UNIQUE NOT NULL,
                    refresh_token VARCHAR(255) UNIQUE,
                    expires_at TIMESTAMP NOT NULL,
                    device_info JSONB,
                    ip_address INET,
                    user_agent TEXT,
                    is_active BOOLEAN DEFAULT TRUE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Create auth_attempts table for rate limiting
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS auth_attempts (
                    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                    ip_address INET NOT NULL,
                    email VARCHAR(255),
                    attempt_type VARCHAR(50) NOT NULL,
                    success BOOLEAN DEFAULT FALSE,
                    user_agent TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            conn.commit()
            conn.close()
            logger.info("Authentication tables initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize auth tables: {e}")
            raise
    
    def hash_password(self, password: str) -> str:
        """Hash password using bcrypt"""
        salt = bcrypt.gensalt()
        return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')
    
    def verify_password(self, password: str, hashed: str) -> bool:
        """Verify password against hash"""
        return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))
    
    def generate_tokens(self, user_id: str, role: str = 'user') -> Dict[str, str]:
        """Generate JWT access and refresh tokens"""
        now = datetime.utcnow()
        
        # Access token payload
        access_payload = {
            'user_id': user_id,
            'role': role,
            'type': 'access',
            'iat': now,
            'exp': now + self.access_token_expires
        }
        
        # Refresh token payload
        refresh_payload = {
            'user_id': user_id,
            'type': 'refresh',
            'iat': now,
            'exp': now + self.refresh_token_expires
        }
        
        access_token = jwt.encode(access_payload, self.secret_key, algorithm='HS256')
        refresh_token = jwt.encode(refresh_payload, self.secret_key, algorithm='HS256')
        
        return {
            'access_token': access_token,
            'refresh_token': refresh_token,
            'expires_in': int(self.access_token_expires.total_seconds())
        }
    
    def verify_token(self, token: str, token_type: str = 'access') -> Optional[Dict[str, Any]]:
        """Verify JWT token and return payload"""
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=['HS256'])
            
            if payload.get('type') != token_type:
                return None
            
            # Check if token is blacklisted (skip if Redis not available)
            if self.redis_client and self.redis_client.get(f"blacklist:{token}"):
                return None
            
            return payload
            
        except jwt.ExpiredSignatureError:
            return None
        except jwt.InvalidTokenError:
            return None
    
    def blacklist_token(self, token: str):
        """Add token to blacklist"""
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=['HS256'])
            exp = payload.get('exp')
            if exp:
                ttl = exp - datetime.utcnow().timestamp()
                if ttl > 0:
                    self.redis_client.setex(f"blacklist:{token}", int(ttl), "1")
        except:
            pass
    
    def register_user(self, username: str, email: str, password: str, 
                     full_name: str = None, phone_number: str = None) -> Dict[str, Any]:
        """Register new user"""
        try:
            # Validate input
            if not self._validate_email(email):
                raise ValueError("Invalid email format")
            
            if not self._validate_password(password):
                raise ValueError("Password must be at least 8 characters with uppercase, lowercase, number, and special character")
            
            if not self._validate_username(username):
                raise ValueError("Username must be 3-50 characters, alphanumeric and underscores only")
            
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            # Check if user exists
            cursor.execute("SELECT id FROM auth_users WHERE email = %s OR username = %s", (email, username))
            if cursor.fetchone():
                raise ValueError("User already exists with this email or username")
            
            # Hash password
            password_hash = self.hash_password(password)
            
            # Generate TOTP secret for 2FA
            totp_secret = pyotp.random_base32()
            
            # Insert user
            cursor.execute("""
                INSERT INTO auth_users (username, email, password_hash, full_name, phone_number, totp_secret)
                VALUES (%s, %s, %s, %s, %s, %s)
                RETURNING id, created_at
            """, (username, email, password_hash, full_name, phone_number, totp_secret))
            
            user_data = cursor.fetchone()
            user_id = str(user_data['id'])
            
            conn.commit()
            conn.close()
            
            # Generate tokens
            tokens = self.generate_tokens(user_id, 'user')
            
            # Store session
            self._store_session(user_id, tokens['access_token'], tokens['refresh_token'])
            
            logger.info(f"User registered successfully: {email}")
            
            return {
                'user_id': user_id,
                'username': username,
                'email': email,
                'full_name': full_name,
                'totp_secret': totp_secret,
                **tokens
            }
            
        except Exception as e:
            logger.error(f"User registration failed: {e}")
            raise
    
    def login_user(self, email_or_username: str, password: str, totp_code: str = None) -> Dict[str, Any]:
        """Login user with email/username and password"""
        try:
            # Check rate limiting
            if not self._check_rate_limit(request.remote_addr, 'login'):
                raise ValueError("Too many login attempts. Please try again later.")
            
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            # Find user
            cursor.execute("""
                SELECT id, username, email, password_hash, role, is_active, is_verified, 
                       totp_secret, failed_login_attempts, account_locked_until
                FROM auth_users 
                WHERE email = %s OR username = %s
            """, (email_or_username, email_or_username))
            
            user = cursor.fetchone()
            if not user:
                self._log_auth_attempt(request.remote_addr, email_or_username, 'login', False)
                raise ValueError("Invalid credentials")
            
            # Check if account is locked
            if user['account_locked_until'] and user['account_locked_until'] > datetime.utcnow():
                raise ValueError("Account is temporarily locked due to multiple failed attempts")
            
            # Check if account is active
            if not user['is_active']:
                raise ValueError("Account is deactivated")
            
            # Verify password
            if not self.verify_password(password, user['password_hash']):
                self._handle_failed_login(str(user['id']), email_or_username)
                raise ValueError("Invalid credentials")
            
            # Check 2FA if enabled
            if user['totp_secret'] and not totp_code:
                raise ValueError("2FA code required")
            
            if user['totp_secret'] and totp_code:
                if not self._verify_totp(user['totp_secret'], totp_code):
                    self._handle_failed_login(str(user['id']), email_or_username)
                    raise ValueError("Invalid 2FA code")
            
            # Reset failed attempts
            cursor.execute("UPDATE auth_users SET failed_login_attempts = 0, last_login = %s WHERE id = %s", 
                         (datetime.utcnow(), user['id']))
            
            conn.commit()
            conn.close()
            
            # Generate tokens
            tokens = self.generate_tokens(str(user['id']), user['role'])
            
            # Store session
            self._store_session(str(user['id']), tokens['access_token'], tokens['refresh_token'])
            
            # Log successful attempt
            self._log_auth_attempt(request.remote_addr, email_or_username, 'login', True)
            
            logger.info(f"User logged in successfully: {user['email']}")
            
            return {
                'user_id': str(user['id']),
                'username': user['username'],
                'email': user['email'],
                'role': user['role'],
                'is_verified': user['is_verified'],
                **tokens
            }
            
        except Exception as e:
            logger.error(f"Login failed: {e}")
            raise
    
    def wallet_login(self, wallet_address: str, signature: str, message: str) -> Dict[str, Any]:
        """Login user with wallet signature"""
        try:
            # Validate Ethereum address format
            if not re.match(r'^0x[a-fA-F0-9]{40}$', wallet_address):
                raise ValueError("Invalid wallet address format")
            
            # Verify signature
            if not self._verify_wallet_signature(wallet_address, signature, message):
                raise ValueError("Invalid wallet signature")
            
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            # Find or create user with wallet
            cursor.execute("SELECT id, username, email, role, is_active FROM auth_users WHERE wallet_address = %s", 
                         (wallet_address,))
            user = cursor.fetchone()
            
            if not user:
                # Create new user with wallet
                username = f"user_{wallet_address[:8]}"
                email = f"{wallet_address[:8]}@wallet.finvoice.com"
                
                cursor.execute("""
                    INSERT INTO auth_users (username, email, password_hash, wallet_address, is_verified)
                    VALUES (%s, %s, %s, %s, %s)
                    RETURNING id, username, email, role
                """, (username, email, self.hash_password(secrets.token_hex(32)), wallet_address, True))
                
                user = cursor.fetchone()
                conn.commit()
            
            conn.close()
            
            # Generate tokens
            tokens = self.generate_tokens(str(user['id']), user['role'])
            
            # Store session
            self._store_session(str(user['id']), tokens['access_token'], tokens['refresh_token'])
            
            logger.info(f"Wallet login successful: {wallet_address}")
            
            return {
                'user_id': str(user['id']),
                'username': user['username'],
                'email': user['email'],
                'role': user['role'],
                'wallet_address': wallet_address,
                **tokens
            }
            
        except Exception as e:
            logger.error(f"Wallet login failed: {e}")
            raise
    
    def refresh_token(self, refresh_token: str) -> Dict[str, str]:
        """Refresh access token using refresh token"""
        try:
            payload = self.verify_token(refresh_token, 'refresh')
            if not payload:
                raise ValueError("Invalid refresh token")
            
            user_id = payload['user_id']
            
            # Get user role
            conn = self.get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT role FROM auth_users WHERE id = %s AND is_active = true", (user_id,))
            user = cursor.fetchone()
            conn.close()
            
            if not user:
                raise ValueError("User not found or inactive")
            
            # Generate new tokens
            tokens = self.generate_tokens(user_id, user['role'])
            
            # Blacklist old refresh token
            self.blacklist_token(refresh_token)
            
            # Store new session
            self._store_session(user_id, tokens['access_token'], tokens['refresh_token'])
            
            return tokens
            
        except Exception as e:
            logger.error(f"Token refresh failed: {e}")
            raise
    
    def logout_user(self, access_token: str, refresh_token: str = None):
        """Logout user and invalidate tokens"""
        try:
            # Blacklist tokens
            self.blacklist_token(access_token)
            if refresh_token:
                self.blacklist_token(refresh_token)
            
            # Deactivate session
            payload = jwt.decode(access_token, self.secret_key, algorithms=['HS256'])
            user_id = payload.get('user_id')
            
            if user_id:
                conn = self.get_db_connection()
                cursor = conn.cursor()
                cursor.execute("UPDATE auth_sessions SET is_active = false WHERE user_id = %s AND session_token = %s", 
                             (user_id, access_token))
                conn.commit()
                conn.close()
            
            logger.info(f"User logged out: {user_id}")
            
        except Exception as e:
            logger.error(f"Logout failed: {e}")
    
    def enable_2fa(self, user_id: str) -> Dict[str, str]:
        """Enable 2FA for user and return QR code"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute("SELECT email, totp_secret FROM auth_users WHERE id = %s", (user_id,))
            user = cursor.fetchone()
            
            if not user:
                raise ValueError("User not found")
            
            # Generate QR code
            totp_uri = pyotp.totp.TOTP(user['totp_secret']).provisioning_uri(
                name=user['email'],
                issuer_name="FinVoice"
            )
            
            qr = qrcode.QRCode(version=1, box_size=10, border=5)
            qr.add_data(totp_uri)
            qr.make(fit=True)
            
            # Convert QR code to base64
            from io import BytesIO
            import base64
            
            img = qr.make_image(fill_color="black", back_color="white")
            buffer = BytesIO()
            img.save(buffer, format='PNG')
            qr_code_data = base64.b64encode(buffer.getvalue()).decode()
            
            conn.close()
            
            return {
                'qr_code': f"data:image/png;base64,{qr_code_data}",
                'secret': user['totp_secret'],
                'manual_entry_key': user['totp_secret']
            }
            
        except Exception as e:
            logger.error(f"2FA enable failed: {e}")
            raise
    
    def verify_2fa(self, user_id: str, totp_code: str) -> bool:
        """Verify 2FA code"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute("SELECT totp_secret FROM auth_users WHERE id = %s", (user_id,))
            user = cursor.fetchone()
            conn.close()
            
            if not user or not user['totp_secret']:
                return False
            
            return self._verify_totp(user['totp_secret'], totp_code)
            
        except Exception as e:
            logger.error(f"2FA verification failed: {e}")
            return False
    
    def require_auth(self):
        """Decorator to require authentication"""
        def decorator(f):
            @wraps(f)
            def decorated_function(*args, **kwargs):
                auth_header = request.headers.get('Authorization')
                if not auth_header or not auth_header.startswith('Bearer '):
                    return jsonify({'error': 'Authentication required'}), 401
                
                token = auth_header.split(' ')[1]
                payload = self.verify_token(token)
                
                if not payload:
                    return jsonify({'error': 'Invalid or expired token'}), 401
                
                # Add user info to request context
                request.current_user_id = payload['user_id']
                request.current_user_role = payload.get('role', 'user')
                
                return f(*args, **kwargs)
            return decorated_function
        return decorator
    
    def require_role(self, required_role: str):
        """Decorator to require specific role"""
        def decorator(f):
            @wraps(f)
            def decorated_function(*args, **kwargs):
                auth_header = request.headers.get('Authorization')
                if not auth_header or not auth_header.startswith('Bearer '):
                    return jsonify({'error': 'Authentication required'}), 401
                
                token = auth_header.split(' ')[1]
                payload = self.verify_token(token)
                
                if not payload:
                    return jsonify({'error': 'Invalid or expired token'}), 401
                
                user_role = payload.get('role', 'user')
                if user_role != required_role and user_role != 'admin':
                    return jsonify({'error': 'Insufficient permissions'}), 403
                
                # Add user info to request context
                request.current_user_id = payload['user_id']
                request.current_user_role = user_role
                
                return f(*args, **kwargs)
            return decorated_function
        return decorator
    
    # Helper methods
    def _validate_email(self, email: str) -> bool:
        """Validate email format"""
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return re.match(pattern, email) is not None
    
    def _validate_password(self, password: str) -> bool:
        """Validate password strength"""
        if len(password) < 8:
            return False
        
        has_upper = any(c.isupper() for c in password)
        has_lower = any(c.islower() for c in password)
        has_digit = any(c.isdigit() for c in password)
        has_special = any(c in "!@#$%^&*()_+-=[]{}|;:,.<>?" for c in password)
        
        return has_upper and has_lower and has_digit and has_special
    
    def _validate_username(self, username: str) -> bool:
        """Validate username format"""
        if not (3 <= len(username) <= 50):
            return False
        return re.match(r'^[a-zA-Z0-9_]+$', username) is not None
    
    def _verify_totp(self, secret: str, code: str) -> bool:
        """Verify TOTP code"""
        totp = pyotp.TOTP(secret)
        return totp.verify(code, valid_window=1)
    
    def _verify_wallet_signature(self, wallet_address: str, signature: str, message: str) -> bool:
        """Verify wallet signature"""
        try:
            message_hash = encode_defunct(text=message)
            recovered_address = Account.recover_message(message_hash, signature=signature)
            return recovered_address.lower() == wallet_address.lower()
        except:
            return False
    
    def _store_session(self, user_id: str, access_token: str, refresh_token: str):
        """Store session in database"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            device_info = {
                'user_agent': request.headers.get('User-Agent'),
                'ip_address': request.remote_addr
            }
            
            cursor.execute("""
                INSERT INTO auth_sessions (user_id, session_token, refresh_token, expires_at, device_info, ip_address, user_agent)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (
                user_id, access_token, refresh_token,
                datetime.utcnow() + self.access_token_expires,
                json.dumps(device_info), request.remote_addr, request.headers.get('User-Agent')
            ))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            logger.error(f"Failed to store session: {e}")
    
    def _check_rate_limit(self, ip_address: str, attempt_type: str, max_attempts: int = 5, window_minutes: int = 15) -> bool:
        """Check rate limiting for authentication attempts"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            since = datetime.utcnow() - timedelta(minutes=window_minutes)
            cursor.execute("""
                SELECT COUNT(*) as attempt_count
                FROM auth_attempts 
                WHERE ip_address = %s AND attempt_type = %s AND created_at > %s
            """, (ip_address, attempt_type, since))
            
            result = cursor.fetchone()
            conn.close()
            
            return result['attempt_count'] < max_attempts
            
        except Exception as e:
            logger.error(f"Rate limit check failed: {e}")
            return True  # Allow on error
    
    def _log_auth_attempt(self, ip_address: str, email: str, attempt_type: str, success: bool):
        """Log authentication attempt"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT INTO auth_attempts (ip_address, email, attempt_type, success, user_agent)
                VALUES (%s, %s, %s, %s, %s)
            """, (ip_address, email, attempt_type, success, request.headers.get('User-Agent')))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            logger.error(f"Failed to log auth attempt: {e}")
    
    def _handle_failed_login(self, user_id: str, email: str):
        """Handle failed login attempt"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            # Increment failed attempts
            cursor.execute("""
                UPDATE auth_users 
                SET failed_login_attempts = failed_login_attempts + 1
                WHERE id = %s
            """, (user_id,))
            
            # Check if should lock account
            cursor.execute("SELECT failed_login_attempts FROM auth_users WHERE id = %s", (user_id,))
            result = cursor.fetchone()
            
            if result and result['failed_login_attempts'] >= 5:
                # Lock account for 30 minutes
                lock_until = datetime.utcnow() + timedelta(minutes=30)
                cursor.execute("UPDATE auth_users SET account_locked_until = %s WHERE id = %s", 
                             (lock_until, user_id))
            
            conn.commit()
            conn.close()
            
            # Log failed attempt
            self._log_auth_attempt(request.remote_addr, email, 'login', False)
            
        except Exception as e:
            logger.error(f"Failed to handle login failure: {e}")


def create_auth_manager(secret_key: str, redis_client: redis.Redis, db_connection_func) -> AuthenticationManager:
    """Factory function to create authentication manager"""
    return AuthenticationManager(secret_key, redis_client, db_connection_func)