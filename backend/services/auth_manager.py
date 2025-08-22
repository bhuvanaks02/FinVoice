"""
Simple Authentication Manager for FinVoice Phase 1
Basic JWT authentication with PostgreSQL
"""

import jwt
import bcrypt
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, Optional
from functools import wraps
from flask import request, jsonify
import psycopg2
from psycopg2.extras import RealDictCursor
import re

logger = logging.getLogger(__name__)

class SimpleAuthManager:
    """Simple authentication system for Phase 1"""
    
    def __init__(self, secret_key: str, db_connection_func):
        self.secret_key = secret_key
        self.get_db_connection = db_connection_func
        self.access_token_expires = timedelta(hours=24)
        
        # Initialize database tables
        self._init_auth_tables()
    
    def _init_auth_tables(self):
        """Initialize simple authentication table"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            # Simple users table for Phase 1
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id SERIAL PRIMARY KEY,
                    username VARCHAR(50) UNIQUE NOT NULL,
                    email VARCHAR(255) UNIQUE NOT NULL,
                    password_hash VARCHAR(255) NOT NULL,
                    full_name VARCHAR(255),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            conn.commit()
            conn.close()
            logger.info("Simple auth table initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize auth table: {e}")
            raise
    
    def hash_password(self, password: str) -> str:
        """Hash password using bcrypt"""
        salt = bcrypt.gensalt()
        return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')
    
    def verify_password(self, password: str, hashed: str) -> bool:
        """Verify password against hash"""
        return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))
    
    def generate_token(self, user_id: int) -> Dict[str, str]:
        """Generate simple JWT access token"""
        now = datetime.utcnow()
        
        payload = {
            'user_id': user_id,
            'iat': now,
            'exp': now + self.access_token_expires
        }
        
        token = jwt.encode(payload, self.secret_key, algorithm='HS256')
        
        return {
            'access_token': token,
            'expires_in': int(self.access_token_expires.total_seconds())
        }
    
    def verify_token(self, token: str) -> Optional[Dict[str, Any]]:
        """Verify JWT token and return payload"""
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=['HS256'])
            return payload
            
        except jwt.ExpiredSignatureError:
            return None
        except jwt.InvalidTokenError:
            return None
    
    def register_user(self, username: str, email: str, password: str, full_name: str = None) -> Dict[str, Any]:
        """Register new user"""
        try:
            # Validate input
            if not self._validate_email(email):
                raise ValueError("Invalid email format")
            
            if len(password) < 6:
                raise ValueError("Password must be at least 6 characters")
            
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            # Check if user exists
            cursor.execute("SELECT id FROM users WHERE email = %s OR username = %s", (email, username))
            if cursor.fetchone():
                raise ValueError("User already exists with this email or username")
            
            # Hash password
            password_hash = self.hash_password(password)
            
            # Insert user
            cursor.execute("""
                INSERT INTO users (username, email, password_hash, full_name)
                VALUES (%s, %s, %s, %s)
                RETURNING id
            """, (username, email, password_hash, full_name))
            
            user_id = cursor.fetchone()['id']
            
            conn.commit()
            conn.close()
            
            # Generate token
            tokens = self.generate_token(user_id)
            
            logger.info(f"User registered successfully: {email}")
            
            return {
                'user_id': user_id,
                'username': username,
                'email': email,
                'full_name': full_name,
                **tokens
            }
            
        except Exception as e:
            logger.error(f"User registration failed: {e}")
            raise
    
    def login_user(self, email_or_username: str, password: str) -> Dict[str, Any]:
        """Login user with email/username and password"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            # Find user
            cursor.execute("""
                SELECT id, username, email, password_hash, full_name
                FROM users 
                WHERE email = %s OR username = %s
            """, (email_or_username, email_or_username))
            
            user = cursor.fetchone()
            if not user:
                raise ValueError("Invalid credentials")
            
            # Verify password
            if not self.verify_password(password, user['password_hash']):
                raise ValueError("Invalid credentials")
            
            conn.close()
            
            # Generate token
            tokens = self.generate_token(user['id'])
            
            logger.info(f"User logged in successfully: {user['email']}")
            
            return {
                'user_id': user['id'],
                'username': user['username'],
                'email': user['email'],
                'full_name': user['full_name'],
                **tokens
            }
            
        except Exception as e:
            logger.error(f"Login failed: {e}")
            raise
    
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
                
                return f(*args, **kwargs)
            return decorated_function
        return decorator
    
    def _validate_email(self, email: str) -> bool:
        """Validate email format"""
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return re.match(pattern, email) is not None


def create_auth_manager(secret_key: str, db_connection_func) -> SimpleAuthManager:
    """Factory function to create authentication manager"""
    return SimpleAuthManager(secret_key, db_connection_func)