"""
Deep Link Payment Handler for FinVoice
Manages payment redirects and return-to-app flows
"""

import os
import json
import logging
import time
from typing import Dict, Any, Optional
from urllib.parse import urlencode, parse_qs, urlparse
from dataclasses import dataclass

from models.database import get_db_manager

logger = logging.getLogger(__name__)

@dataclass
class PaymentRedirect:
    platform: str
    payment_url: str
    return_url: str
    order_id: str
    amount: float
    metadata: Dict[str, Any]

class DeepLinkHandler:
    """Handles deep link generation and return flow management"""
    
    def __init__(self):
        self.db_manager = get_db_manager()
        self.base_return_url = os.getenv('FINVOICE_BASE_URL', 'http://localhost:5173')
        
        # Platform-specific configurations
        self.platform_configs = {
            'zomato': {
                'payment_flow': 'web',
                'supports_return_url': True,
                'app_scheme': 'zomato://',
                'web_url': 'https://www.zomato.com'
            },
            'swiggy': {
                'payment_flow': 'web',
                'supports_return_url': True,
                'app_scheme': 'swiggy://',
                'web_url': 'https://www.swiggy.com'
            },
            'uber': {
                'payment_flow': 'app',
                'supports_return_url': True,
                'app_scheme': 'uber://',
                'web_url': 'https://m.uber.com'
            },
            'ola': {
                'payment_flow': 'web',
                'supports_return_url': False,
                'app_scheme': 'ola://',
                'web_url': 'https://book.olacabs.com'
            },
            'amazon': {
                'payment_flow': 'web',
                'supports_return_url': False,
                'app_scheme': 'amazon://',
                'web_url': 'https://www.amazon.in'
            },
            'flipkart': {
                'payment_flow': 'web',
                'supports_return_url': False,
                'app_scheme': 'flipkart://',
                'web_url': 'https://www.flipkart.com'
            }
        }
    
    def generate_payment_link(self, order_id: str, platform: str, 
                            order_details: Dict[str, Any]) -> PaymentRedirect:
        """Generate complete payment redirect with return URL"""
        try:
            config = self.platform_configs.get(platform, {})
            
            # Generate return URL for FinVoice
            return_params = {
                'order_id': order_id,
                'platform': platform,
                'timestamp': int(time.time()),
                'source': 'finvoice'
            }
            return_url = f"{self.base_return_url}/payment/return?{urlencode(return_params)}"
            
            # Generate platform-specific payment URL
            payment_url = self._build_platform_payment_url(platform, order_details, return_url)
            
            # Store payment session
            self._store_payment_session(order_id, platform, payment_url, return_url, order_details)
            
            return PaymentRedirect(
                platform=platform,
                payment_url=payment_url,
                return_url=return_url,
                order_id=order_id,
                amount=order_details.get('amount', 0),
                metadata={
                    'supports_return': config.get('supports_return_url', False),
                    'payment_flow': config.get('payment_flow', 'web'),
                    'app_scheme': config.get('app_scheme', ''),
                    'created_at': time.time()
                }
            )
            
        except Exception as e:
            logger.error(f"Failed to generate payment link: {e}")
            raise
    
    def _build_platform_payment_url(self, platform: str, order_details: Dict[str, Any], 
                                   return_url: str) -> str:
        """Build platform-specific payment URL"""
        config = self.platform_configs.get(platform, {})
        base_url = config.get('web_url', 'https://www.google.com')
        
        if platform == 'zomato':
            params = {
                'utm_source': 'finvoice',
                'utm_medium': 'app',
                'return_url': return_url if config.get('supports_return_url') else None
            }
            
            if order_details.get('restaurant_id'):
                url = f"{base_url}/restaurant/{order_details['restaurant_id']}"
                if order_details.get('items'):
                    params['auto_add'] = ','.join([item.get('name', '') for item in order_details.get('items', [])])
            else:
                url = f"{base_url}/search"
                params['q'] = order_details.get('query', 'food')
            
            # Add location if available
            if order_details.get('location'):
                params['location'] = order_details['location']
            
            return f"{url}?{urlencode({k: v for k, v in params.items() if v})}"
        
        elif platform == 'swiggy':
            params = {
                'source': 'finvoice',
                'utm_campaign': 'voice_commerce'
            }
            
            if order_details.get('restaurant_id'):
                url = f"{base_url}/restaurants/{order_details['restaurant_id']}"
            else:
                url = f"{base_url}/search"
                params['query'] = order_details.get('query', 'food')
            
            return f"{url}?{urlencode(params)}"
        
        elif platform == 'uber':
            params = {
                'client_id': 'finvoice_app',
                'action': 'setPickup'
            }
            
            if order_details.get('pickup'):
                params['pickup'] = order_details['pickup']
            else:
                params['pickup'] = 'my_location'
            
            if order_details.get('destination'):
                params['dropoff'] = order_details['destination']
            
            return f"{base_url}/ul/?{urlencode(params)}"
        
        elif platform == 'ola':
            params = {
                'utm_source': 'finvoice',
                'pickup': order_details.get('pickup', 'current'),
                'drop': order_details.get('destination', '')
            }
            
            return f"{base_url}/?{urlencode(params)}"
        
        elif platform == 'amazon':
            query = order_details.get('query', order_details.get('title', 'product'))
            params = {
                'k': query.replace(' ', '+'),
                'tag': 'finvoice-21',
                'ref': 'finvoice_search'
            }
            
            return f"{base_url}/s?{urlencode(params)}"
        
        elif platform == 'flipkart':
            query = order_details.get('query', order_details.get('title', 'product'))
            params = {
                'q': query,
                'otracker': 'finvoice_search',
                'as-show': 'on'
            }
            
            return f"{base_url}/search?{urlencode(params)}"
        
        else:
            # Generic fallback
            return f"{base_url}?source=finvoice&order_ref={order_details.get('order_id', '')}"
    
    def _store_payment_session(self, order_id: str, platform: str, payment_url: str, 
                             return_url: str, order_details: Dict[str, Any]):
        """Store payment session for tracking"""
        try:
            session_data = {
                'order_id': order_id,
                'platform': platform,
                'payment_url': payment_url,
                'return_url': return_url,
                'order_details': order_details,
                'status': 'pending',
                'created_at': time.time()
            }
            
            # Store in database or cache
            self.db_manager.cache_set(f"payment_session:{order_id}", session_data, expire=3600)
            logger.info(f"Payment session stored for order {order_id}")
            
        except Exception as e:
            logger.error(f"Failed to store payment session: {e}")
    
    def handle_payment_return(self, order_id: str, platform: str, 
                            return_params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle return from payment platform"""
        try:
            # Get payment session
            session_data = self.db_manager.cache_get(f"payment_session:{order_id}")
            if not session_data:
                return {
                    'success': False,
                    'message': 'Payment session not found',
                    'redirect': '/dashboard'
                }
            
            # Update order status based on return parameters
            payment_status = self._determine_payment_status(platform, return_params)
            
            # Update order in database
            self.db_manager.update_order_status(order_id, payment_status, {
                'payment_return': return_params,
                'completed_at': time.time()
            })
            
            # Clean up session
            self.db_manager.cache_delete(f"payment_session:{order_id}")
            
            # Generate response based on status
            if payment_status == 'paid':
                return {
                    'success': True,
                    'message': 'Payment successful! Your order has been placed.',
                    'order_id': order_id,
                    'platform': platform,
                    'next_action': 'track_order',
                    'redirect': f'/orders/{order_id}'
                }
            elif payment_status == 'cancelled':
                return {
                    'success': False,
                    'message': 'Payment was cancelled. You can try again anytime.',
                    'order_id': order_id,
                    'next_action': 'retry_payment',
                    'redirect': '/dashboard'
                }
            else:
                return {
                    'success': False,
                    'message': 'Payment status unclear. Please check with the platform.',
                    'order_id': order_id,
                    'next_action': 'contact_support',
                    'redirect': f'/orders/{order_id}'
                }
                
        except Exception as e:
            logger.error(f"Payment return handling failed: {e}")
            return {
                'success': False,
                'message': 'Failed to process payment return',
                'redirect': '/dashboard'
            }
    
    def _determine_payment_status(self, platform: str, return_params: Dict[str, Any]) -> str:
        """Determine payment status from return parameters"""
        # Platform-specific status determination logic
        if platform in ['zomato', 'swiggy']:
            if return_params.get('status') == 'success':
                return 'paid'
            elif return_params.get('status') == 'cancelled':
                return 'cancelled'
            else:
                return 'pending'
        
        elif platform in ['uber', 'ola']:
            if return_params.get('trip_status') == 'completed':
                return 'paid'
            elif return_params.get('trip_status') == 'cancelled':
                return 'cancelled'
            else:
                return 'pending'
        
        elif platform in ['amazon', 'flipkart']:
            # These platforms typically don't provide immediate status
            return 'pending'
        
        else:
            # Generic status check
            if return_params.get('success', '').lower() == 'true':
                return 'paid'
            elif return_params.get('cancelled', '').lower() == 'true':
                return 'cancelled'
            else:
                return 'pending'
    
    def generate_app_deep_link(self, platform: str, order_details: Dict[str, Any]) -> str:
        """Generate deep link to open platform's mobile app"""
        config = self.platform_configs.get(platform, {})
        app_scheme = config.get('app_scheme', '')
        
        if not app_scheme:
            return self._build_platform_payment_url(platform, order_details, '')
        
        if platform == 'zomato':
            return f"{app_scheme}restaurant/{order_details.get('restaurant_id', '')}"
        elif platform == 'swiggy':
            return f"{app_scheme}restaurant/{order_details.get('restaurant_id', '')}"
        elif platform == 'uber':
            pickup = order_details.get('pickup', 'current_location')
            destination = order_details.get('destination', '')
            return f"{app_scheme}?client_id=finvoice&action=setPickup&pickup={pickup}&dropoff={destination}"
        elif platform == 'ola':
            return f"{app_scheme}book?pickup={order_details.get('pickup', '')}&drop={order_details.get('destination', '')}"
        elif platform == 'amazon':
            query = order_details.get('query', order_details.get('title', 'product'))
            return f"{app_scheme}s?k={query}"
        elif platform == 'flipkart':
            query = order_details.get('query', order_details.get('title', 'product'))
            return f"{app_scheme}search?q={query}"
        else:
            return app_scheme
    
    def get_payment_instructions(self, platform: str) -> Dict[str, Any]:
        """Get platform-specific payment instructions"""
        instructions = {
            'zomato': {
                'title': 'Complete payment on Zomato',
                'steps': [
                    'Review your order details',
                    'Add delivery address if needed',
                    'Select payment method (UPI/Card/Wallet)',
                    'Complete payment',
                    'Return to FinVoice to track your order'
                ],
                'estimated_time': '2-3 minutes'
            },
            'swiggy': {
                'title': 'Complete payment on Swiggy',
                'steps': [
                    'Verify items in your cart',
                    'Confirm delivery location',
                    'Choose payment method',
                    'Place your order',
                    'Return to FinVoice for order updates'
                ],
                'estimated_time': '2-3 minutes'
            },
            'uber': {
                'title': 'Book your ride on Uber',
                'steps': [
                    'Confirm pickup location',
                    'Verify destination',
                    'Select ride type',
                    'Confirm booking and payment',
                    'Track your ride in FinVoice'
                ],
                'estimated_time': '1-2 minutes'
            },
            'ola': {
                'title': 'Book your ride on Ola',
                'steps': [
                    'Set pickup point',
                    'Enter destination',
                    'Choose cab type',
                    'Make payment',
                    'Return to FinVoice for updates'
                ],
                'estimated_time': '1-2 minutes'
            },
            'amazon': {
                'title': 'Complete purchase on Amazon',
                'steps': [
                    'Add items to cart',
                    'Select delivery address',
                    'Choose payment method',
                    'Place your order',
                    'Check order status in FinVoice'
                ],
                'estimated_time': '3-5 minutes'
            },
            'flipkart': {
                'title': 'Complete purchase on Flipkart',
                'steps': [
                    'Add products to cart',
                    'Enter delivery details',
                    'Select payment option',
                    'Confirm order',
                    'Track delivery in FinVoice'
                ],
                'estimated_time': '3-5 minutes'
            }
        }
        
        return instructions.get(platform, {
            'title': f'Complete payment on {platform.title()}',
            'steps': ['Complete your order on the platform', 'Return to FinVoice when done'],
            'estimated_time': '2-5 minutes'
        })

# Global handler instance
deep_link_handler: Optional[DeepLinkHandler] = None

def get_deep_link_handler() -> DeepLinkHandler:
    """Get global deep link handler instance"""
    global deep_link_handler
    if deep_link_handler is None:
        deep_link_handler = DeepLinkHandler()
    return deep_link_handler