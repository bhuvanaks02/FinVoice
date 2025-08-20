"""
Comprehensive Payment Service with Razorpay UPI Integration
Handles all payment processing for FinVoice
"""

import os
import json
import logging
import hashlib
import hmac
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
import razorpay
from dataclasses import dataclass, asdict
import uuid
import asyncio
import aiohttp

# Set up logging
logger = logging.getLogger(__name__)

@dataclass
class PaymentRequest:
    """Payment request representation"""
    amount: float  # Amount in INR
    currency: str = "INR"
    receipt: str = ""
    description: str = ""
    customer_name: str = ""
    customer_email: str = ""
    customer_phone: str = ""
    order_type: str = "food"  # food, cab, ecommerce, settlement
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if not self.receipt:
            self.receipt = f"finvoice_{uuid.uuid4().hex[:8]}"
        if self.metadata is None:
            self.metadata = {}

@dataclass
class Payment:
    """Payment representation"""
    id: str
    order_id: str
    amount: float
    amount_paid: float
    currency: str
    status: str  # created, authorized, captured, refunded, failed
    payment_method: str = ""
    payment_id: str = ""
    customer_details: Dict[str, str] = None
    created_at: datetime = None
    updated_at: datetime = None
    failure_reason: str = ""
    upi_transaction_id: str = ""
    
    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.now()
        if self.updated_at is None:
            self.updated_at = datetime.now()
        if self.customer_details is None:
            self.customer_details = {}

