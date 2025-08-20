"""
Advanced Credential Security Service for FinVoice
Secure session management, credential encryption, and advanced security features
"""

import os
import json
import logging
import time
import asyncio
import hashlib
import secrets
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
import jwt
import redis
from dataclasses import dataclass, asdict
import base64

from models.database import get_db_manager

logger = logging.getLogger(__name__)

@dataclass
class SecuritySession:
    session_id: str
    user_id: str
    platform: str
    encrypted_credentials: bytes
    session_key: bytes
    expires_at: datetime
    created_at: datetime
    last_accessed: datetime
    access_count: int
    device_fingerprint: str
    ip_address: str
    status: str  # 'active', 'expired', 'revoked', 'suspicious'

@dataclass
class SecurityEvent:
    event_id: str
    user_id: str
    event_type: str  # 'login', 'credential_access', 'suspicious_activity', 'session_expired'
    severity: str    # 'low', 'medium', 'high', 'critical'
    details: Dict[str, Any]
    timestamp: datetime
    ip_address: str
    user_agent: str

class CredentialSecurityService:
    """Advanced credential security with session management"""
    
    def __init__(self):
        self.db_manager = get_db_manager()
        
        # Redis for session storage
        self.redis_client = redis.Redis(
            host=os.getenv('REDIS_HOST', 'localhost'),
            port=int(os.getenv('REDIS_PORT', 6379)),
            db=1,  # Different DB for security sessions
            decode_responses=False
        )
        
        # Master encryption key (should be from environment in production)
        master_key_env = os.getenv('MASTER_ENCRYPTION_KEY')
        if master_key_env:
            try:
                # Try to decode as base64 if it looks like a base64 string
                if len(master_key_env) == 44 and master_key_env.endswith('='):
                    self.master_key = base64.b64decode(master_key_env)
                else:
                    self.master_key = master_key_env.encode()
            except:
                # If base64 decode fails, use as string
                self.master_key = master_key_env.encode()
        else:
            # Generate new key if not provided
            self.master_key = Fernet.generate_key()
        
        # Session settings
        self.session_timeout_minutes = 30
        self.max_sessions_per_user = 5
        self.max_failed_attempts = 3
        self.suspicious_activity_threshold = 10
        
        # Security thresholds
        self.security_config = {
            'password_min_length': 8,
            'require_2fa': False,  # Can be enabled per user
            'session_rotation_hours': 24,
            'failed_attempt_lockout_minutes': 15,
            'suspicious_activity_lockout_hours': 2
        }
        
        logger.info("Advanced Credential Security Service initialized")
    
    async def create_secure_session(self, user_id: str, platform: str, credentials: Dict[str, str],
                                  device_info: Dict[str, Any]) -> Dict[str, Any]:
        """Create secure session with encrypted credentials"""
        try:
            # Generate session ID and encryption key
            session_id = self._generate_session_id()
            session_key = self._generate_session_key(user_id, platform)
            
            # Encrypt credentials
            encrypted_credentials = self._encrypt_credentials(credentials, session_key)
            
            # Device fingerprinting
            device_fingerprint = self._generate_device_fingerprint(device_info)
            
            # Check for existing sessions and enforce limits
            await self._cleanup_expired_sessions(user_id)
            active_sessions = await self._get_active_sessions(user_id, platform)
            
            if len(active_sessions) >= self.max_sessions_per_user:
                # Revoke oldest session
                oldest_session = min(active_sessions, key=lambda x: x['last_accessed'])
                await self._revoke_session(oldest_session['session_id'], 'session_limit_exceeded')
            
            # Create session object
            session = SecuritySession(
                session_id=session_id,
                user_id=user_id,
                platform=platform,
                encrypted_credentials=encrypted_credentials,
                session_key=session_key,
                expires_at=datetime.now() + timedelta(minutes=self.session_timeout_minutes),
                created_at=datetime.now(),
                last_accessed=datetime.now(),
                access_count=0,
                device_fingerprint=device_fingerprint,
                ip_address=device_info.get('ip_address', 'unknown'),
                status='active'
            )
            
            # Store session in Redis and database
            await self._store_session(session)
            
            # Log security event
            await self._log_security_event(user_id, 'session_created', 'low', {
                'session_id': session_id,
                'platform': platform,
                'device_fingerprint': device_fingerprint
            }, device_info.get('ip_address'), device_info.get('user_agent', ''))
            
            # Generate secure session token for client
            session_token = self._generate_session_token(session)
            
            return {
                'success': True,
                'session_token': session_token,
                'expires_at': session.expires_at.isoformat(),
                'session_id': session_id,
                'security_level': self._calculate_security_level(device_info)
            }
            
        except Exception as e:
            logger.error(f"Secure session creation failed: {e}")
            return {
                'success': False,
                'error': 'Failed to create secure session'
            }
    
    async def access_credentials(self, session_token: str, user_id: str, 
                               access_context: Dict[str, Any]) -> Dict[str, Any]:
        """Securely access encrypted credentials"""
        try:
            # Validate session token
            session = await self._validate_session_token(session_token, user_id)
            if not session:
                return {
                    'success': False,
                    'error': 'Invalid or expired session'
                }
            
            # Check for suspicious activity
            if await self._detect_suspicious_activity(session, access_context):
                await self._handle_suspicious_activity(session, access_context)
                return {
                    'success': False,
                    'error': 'Suspicious activity detected. Session revoked.'
                }
            
            # Decrypt credentials
            credentials = self._decrypt_credentials(session.encrypted_credentials, session.session_key)
            
            # Update session access
            await self._update_session_access(session)
            
            # Log access event
            await self._log_security_event(session.user_id, 'credential_access', 'medium', {
                'session_id': session.session_id,
                'platform': session.platform,
                'access_reason': access_context.get('reason', 'unknown')
            }, access_context.get('ip_address'), access_context.get('user_agent', ''))
            
            return {
                'success': True,
                'credentials': credentials,
                'session_expires_at': session.expires_at.isoformat()
            }
            
        except Exception as e:
            logger.error(f"Credential access failed: {e}")
            return {
                'success': False,
                'error': 'Failed to access credentials'
            }
    
    async def rotate_session_credentials(self, session_token: str, user_id: str,
                                       new_credentials: Dict[str, str]) -> Dict[str, Any]:
        """Rotate credentials in existing session"""
        try:
            session = await self._validate_session_token(session_token, user_id)
            if not session:
                return {
                    'success': False,
                    'error': 'Invalid session'
                }
            
            # Generate new session key
            new_session_key = self._generate_session_key(user_id, session.platform)
            
            # Encrypt new credentials
            new_encrypted_credentials = self._encrypt_credentials(new_credentials, new_session_key)
            
            # Update session
            session.encrypted_credentials = new_encrypted_credentials
            session.session_key = new_session_key
            session.last_accessed = datetime.now()
            
            # Store updated session
            await self._store_session(session)
            
            # Log rotation event
            await self._log_security_event(user_id, 'credentials_rotated', 'medium', {
                'session_id': session.session_id,
                'platform': session.platform
            }, session.ip_address, '')
            
            return {
                'success': True,
                'message': 'Credentials rotated successfully'
            }
            
        except Exception as e:
            logger.error(f"Credential rotation failed: {e}")
            return {
                'success': False,
                'error': 'Failed to rotate credentials'
            }
    
    async def revoke_session(self, session_token: str, user_id: str, reason: str = 'user_requested') -> Dict[str, Any]:
        """Revoke a secure session"""
        try:
            session = await self._validate_session_token(session_token, user_id)
            if not session:
                return {
                    'success': False,
                    'error': 'Session not found'
                }
            
            await self._revoke_session(session.session_id, reason)
            
            return {
                'success': True,
                'message': 'Session revoked successfully'
            }
            
        except Exception as e:
            logger.error(f"Session revocation failed: {e}")
            return {
                'success': False,
                'error': 'Failed to revoke session'
            }
    
    async def get_user_security_status(self, user_id: str) -> Dict[str, Any]:
        """Get comprehensive security status for user"""
        try:
            # Get active sessions
            active_sessions = await self._get_active_sessions(user_id)
            
            # Get recent security events
            recent_events = await self._get_recent_security_events(user_id, limit=10)
            
            # Calculate security score
            security_score = await self._calculate_user_security_score(user_id)
            
            # Check for active threats
            active_threats = await self._check_active_threats(user_id)
            
            return {
                'success': True,
                'security_score': security_score,
                'active_sessions': len(active_sessions),
                'session_details': [
                    {
                        'platform': session['platform'],
                        'created_at': session['created_at'],
                        'last_accessed': session['last_accessed'],
                        'device_fingerprint': session['device_fingerprint'][:10] + '...',
                        'status': session['status']
                    } for session in active_sessions
                ],
                'recent_events': recent_events,
                'active_threats': active_threats,
                'security_recommendations': await self._generate_security_recommendations(user_id)
            }
            
        except Exception as e:
            logger.error(f"Security status retrieval failed: {e}")
            return {
                'success': False,
                'error': 'Failed to get security status'
            }
    
    def _generate_session_id(self) -> str:
        """Generate cryptographically secure session ID"""
        return secrets.token_urlsafe(32)
    
    def _generate_session_key(self, user_id: str, platform: str) -> bytes:
        """Generate session-specific encryption key"""
        # Use PBKDF2 to derive key from master key + session info
        salt = f"{user_id}:{platform}:{time.time()}".encode()
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )
        return kdf.derive(self.master_key)
    
    def _encrypt_credentials(self, credentials: Dict[str, str], key: bytes) -> bytes:
        """Encrypt credentials using AES-GCM"""
        try:
            # Convert credentials to JSON
            credentials_json = json.dumps(credentials).encode()
            
            # Generate random IV
            iv = os.urandom(12)  # 96-bit IV for GCM
            
            # Create cipher
            cipher = Cipher(algorithms.AES(key), modes.GCM(iv))
            encryptor = cipher.encryptor()
            
            # Encrypt
            ciphertext = encryptor.update(credentials_json) + encryptor.finalize()
            
            # Combine IV + tag + ciphertext
            return iv + encryptor.tag + ciphertext
            
        except Exception as e:
            logger.error(f"Credential encryption failed: {e}")
            raise
    
    def _decrypt_credentials(self, encrypted_data: bytes, key: bytes) -> Dict[str, str]:
        """Decrypt credentials using AES-GCM"""
        try:
            # Extract components
            iv = encrypted_data[:12]
            tag = encrypted_data[12:28]
            ciphertext = encrypted_data[28:]
            
            # Create cipher
            cipher = Cipher(algorithms.AES(key), modes.GCM(iv, tag))
            decryptor = cipher.decryptor()
            
            # Decrypt
            plaintext = decryptor.update(ciphertext) + decryptor.finalize()
            
            # Parse JSON
            return json.loads(plaintext.decode())
            
        except Exception as e:
            logger.error(f"Credential decryption failed: {e}")
            raise
    
    def _generate_device_fingerprint(self, device_info: Dict[str, Any]) -> str:
        """Generate device fingerprint for session tracking"""
        fingerprint_data = {
            'user_agent': device_info.get('user_agent', ''),
            'screen_resolution': device_info.get('screen_resolution', ''),
            'timezone': device_info.get('timezone', ''),
            'language': device_info.get('language', ''),
            'platform': device_info.get('platform', ''),
            'ip_class': device_info.get('ip_address', '').split('.')[0] if device_info.get('ip_address') else ''
        }
        
        fingerprint_string = json.dumps(fingerprint_data, sort_keys=True)
        return hashlib.sha256(fingerprint_string.encode()).hexdigest()
    
    def _generate_session_token(self, session: SecuritySession) -> str:
        """Generate JWT session token"""
        payload = {
            'session_id': session.session_id,
            'user_id': session.user_id,
            'platform': session.platform,
            'exp': int(session.expires_at.timestamp()),
            'iat': int(session.created_at.timestamp())
        }
        
        # Use session key as JWT secret (additional security)
        return jwt.encode(payload, session.session_key, algorithm='HS256')
    
    async def _validate_session_token(self, token: str, user_id: str) -> Optional[SecuritySession]:
        """Validate session token and return session"""
        try:
            # First decode without verification to get session_id
            unverified = jwt.decode(token, options={"verify_signature": False})
            session_id = unverified.get('session_id')
            
            if not session_id:
                return None
            
            # Get session from Redis
            session = await self._get_session(session_id)
            if not session or session.user_id != user_id:
                return None
            
            # Verify token with session key
            try:
                payload = jwt.decode(token, session.session_key, algorithms=['HS256'])
            except jwt.InvalidTokenError:
                return None
            
            # Check if session is still valid
            if session.status != 'active' or datetime.now() > session.expires_at:
                await self._revoke_session(session_id, 'expired')
                return None
            
            return session
            
        except Exception as e:
            logger.error(f"Session token validation failed: {e}")
            return None
    
    async def _store_session(self, session: SecuritySession):
        """Store session in Redis and database"""
        try:
            # Store in Redis for fast access
            session_data = asdict(session)
            session_data['encrypted_credentials'] = base64.b64encode(session.encrypted_credentials).decode()
            session_data['session_key'] = base64.b64encode(session.session_key).decode()
            session_data['expires_at'] = session.expires_at.isoformat()
            session_data['created_at'] = session.created_at.isoformat()
            session_data['last_accessed'] = session.last_accessed.isoformat()
            
            # Store with TTL
            ttl_seconds = int((session.expires_at - datetime.now()).total_seconds())
            self.redis_client.setex(
                f"session:{session.session_id}", 
                ttl_seconds, 
                json.dumps(session_data)
            )
            
            # Store in database for audit trail
            self.db_manager.store_security_session(session_data)
            
        except Exception as e:
            logger.error(f"Session storage failed: {e}")
            raise
    
    async def _get_session(self, session_id: str) -> Optional[SecuritySession]:
        """Get session from Redis"""
        try:
            session_data = self.redis_client.get(f"session:{session_id}")
            if not session_data:
                return None
            
            data = json.loads(session_data)
            
            # Convert back to proper types
            data['encrypted_credentials'] = base64.b64decode(data['encrypted_credentials'])
            data['session_key'] = base64.b64decode(data['session_key'])
            data['expires_at'] = datetime.fromisoformat(data['expires_at'])
            data['created_at'] = datetime.fromisoformat(data['created_at'])
            data['last_accessed'] = datetime.fromisoformat(data['last_accessed'])
            
            return SecuritySession(**data)
            
        except Exception as e:
            logger.error(f"Session retrieval failed: {e}")
            return None
    
    async def _revoke_session(self, session_id: str, reason: str):
        """Revoke a session"""
        try:
            # Remove from Redis
            self.redis_client.delete(f"session:{session_id}")
            
            # Update in database
            self.db_manager.revoke_security_session(session_id, reason)
            
        except Exception as e:
            logger.error(f"Session revocation failed: {e}")
    
    async def _detect_suspicious_activity(self, session: SecuritySession, 
                                        access_context: Dict[str, Any]) -> bool:
        """Detect suspicious activity patterns"""
        try:
            suspicious_indicators = 0
            
            # Check IP address change
            current_ip = access_context.get('ip_address', '')
            if current_ip and current_ip != session.ip_address:
                suspicious_indicators += 2
            
            # Check excessive access frequency
            if session.access_count > self.suspicious_activity_threshold:
                suspicious_indicators += 3
            
            # Check device fingerprint mismatch
            current_device_fp = self._generate_device_fingerprint(access_context)
            if current_device_fp != session.device_fingerprint:
                suspicious_indicators += 1
            
            # Check unusual access patterns (time-based)
            current_hour = datetime.now().hour
            if current_hour < 6 or current_hour > 23:  # Late night access
                suspicious_indicators += 1
            
            return suspicious_indicators >= 3
            
        except Exception as e:
            logger.error(f"Suspicious activity detection failed: {e}")
            return False
    
    async def _handle_suspicious_activity(self, session: SecuritySession, context: Dict[str, Any]):
        """Handle detected suspicious activity"""
        try:
            # Revoke session immediately
            await self._revoke_session(session.session_id, 'suspicious_activity')
            
            # Log critical security event
            await self._log_security_event(session.user_id, 'suspicious_activity', 'critical', {
                'session_id': session.session_id,
                'platform': session.platform,
                'indicators': context,
                'action_taken': 'session_revoked'
            }, context.get('ip_address'), context.get('user_agent', ''))
            
            # Lock user temporarily if multiple suspicious sessions
            suspicious_sessions = await self._count_recent_suspicious_activity(session.user_id)
            if suspicious_sessions >= 3:
                await self._temporary_lock_user(session.user_id, hours=2)
            
        except Exception as e:
            logger.error(f"Suspicious activity handling failed: {e}")
    
    async def _log_security_event(self, user_id: str, event_type: str, severity: str,
                                details: Dict[str, Any], ip_address: str, user_agent: str):
        """Log security event"""
        try:
            event = SecurityEvent(
                event_id=secrets.token_hex(16),
                user_id=user_id,
                event_type=event_type,
                severity=severity,
                details=details,
                timestamp=datetime.now(),
                ip_address=ip_address,
                user_agent=user_agent
            )
            
            # Store in database
            self.db_manager.store_security_event(asdict(event))
            
            # Alert on high/critical severity
            if severity in ['high', 'critical']:
                await self._send_security_alert(event)
            
        except Exception as e:
            logger.error(f"Security event logging failed: {e}")
    
    async def _send_security_alert(self, event: SecurityEvent):
        """Send security alert for critical events"""
        try:
            # In production, this would send email/SMS alerts
            logger.warning(f"SECURITY ALERT: {event.event_type} for user {event.user_id}")
            
            # Store alert in notifications table
            self.db_manager.create_notification(event.user_id, {
                'type': 'security_alert',
                'title': 'Security Alert',
                'message': f'Suspicious {event.event_type} detected on your account',
                'severity': event.severity,
                'event_details': event.details
            })
            
        except Exception as e:
            logger.error(f"Security alert sending failed: {e}")
    
    async def _calculate_user_security_score(self, user_id: str) -> int:
        """Calculate user's security score (0-100)"""
        try:
            score = 50  # Base score
            
            # Check recent security events
            recent_events = await self._get_recent_security_events(user_id, limit=50)
            
            # Penalize for suspicious activities
            suspicious_events = [e for e in recent_events if e['severity'] in ['high', 'critical']]
            score -= len(suspicious_events) * 10
            
            # Reward for good practices
            successful_logins = [e for e in recent_events if e['event_type'] == 'session_created']
            if len(successful_logins) > 0:
                score += min(len(successful_logins) * 2, 20)
            
            # Check session management
            active_sessions = await self._get_active_sessions(user_id)
            if len(active_sessions) <= 2:  # Good session hygiene
                score += 10
            
            # Ensure score is within bounds
            return max(0, min(100, score))
            
        except Exception as e:
            logger.error(f"Security score calculation failed: {e}")
            return 50
    
    async def _get_active_sessions(self, user_id: str, platform: str = None) -> List[Dict[str, Any]]:
        """Get active sessions for user"""
        try:
            return self.db_manager.get_active_security_sessions(user_id, platform)
        except Exception as e:
            logger.error(f"Failed to get active sessions: {e}")
            return []
    
    async def _get_recent_security_events(self, user_id: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent security events for user"""
        try:
            return self.db_manager.get_recent_security_events(user_id, limit)
        except Exception as e:
            logger.error(f"Failed to get recent security events: {e}")
            return []
    
    async def _cleanup_expired_sessions(self, user_id: str):
        """Clean up expired sessions for user"""
        try:
            expired_sessions = self.db_manager.get_expired_security_sessions(user_id)
            for session in expired_sessions:
                await self._revoke_session(session['session_id'], 'expired')
        except Exception as e:
            logger.error(f"Session cleanup failed: {e}")
    
    async def _update_session_access(self, session: SecuritySession):
        """Update session last access time"""
        try:
            session.last_accessed = datetime.now()
            session.access_count += 1
            
            # Update in Redis
            await self._store_session(session)
            
        except Exception as e:
            logger.error(f"Session access update failed: {e}")
    
    def _calculate_security_level(self, device_info: Dict[str, Any]) -> str:
        """Calculate security level based on device info"""
        score = 0
        
        # Check for secure connection
        if device_info.get('secure_connection', False):
            score += 2
        
        # Check device type
        if device_info.get('device_type') == 'mobile':
            score += 1
        
        # Check for known device
        if device_info.get('known_device', False):
            score += 1
        
        if score >= 3:
            return 'high'
        elif score >= 2:
            return 'medium'
        else:
            return 'low'

# Global service instance
credential_security_service: Optional[CredentialSecurityService] = None

def get_credential_security_service() -> CredentialSecurityService:
    """Get global credential security service instance"""
    global credential_security_service
    if credential_security_service is None:
        credential_security_service = CredentialSecurityService()
    return credential_security_service