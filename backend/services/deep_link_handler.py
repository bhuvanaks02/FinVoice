"""
Deep Link Handler for FinVoice Commerce Integration
Handles platform-specific deep links and payment redirects
"""

import os
import json
import logging
import urllib.parse
from typing import Dict, List, Any, Optional
from datetime import datetime

logger = logging.getLogger(__name__)

class DeepLinkHandler:
    """Handles deep links for all commerce platforms"""
    
    def __init__(self):
        self.platform_configs = {
            'zomato': {
                'base_url': 'https://www.zomato.com',
                'search_url': 'https://www.zomato.com/search?q=',
                'restaurant_url': 'https://www.zomato.com/restaurant/',
                'cart_url': 'https://www.zomato.com/cart',
                'checkout_url': 'https://www.zomato.com/checkout'
            },
            'swiggy': {
                'base_url': 'https://www.swiggy.com',
                'search_url': 'https://www.swiggy.com/search?q=',
                'restaurant_url': 'https://www.swiggy.com/restaurants/',
                'cart_url': 'https://www.swiggy.com/checkout',
                'checkout_url': 'https://www.swiggy.com/checkout'
            },
            'amazon': {
                'base_url': 'https://www.amazon.in',
                'search_url': 'https://www.amazon.in/s?k=',
                'product_url': 'https://www.amazon.in/dp/',
                'cart_url': 'https://www.amazon.in/gp/cart/view.html',
                'checkout_url': 'https://www.amazon.in/gp/buy/spc/handlers/display.html'
            },
            'flipkart': {
                'base_url': 'https://www.flipkart.com',
                'search_url': 'https://www.flipkart.com/search?q=',
                'product_url': 'https://www.flipkart.com/',
                'cart_url': 'https://www.flipkart.com/viewcart',
                'checkout_url': 'https://www.flipkart.com/checkout/init'
            },
            'uber': {
                'base_url': 'https://m.uber.com',
                'ride_url': 'https://m.uber.com/looking',
                'app_url': 'uber://',
                'deep_link': 'https://m.uber.com/ul/'
            },
            'ola': {
                'base_url': 'https://www.olacabs.com',
                'ride_url': 'https://www.olacabs.com/app',
                'app_url': 'olacabs://',
                'deep_link': 'https://book.olacabs.com/'
            }
        }
    
    def generate_search_link(self, platform: str, query: str, location: str = None) -> str:
        """Generate deep link for search on specific platform"""
        try:
            if platform not in self.platform_configs:
                return None
            
            config = self.platform_configs[platform]
            encoded_query = urllib.parse.quote(query)
            
            if platform in ['zomato', 'swiggy']:
                # Food delivery platforms
                search_url = config['search_url'] + encoded_query
                if location:
                    search_url += f"&location={urllib.parse.quote(location)}"
                return search_url
                
            elif platform in ['amazon', 'flipkart']:
                # E-commerce platforms
                return config['search_url'] + encoded_query
                
            elif platform in ['uber', 'ola']:
                # Ride booking platforms
                if location:
                    # Create ride booking URL with destination
                    encoded_location = urllib.parse.quote(location)
                    if platform == 'uber':
                        return f"{config['deep_link']}?action=setPickup&pickup=my_location&dropoff={encoded_location}"
                    else:  # ola
                        return f"{config['deep_link']}?drop={encoded_location}"
                return config['ride_url']
                
        except Exception as e:
            logger.error(f"Failed to generate search link for {platform}: {e}")
            return None
    
    def generate_product_link(self, platform: str, product_id: str, **kwargs) -> str:
        """Generate deep link to specific product/restaurant"""
        try:
            if platform not in self.platform_configs:
                return None
            
            config = self.platform_configs[platform]
            
            if platform == 'zomato':
                return f"{config['restaurant_url']}{product_id}"
            elif platform == 'swiggy':
                return f"{config['restaurant_url']}{product_id}"
            elif platform == 'amazon':
                return f"{config['product_url']}{product_id}"
            elif platform == 'flipkart':
                return f"{config['product_url']}{product_id}"
                
        except Exception as e:
            logger.error(f"Failed to generate product link for {platform}: {e}")
            return None
    
    def generate_checkout_link(self, platform: str, order_data: Dict[str, Any]) -> str:
        """Generate checkout/payment deep link"""
        try:
            if platform not in self.platform_configs:
                return None
            
            config = self.platform_configs[platform]
            return config.get('checkout_url')
            
        except Exception as e:
            logger.error(f"Failed to generate checkout link for {platform}: {e}")
            return None
    
    def parse_deep_link(self, url: str) -> Dict[str, Any]:
        """Parse platform and action from deep link"""
        try:
            parsed = urllib.parse.urlparse(url)
            domain = parsed.netloc.lower()
            
            platform = None
            if 'zomato' in domain:
                platform = 'zomato'
            elif 'swiggy' in domain:
                platform = 'swiggy'
            elif 'amazon' in domain:
                platform = 'amazon'
            elif 'flipkart' in domain:
                platform = 'flipkart'
            elif 'uber' in domain:
                platform = 'uber'
            elif 'ola' in domain:
                platform = 'ola'
            
            return {
                'platform': platform,
                'url': url,
                'domain': domain,
                'path': parsed.path,
                'params': dict(urllib.parse.parse_qsl(parsed.query))
            }
            
        except Exception as e:
            logger.error(f"Failed to parse deep link: {e}")
            return {'platform': None, 'url': url}
    
    def create_payment_redirect(self, platform: str, order_id: str, amount: float, 
                              callback_url: str = None) -> Dict[str, Any]:
        """Create payment redirect URL and metadata"""
        try:
            checkout_url = self.generate_checkout_link(platform, {
                'order_id': order_id,
                'amount': amount
            })
            
            return {
                'platform': platform,
                'order_id': order_id,
                'payment_url': checkout_url,
                'amount': amount,
                'callback_url': callback_url,
                'created_at': datetime.now().isoformat(),
                'status': 'pending'
            }
            
        except Exception as e:
            logger.error(f"Failed to create payment redirect: {e}")
            return None
    
    def validate_callback(self, platform: str, callback_data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate payment callback from platform"""
        try:
            # Basic validation - in production, this would include signature verification
            required_fields = ['order_id', 'status']
            
            for field in required_fields:
                if field not in callback_data:
                    return {'valid': False, 'error': f'Missing field: {field}'}
            
            # Platform-specific validation logic would go here
            return {
                'valid': True,
                'order_id': callback_data['order_id'],
                'status': callback_data['status'],
                'platform': platform,
                'validated_at': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Failed to validate callback: {e}")
            return {'valid': False, 'error': str(e)}
    
    def get_platform_info(self, platform: str) -> Dict[str, Any]:
        """Get platform configuration and metadata"""
        return self.platform_configs.get(platform, {})
    
    def health_check(self) -> Dict[str, Any]:
        """Health check for deep link handler"""
        return {
            'status': 'active',
            'platforms_supported': list(self.platform_configs.keys()),
            'message': 'Deep link handler operational'
        }


# Global instance
_deep_link_handler = None

def get_deep_link_handler() -> DeepLinkHandler:
    """Get global deep link handler instance"""
    global _deep_link_handler
    if _deep_link_handler is None:
        _deep_link_handler = DeepLinkHandler()
    return _deep_link_handler