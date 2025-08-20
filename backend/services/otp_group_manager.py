"""
OTP-Based Group Management System for FinVoice
Secure user verification before adding to groups with username search
"""

import os
import json
import logging
import random
import string
import time
import uuid
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
import hashlib
import hmac
import requests
import asyncio
from twilio.rest import Client
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail

from models.database import get_db_manager
from services.setl_blockchain_integration import get_setl_service

logger = logging.getLogger(__name__)

@dataclass
class GroupInvitation:
    invitation_id: str
    group_id: str
    inviter_user_id: str
    invitee_username: str
    invitee_contact: str  # phone or email
    otp_code: str
    expires_at: datetime
    created_at: datetime
    status: str  # pending, verified, expired, cancelled

@dataclass
class UserSearchResult:
    user_id: str
    username: str
    display_name: str
    verified_phone: bool
    verified_email: bool
    trust_score: int
    mutual_connections: int

class OTPGroupManager:
    """Secure group management with OTP verification"""
    
    def __init__(self):
        self.db_manager = get_db_manager()
        self.setl_service = get_setl_service()
        
        # OTP settings
        self.otp_length = 6
        self.otp_expiry_minutes = 10
        self.max_attempts = 3
        
        # Communication settings
        self.twilio_client = None
        self.sendgrid_client = None
        
        # Initialize Twilio for SMS
        twilio_sid = os.getenv('TWILIO_ACCOUNT_SID')
        twilio_token = os.getenv('TWILIO_AUTH_TOKEN')
        if twilio_sid and twilio_token:
            self.twilio_client = Client(twilio_sid, twilio_token)
            self.twilio_phone = os.getenv('TWILIO_PHONE_NUMBER')
        
        # Initialize SendGrid for Email
        sendgrid_key = os.getenv('SENDGRID_API_KEY')
        if sendgrid_key:
            self.sendgrid_client = SendGridAPIClient(sendgrid_key)
        
        self.pending_invitations = {}  # invitation_id -> GroupInvitation
        
        logger.info("OTP Group Manager initialized")
    
    async def search_users_by_username(self, search_query: str, searching_user_id: str, 
                                     limit: int = 10) -> List[UserSearchResult]:
        """Search for users by username with smart matching"""
        try:
            # Clean search query
            search_query = search_query.strip().lower()
            
            if len(search_query) < 2:
                return []
            
            # Search in database with fuzzy matching
            users = self.db_manager.search_users_by_username(search_query, limit + 5)
            
            results = []
            for user in users:
                # Skip self
                if user['id'] == searching_user_id:
                    continue
                
                # Calculate relevance score
                username_lower = user['username'].lower()
                
                # Exact match gets highest score
                if username_lower == search_query:
                    relevance = 100
                elif username_lower.startswith(search_query):
                    relevance = 90
                elif search_query in username_lower:
                    relevance = 70
                else:
                    # Check display name
                    display_name_lower = user.get('display_name', '').lower()
                    if search_query in display_name_lower:
                        relevance = 60
                    else:
                        relevance = 30
                
                # Get mutual connections
                mutual_connections = self.db_manager.get_mutual_connections_count(
                    searching_user_id, user['id']
                )
                
                # Get trust score
                trust_data = self.setl_service.get_trust_score_impact(user['id'])
                trust_score = trust_data.get('trust_score', 0)
                
                results.append(UserSearchResult(
                    user_id=user['id'],
                    username=user['username'],
                    display_name=user.get('display_name', user['username']),
                    verified_phone=bool(user.get('verified_phone')),
                    verified_email=bool(user.get('verified_email')),
                    trust_score=trust_score,
                    mutual_connections=mutual_connections
                ))
            
            # Sort by relevance and mutual connections
            results.sort(key=lambda x: (x.trust_score, x.mutual_connections), reverse=True)
            
            return results[:limit]
            
        except Exception as e:
            logger.error(f"User search failed: {e}")
            return []
    
    async def initiate_group_invitation(self, group_id: str, inviter_user_id: str, 
                                      invitee_username: str, contact_method: str = 'auto') -> Dict[str, Any]:
        """Initiate group invitation with OTP verification"""
        try:
            # Find the user to invite
            users = await self.search_users_by_username(invitee_username, inviter_user_id, 1)
            
            if not users:
                return {
                    'success': False,
                    'message': f"User '{invitee_username}' not found. Please check the username."
                }
            
            invitee = users[0]
            invitee_user_id = invitee.user_id
            
            # Check if user is already in the group
            if self.db_manager.is_user_in_group(invitee_user_id, group_id):
                return {
                    'success': False,
                    'message': f"{invitee.display_name} is already a member of this group."
                }
            
            # Check if there's already a pending invitation
            existing_invitation = self.db_manager.get_pending_group_invitation(
                group_id, invitee_user_id
            )
            
            if existing_invitation:
                return {
                    'success': False,
                    'message': f"{invitee.display_name} already has a pending invitation to this group."
                }
            
            # Determine contact method
            user_data = self.db_manager.get_user_contact_info(invitee_user_id)
            
            if contact_method == 'auto':
                if user_data.get('verified_phone'):
                    contact_method = 'sms'
                    contact_info = user_data['phone']
                elif user_data.get('verified_email'):
                    contact_method = 'email'
                    contact_info = user_data['email']
                else:
                    return {
                        'success': False,
                        'message': f"{invitee.display_name} doesn't have verified contact information."
                    }
            elif contact_method == 'sms':
                if not user_data.get('verified_phone'):
                    return {
                        'success': False,
                        'message': f"{invitee.display_name} doesn't have a verified phone number."
                    }
                contact_info = user_data['phone']
            elif contact_method == 'email':
                if not user_data.get('verified_email'):
                    return {
                        'success': False,
                        'message': f"{invitee.display_name} doesn't have a verified email address."
                    }
                contact_info = user_data['email']
            
            # Generate OTP
            otp_code = self._generate_otp()
            
            # Create invitation
            invitation_id = str(uuid.uuid4())
            invitation = GroupInvitation(
                invitation_id=invitation_id,
                group_id=group_id,
                inviter_user_id=inviter_user_id,
                invitee_username=invitee_username,
                invitee_contact=contact_info,
                otp_code=otp_code,
                expires_at=datetime.now() + timedelta(minutes=self.otp_expiry_minutes),
                created_at=datetime.now(),
                status='pending'
            )
            
            # Store invitation
            self.pending_invitations[invitation_id] = invitation
            self.db_manager.store_group_invitation(asdict(invitation))
            
            # Send OTP
            send_result = await self._send_otp(contact_method, contact_info, otp_code, {
                'inviter_name': self.db_manager.get_user_display_name(inviter_user_id),
                'group_name': self.db_manager.get_group_name(group_id),
                'invitee_name': invitee.display_name
            })
            
            if not send_result['success']:
                # Clean up if sending failed
                del self.pending_invitations[invitation_id]
                self.db_manager.cancel_group_invitation(invitation_id)
                
                return {
                    'success': False,
                    'message': f"Failed to send OTP to {invitee.display_name}: {send_result['error']}"
                }
            
            # Notify invitee in-app
            self.db_manager.create_notification(invitee_user_id, {
                'type': 'group_invitation',
                'group_id': group_id,
                'inviter_id': inviter_user_id,
                'invitation_id': invitation_id,
                'message': f"You've been invited to join a group! Check your {contact_method} for the OTP.",
                'expires_at': invitation.expires_at.isoformat()
            })
            
            return {
                'success': True,
                'message': f"Invitation sent to {invitee.display_name} via {contact_method}. They have {self.otp_expiry_minutes} minutes to verify.",
                'invitation_id': invitation_id,
                'contact_method': contact_method,
                'expires_at': invitation.expires_at.isoformat()
            }
            
        except Exception as e:
            logger.error(f"Group invitation initiation failed: {e}")
            return {
                'success': False,
                'message': "Failed to send group invitation.",
                'error': str(e)
            }
    
    def _generate_otp(self) -> str:
        """Generate secure OTP code"""
        return ''.join(random.choices(string.digits, k=self.otp_length))
    
    async def _send_otp(self, method: str, contact_info: str, otp_code: str, 
                       context: Dict[str, Any]) -> Dict[str, Any]:
        """Send OTP via SMS or email"""
        try:
            if method == 'sms':
                return await self._send_sms_otp(contact_info, otp_code, context)
            elif method == 'email':
                return await self._send_email_otp(contact_info, otp_code, context)
            else:
                return {
                    'success': False,
                    'error': f"Unsupported contact method: {method}"
                }
                
        except Exception as e:
            logger.error(f"OTP sending failed: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    async def _send_sms_otp(self, phone: str, otp_code: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Send OTP via SMS using Twilio"""
        try:
            if not self.twilio_client:
                # For development, simulate SMS sending
                logger.info(f"SMS OTP (simulated): {otp_code} to {phone}")
                return {
                    'success': True,
                    'simulated': True
                }
            
            message_body = f"""
🎯 FinVoice Group Invitation

Hi {context['invitee_name']}! 

{context['inviter_name']} invited you to join "{context['group_name']}" group.

Your verification code: {otp_code}

Valid for {self.otp_expiry_minutes} minutes. Reply with this code in FinVoice app.
            """.strip()
            
            message = self.twilio_client.messages.create(
                body=message_body,
                from_=self.twilio_phone,
                to=phone
            )
            
            return {
                'success': True,
                'message_sid': message.sid
            }
            
        except Exception as e:
            logger.error(f"SMS sending failed: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    async def _send_email_otp(self, email: str, otp_code: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Send OTP via email using SendGrid"""
        try:
            if not self.sendgrid_client:
                # For development, simulate email sending
                logger.info(f"Email OTP (simulated): {otp_code} to {email}")
                return {
                    'success': True,
                    'simulated': True
                }
            
            html_content = f"""
            <!DOCTYPE html>
            <html>
            <head>
                <style>
                    .container {{ max-width: 600px; margin: 0 auto; font-family: Arial, sans-serif; }}
                    .header {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 20px; text-align: center; }}
                    .content {{ padding: 30px; background: #f9f9f9; }}
                    .otp-code {{ font-size: 32px; font-weight: bold; color: #667eea; text-align: center; padding: 20px; background: white; border-radius: 8px; margin: 20px 0; }}
                    .footer {{ text-align: center; color: #666; font-size: 14px; padding: 20px; }}
                </style>
            </head>
            <body>
                <div class="container">
                    <div class="header">
                        <h1>🎯 FinVoice Group Invitation</h1>
                    </div>
                    <div class="content">
                        <h2>Hi {context['invitee_name']}!</h2>
                        
                        <p><strong>{context['inviter_name']}</strong> has invited you to join the "<strong>{context['group_name']}</strong>" group on FinVoice.</p>
                        
                        <p>To accept this invitation, please enter the verification code below in the FinVoice app:</p>
                        
                        <div class="otp-code">{otp_code}</div>
                        
                        <p><strong>⏰ This code expires in {self.otp_expiry_minutes} minutes.</strong></p>
                        
                        <p>If you didn't expect this invitation, you can safely ignore this email.</p>
                    </div>
                    <div class="footer">
                        <p>© 2024 FinVoice - Your AI-Powered Commerce Assistant</p>
                    </div>
                </div>
            </body>
            </html>
            """
            
            message = Mail(
                from_email='noreply@finvoice.ai',
                to_emails=email,
                subject=f"FinVoice Group Invitation - Code: {otp_code}",
                html_content=html_content
            )
            
            response = self.sendgrid_client.send(message)
            
            return {
                'success': True,
                'status_code': response.status_code
            }
            
        except Exception as e:
            logger.error(f"Email sending failed: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    async def verify_group_invitation(self, invitation_id: str, otp_code: str, 
                                    verifying_user_id: str) -> Dict[str, Any]:
        """Verify OTP and add user to group"""
        try:
            # Get invitation
            invitation = self.pending_invitations.get(invitation_id)
            if not invitation:
                invitation_data = self.db_manager.get_group_invitation(invitation_id)
                if invitation_data:
                    invitation = GroupInvitation(**invitation_data)
                else:
                    return {
                        'success': False,
                        'message': "Invitation not found or has expired."
                    }
            
            # Check if invitation is still valid
            if invitation.status != 'pending':
                return {
                    'success': False,
                    'message': f"Invitation is {invitation.status}."
                }
            
            if datetime.now() > invitation.expires_at:
                invitation.status = 'expired'
                self.db_manager.update_group_invitation_status(invitation_id, 'expired')
                return {
                    'success': False,
                    'message': "Invitation has expired. Please request a new one."
                }
            
            # Verify OTP
            if invitation.otp_code != otp_code.strip():
                # Track failed attempts
                failed_attempts = self.db_manager.increment_invitation_failed_attempts(invitation_id)
                
                if failed_attempts >= self.max_attempts:
                    invitation.status = 'cancelled'
                    self.db_manager.update_group_invitation_status(invitation_id, 'cancelled')
                    return {
                        'success': False,
                        'message': "Too many failed attempts. Invitation cancelled."
                    }
                
                return {
                    'success': False,
                    'message': f"Invalid OTP code. {self.max_attempts - failed_attempts} attempts remaining."
                }
            
            # Verify user identity
            invitee_user = self.db_manager.get_user_by_username(invitation.invitee_username)
            if not invitee_user or invitee_user['id'] != verifying_user_id:
                return {
                    'success': False,
                    'message': "OTP verification failed. User identity mismatch."
                }
            
            # Add user to group
            group_add_result = self.db_manager.add_user_to_group(
                invitation.group_id,
                verifying_user_id,
                invited_by=invitation.inviter_user_id
            )
            
            if not group_add_result:
                return {
                    'success': False,
                    'message': "Failed to add user to group."
                }
            
            # Update invitation status
            invitation.status = 'verified'
            self.db_manager.update_group_invitation_status(invitation_id, 'verified')
            
            # Clean up
            if invitation_id in self.pending_invitations:
                del self.pending_invitations[invitation_id]
            
            # Award SETL tokens for successful group join
            group_join_reward = await self.setl_service.process_group_activity(
                verifying_user_id, 
                'group_join', 
                {'group_id': invitation.group_id}
            )
            
            # Notify group members
            group_members = self.db_manager.get_group_members(invitation.group_id)
            group_name = self.db_manager.get_group_name(invitation.group_id)
            user_name = self.db_manager.get_user_display_name(verifying_user_id)
            
            for member in group_members:
                if member['user_id'] != verifying_user_id:
                    self.db_manager.create_notification(member['user_id'], {
                        'type': 'group_member_joined',
                        'group_id': invitation.group_id,
                        'new_member_id': verifying_user_id,
                        'message': f"{user_name} joined {group_name}!"
                    })
            
            return {
                'success': True,
                'message': f"🎉 Welcome to {group_name}! You've successfully joined the group.",
                'group_id': invitation.group_id,
                'group_name': group_name,
                'reward_earned': group_join_reward.get('reward_earned', 0),
                'member_count': len(group_members) + 1
            }
            
        except Exception as e:
            logger.error(f"Group invitation verification failed: {e}")
            return {
                'success': False,
                'message': "Verification failed due to an error.",
                'error': str(e)
            }
    
    def get_pending_invitations(self, user_id: str) -> List[Dict[str, Any]]:
        """Get pending invitations for a user"""
        try:
            invitations = self.db_manager.get_user_pending_invitations(user_id)
            
            result = []
            for inv in invitations:
                # Check if still valid
                expires_at = datetime.fromisoformat(inv['expires_at'])
                if datetime.now() > expires_at:
                    continue
                
                group_name = self.db_manager.get_group_name(inv['group_id'])
                inviter_name = self.db_manager.get_user_display_name(inv['inviter_user_id'])
                
                result.append({
                    'invitation_id': inv['invitation_id'],
                    'group_name': group_name,
                    'inviter_name': inviter_name,
                    'expires_at': inv['expires_at'],
                    'contact_method': 'sms' if '@' not in inv['invitee_contact'] else 'email'
                })
            
            return result
            
        except Exception as e:
            logger.error(f"Failed to get pending invitations: {e}")
            return []
    
    def cancel_invitation(self, invitation_id: str, user_id: str) -> Dict[str, Any]:
        """Cancel a group invitation"""
        try:
            invitation = self.db_manager.get_group_invitation(invitation_id)
            
            if not invitation:
                return {
                    'success': False,
                    'message': "Invitation not found."
                }
            
            # Only inviter can cancel
            if invitation['inviter_user_id'] != user_id:
                return {
                    'success': False,
                    'message': "Only the person who sent the invitation can cancel it."
                }
            
            if invitation['status'] != 'pending':
                return {
                    'success': False,
                    'message': f"Cannot cancel invitation that is {invitation['status']}."
                }
            
            # Cancel invitation
            self.db_manager.update_group_invitation_status(invitation_id, 'cancelled')
            
            # Clean up
            if invitation_id in self.pending_invitations:
                del self.pending_invitations[invitation_id]
            
            return {
                'success': True,
                'message': "Invitation cancelled successfully."
            }
            
        except Exception as e:
            logger.error(f"Invitation cancellation failed: {e}")
            return {
                'success': False,
                'message': "Failed to cancel invitation.",
                'error': str(e)
            }

# Global OTP group manager instance
otp_group_manager: Optional[OTPGroupManager] = None

def get_otp_group_manager() -> OTPGroupManager:
    """Get global OTP group manager instance"""
    global otp_group_manager
    if otp_group_manager is None:
        otp_group_manager = OTPGroupManager()
    return otp_group_manager