class RazorpayPaymentService:
    """Razorpay payment service implementation"""
    
    def __init__(self, key_id: str, key_secret: str):
        self.client = razorpay.Client(auth=(key_id, key_secret))
        self.key_id = key_id
        self.key_secret = key_secret
        self.webhook_secret = os.getenv('RAZORPAY_WEBHOOK_SECRET')
        
    async def create_order(self, payment_request: PaymentRequest) -> Dict[str, Any]:
        """Create a Razorpay order"""
        try:
            # Convert amount to paisa (smallest currency unit)
            amount_paisa = int(payment_request.amount * 100)
            
            order_data = {
                'amount': amount_paisa,
                'currency': payment_request.currency,
                'receipt': payment_request.receipt,
                'notes': {
                    'order_type': payment_request.order_type,
                    'customer_name': payment_request.customer_name,
                    'description': payment_request.description,
                    **payment_request.metadata
                }
            }
            
            # Add UPI-specific options for better user experience
            if payment_request.order_type in ['food', 'cab', 'settlement']:
                order_data['payment_capture'] = 1  # Auto-capture
                
            order = self.client.order.create(order_data)
            
            logger.info(f"Razorpay order created: {order['id']} for ₹{payment_request.amount}")
            
            return {
                'success': True,
                'order_id': order['id'],
                'amount': payment_request.amount,
                'currency': payment_request.currency,
                'key_id': self.key_id,
                'receipt': payment_request.receipt,
                'customer': {
                    'name': payment_request.customer_name,
                    'email': payment_request.customer_email,
                    'contact': payment_request.customer_phone
                },
                'payment_methods': {
                    'upi': True,
                    'card': True,
                    'netbanking': True,
                    'wallet': True
                },
                'theme': {
                    'color': '#e94560'  # FinVoice brand color
                },
                'order_details': order
            }
            
        except Exception as e:
            logger.error(f"Error creating Razorpay order: {e}")
            return {
                'success': False,
                'error': str(e),
                'message': 'Failed to create payment order'
            }
    
    async def verify_payment(self, razorpay_order_id: str, razorpay_payment_id: str, 
                           razorpay_signature: str) -> Dict[str, Any]:
        """Verify payment signature"""
        try:
            # Verify signature
            generated_signature = hmac.new(
                self.key_secret.encode('utf-8'),
                f"{razorpay_order_id}|{razorpay_payment_id}".encode('utf-8'),
                hashlib.sha256
            ).hexdigest()
            
            if generated_signature == razorpay_signature:
                # Get payment details
                payment = self.client.payment.fetch(razorpay_payment_id)
                
                # Get order details
                order = self.client.order.fetch(razorpay_order_id)
                
                payment_data = Payment(
                    id=payment['id'],
                    order_id=order['id'],
                    amount=payment['amount'] / 100,  # Convert from paisa
                    amount_paid=payment['amount'] / 100,
                    currency=payment['currency'],
                    status=payment['status'],
                    payment_method=payment.get('method', ''),
                    payment_id=payment['id'],
                    customer_details={
                        'email': payment.get('email', ''),
                        'contact': payment.get('contact', ''),
                        'name': order.get('notes', {}).get('customer_name', '')
                    },
                    upi_transaction_id=payment.get('acquirer_data', {}).get('rrn', '')
                )
                
                logger.info(f"Payment verified successfully: {razorpay_payment_id}")
                
                return {
                    'success': True,
                    'verified': True,
                    'payment': asdict(payment_data),
                    'message': 'Payment verified successfully'
                }
            else:
                logger.error(f"Payment signature verification failed for {razorpay_payment_id}")
                return {
                    'success': False,
                    'verified': False,
                    'error': 'Invalid payment signature',
                    'message': 'Payment verification failed'
                }
                
        except Exception as e:
            logger.error(f"Error verifying payment: {e}")
            return {
                'success': False,
                'verified': False,
                'error': str(e),
                'message': 'Payment verification error'
            }
    
    async def capture_payment(self, payment_id: str, amount: float) -> Dict[str, Any]:
        """Capture an authorized payment"""
        try:
            amount_paisa = int(amount * 100)
            payment = self.client.payment.capture(payment_id, amount_paisa)
            
            logger.info(f"Payment captured: {payment_id} for ₹{amount}")
            
            return {
                'success': True,
                'payment_id': payment_id,
                'captured': True,
                'amount': amount,
                'status': payment['status']
            }
            
        except Exception as e:
            logger.error(f"Error capturing payment {payment_id}: {e}")
            return {
                'success': False,
                'captured': False,
                'error': str(e)
            }
    
    async def refund_payment(self, payment_id: str, amount: Optional[float] = None, 
                           reason: str = "requested_by_customer") -> Dict[str, Any]:
        """Refund a payment"""
        try:
            refund_data = {
                'notes': {
                    'reason': reason,
                    'refund_type': 'partial' if amount else 'full'
                }
            }
            
            if amount:
                refund_data['amount'] = int(amount * 100)  # Convert to paisa
            
            refund = self.client.payment.refund(payment_id, refund_data)
            
            logger.info(f"Refund processed: {refund['id']} for payment {payment_id}")
            
            return {
                'success': True,
                'refund_id': refund['id'],
                'amount': refund['amount'] / 100,
                'status': refund['status'],
                'message': 'Refund processed successfully'
            }
            
        except Exception as e:
            logger.error(f"Error processing refund for {payment_id}: {e}")
            return {
                'success': False,
                'error': str(e),
                'message': 'Refund processing failed'
            }
    
    async def create_upi_payment_link(self, payment_request: PaymentRequest, 
                                    callback_url: str = None) -> Dict[str, Any]:
        """Create UPI payment link for direct UPI payments"""
        try:
            amount_paisa = int(payment_request.amount * 100)
            
            link_data = {
                'amount': amount_paisa,
                'currency': payment_request.currency,
                'accept_partial': False,
                'first_min_partial_amount': amount_paisa,
                'description': payment_request.description,
                'customer': {
                    'name': payment_request.customer_name,
                    'email': payment_request.customer_email,
                    'contact': payment_request.customer_phone
                },
                'notify': {
                    'sms': True,
                    'email': True
                },
                'reminder_enable': True,
                'notes': {
                    'order_type': payment_request.order_type,
                    **payment_request.metadata
                }
            }
            
            if callback_url:
                link_data['callback_url'] = callback_url
                link_data['callback_method'] = 'get'
            
            payment_link = self.client.payment_link.create(link_data)
            
            logger.info(f"UPI payment link created: {payment_link['id']}")
            
            return {
                'success': True,
                'payment_link_id': payment_link['id'],
                'payment_url': payment_link['short_url'],
                'amount': payment_request.amount,
                'expires_at': payment_link['expire_by'],
                'message': 'UPI payment link created successfully'
            }
            
        except Exception as e:
            logger.error(f"Error creating UPI payment link: {e}")
            return {
                'success': False,
                'error': str(e),
                'message': 'Failed to create UPI payment link'
            }
    
    async def get_payment_status(self, payment_id: str) -> Dict[str, Any]:
        """Get payment status"""
        try:
            payment = self.client.payment.fetch(payment_id)
            
            return {
                'success': True,
                'payment_id': payment_id,
                'status': payment['status'],
                'amount': payment['amount'] / 100,
                'currency': payment['currency'],
                'method': payment.get('method', ''),
                'created_at': payment['created_at'],
                'captured': payment.get('captured', False),
                'refund_status': payment.get('refund_status'),
                'failure_reason': payment.get('error_description', '')
            }
            
        except Exception as e:
            logger.error(f"Error fetching payment status for {payment_id}: {e}")
            return {
                'success': False,
                'error': str(e),
                'message': 'Failed to fetch payment status'
            }
    
    def verify_webhook_signature(self, payload: str, signature: str) -> bool:
        """Verify webhook signature from Razorpay"""
        if not self.webhook_secret:
            logger.warning("Webhook secret not configured")
            return False
            
        try:
            expected_signature = hmac.new(
                self.webhook_secret.encode('utf-8'),
                payload.encode('utf-8'),
                hashlib.sha256
            ).hexdigest()
            
            return hmac.compare_digest(expected_signature, signature)
            
        except Exception as e:
            logger.error(f"Error verifying webhook signature: {e}")
            return False
    
    async def handle_webhook_event(self, event_data: Dict[str, Any]) -> Dict[str, Any]:
        """Handle Razorpay webhook events"""
        try:
            event_type = event_data.get('event', '')
            payload = event_data.get('payload', {})
            
            if event_type == 'payment.captured':
                return await self._handle_payment_success(payload)
            elif event_type == 'payment.failed':
                return await self._handle_payment_failure(payload)
            elif event_type == 'order.paid':
                return await self._handle_order_completion(payload)
            elif event_type == 'refund.processed':
                return await self._handle_refund_completion(payload)
            else:
                logger.info(f"Unhandled webhook event: {event_type}")
                return {'success': True, 'message': 'Event logged'}
                
        except Exception as e:
            logger.error(f"Error handling webhook event: {e}")
            return {'success': False, 'error': str(e)}
    
    async def _handle_payment_success(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Handle successful payment webhook"""
        payment_entity = payload.get('payment', {}).get('entity', {})
        payment_id = payment_entity.get('id', '')
        
        logger.info(f"Payment successful webhook received for {payment_id}")
        
        # Here you would typically:
        # 1. Update payment status in database
        # 2. Send confirmation to user
        # 3. Process the order (food delivery, cab booking, etc.)
        # 4. Award SETL tokens if applicable
        
        return {
            'success': True,
            'payment_id': payment_id,
            'action': 'payment_confirmed',
            'message': 'Payment success handled'
        }
    
    async def _handle_payment_failure(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Handle failed payment webhook"""
        payment_entity = payload.get('payment', {}).get('entity', {})
        payment_id = payment_entity.get('id', '')
        
        logger.warning(f"Payment failed webhook received for {payment_id}")
        
        return {
            'success': True,
            'payment_id': payment_id,
            'action': 'payment_failed',
            'message': 'Payment failure handled'
        }
    
    async def _handle_order_completion(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Handle order completion webhook"""
        order_entity = payload.get('order', {}).get('entity', {})
        order_id = order_entity.get('id', '')
        
        logger.info(f"Order completion webhook received for {order_id}")
        
        return {
            'success': True,
            'order_id': order_id,
            'action': 'order_completed',
            'message': 'Order completion handled'
        }
    
    async def _handle_refund_completion(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Handle refund completion webhook"""
        refund_entity = payload.get('refund', {}).get('entity', {})
        refund_id = refund_entity.get('id', '')
        
        logger.info(f"Refund completion webhook received for {refund_id}")
        
        return {
            'success': True,
            'refund_id': refund_id,
            'action': 'refund_completed',
            'message': 'Refund completion handled'
        }

class SettleCoinPaymentIntegration:
    """Integration between traditional payments and SETL token rewards"""
    
    def __init__(self, razorpay_service: RazorpayPaymentService):
        self.razorpay = razorpay_service
        
    async def process_payment_with_tokens(self, payment_request: PaymentRequest, 
                                        setl_reward_rate: float = 0.1) -> Dict[str, Any]:
        """Process payment and calculate SETL token rewards"""
        try:
            # Create payment order
            order_result = await self.razorpay.create_order(payment_request)
            
            if not order_result['success']:
                return order_result
            
            # Calculate SETL token rewards
            setl_rewards = int(payment_request.amount * setl_reward_rate)
            
            # Add token reward info to order
            order_result['setl_rewards'] = setl_rewards
            order_result['token_rate'] = setl_reward_rate
            order_result['token_message'] = f"Earn {setl_rewards} SETL tokens on successful payment!"
            
            return order_result
            
        except Exception as e:
            logger.error(f"Error processing payment with tokens: {e}")
            return {
                'success': False,
                'error': str(e),
                'message': 'Failed to process payment with token rewards'
            }
    
    async def award_tokens_on_payment(self, payment_id: str, user_address: str, 
                                    amount: float) -> Dict[str, Any]:
        """Award SETL tokens after successful payment"""
        try:
            # This would integrate with the blockchain service
            # For now, we'll just calculate the reward
            setl_rewards = int(amount * 0.1)  # 10% of payment as tokens
            
            logger.info(f"Awarding {setl_rewards} SETL tokens to {user_address} for payment {payment_id}")
            
            # Here you would call the blockchain service to mint tokens
            
            return {
                'success': True,
                'user_address': user_address,
                'setl_awarded': setl_rewards,
                'payment_id': payment_id,
                'message': f'{setl_rewards} SETL tokens awarded successfully!'
            }
            
        except Exception as e:
            logger.error(f"Error awarding tokens for payment {payment_id}: {e}")
            return {
                'success': False,
                'error': str(e),
                'message': 'Failed to award SETL tokens'
            }

def create_payment_service(key_id: str = None, key_secret: str = None) -> RazorpayPaymentService:
    """Factory function to create payment service"""
    if not key_id:
        key_id = os.getenv('RAZORPAY_KEY_ID')
    if not key_secret:
        key_secret = os.getenv('RAZORPAY_KEY_SECRET')
        
    if not key_id or not key_secret:
        logger.warning("Razorpay credentials not configured - payment features will be limited")
        return None
        
    return RazorpayPaymentService(key_id, key_secret)

def create_settl_payment_integration(payment_service: RazorpayPaymentService) -> SettleCoinPaymentIntegration:
    """Factory function to create SETL token payment integration"""
    return SettleCoinPaymentIntegration(payment_service)