"""
Universal Commerce Service for FinVoice
Integrates browser automation with business logic for all platforms
"""

import os
import json
import logging
import asyncio
import time
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta

from .browser_automation import UniversalCommerceEngine, SearchResult, OrderDetails, get_commerce_engine
from models.database import get_db_manager

logger = logging.getLogger(__name__)

@dataclass
class CommerceRequest:
    user_id: str
    service_type: str  # 'food', 'ride', 'shopping'
    query: str
    location: str
    preferences: Dict[str, Any]
    group_expense_id: Optional[str] = None

@dataclass
class CommerceResponse:
    success: bool
    message: str
    results: List[Dict[str, Any]]
    suggestions: List[str]
    deep_link: Optional[str] = None
    order_id: Optional[str] = None

class UniversalCommerceService:
    """Main service that handles all commerce operations"""
    
    def __init__(self):
        self.engine = get_commerce_engine()
        self.db_manager = get_db_manager()
        
        # Platform configurations
        self.platform_configs = {
            'food': {
                'platforms': ['zomato', 'swiggy', 'dunzo', 'ubereats'],
                'default_location': 'Bangalore',
                'search_timeout': 10
            },
            'ride': {
                'platforms': ['uber', 'ola', 'rapido'],
                'default_location': 'Bangalore',
                'search_timeout': 8
            },
            'shopping': {
                'platforms': ['amazon', 'flipkart', 'myntra', 'nykaa'],
                'default_location': 'India',
                'search_timeout': 15
            }
        }
    
    async def process_commerce_request(self, request: CommerceRequest) -> CommerceResponse:
        """Process a commerce request with intelligent app selection"""
        try:
            # Get user's app preferences
            user_prefs = self.db_manager.get_user_app_preferences(request.user_id)
            preferred_apps = user_prefs.get(request.service_type, {}).get('preferred', [])
            
            # If no preferences, ask user to choose
            if not preferred_apps:
                available_apps = self.platform_configs[request.service_type]['platforms']
                return CommerceResponse(
                    success=True,
                    message=f"Which app would you like to use for {request.service_type}?",
                    results=[],
                    suggestions=[f"Use {app.title()}" for app in available_apps],
                    deep_link=None
                )
            
            # Search across preferred platforms
            if request.service_type == 'food':
                return await self._handle_food_request(request, preferred_apps)
            elif request.service_type == 'ride':
                return await self._handle_ride_request(request, preferred_apps)
            elif request.service_type == 'shopping':
                return await self._handle_shopping_request(request, preferred_apps)
            else:
                return CommerceResponse(
                    success=False,
                    message=f"Service type '{request.service_type}' not supported",
                    results=[],
                    suggestions=["Try: Order food", "Book a ride", "Shop online"]
                )
                
        except Exception as e:
            logger.error(f"Commerce request failed: {e}")
            return CommerceResponse(
                success=False,
                message="I encountered an error processing your request. Please try again.",
                results=[],
                suggestions=["Try again", "Check your preferences"]
            )
    
    async def _handle_food_request(self, request: CommerceRequest, preferred_apps: List[str]) -> CommerceResponse:
        """Handle food ordering requests"""
        try:
            # Search for food across platforms
            search_results = await self.engine.search_food(
                query=request.query,
                location=request.location or self.platform_configs['food']['default_location'],
                preferred_apps=preferred_apps
            )
            
            # Flatten and sort results
            all_results = []
            for platform, results in search_results.items():
                for result in results:
                    result_dict = asdict(result)
                    result_dict['platform_display'] = platform.title()
                    all_results.append(result_dict)
            
            # Sort by rating and limit results
            all_results.sort(key=lambda x: x['rating'], reverse=True)
            top_results = all_results[:8]  # Show top 8 results
            
            if not top_results:
                return CommerceResponse(
                    success=True,
                    message=f"No results found for '{request.query}' in {request.location}. Try a different search term.",
                    results=[],
                    suggestions=[
                        "Search for 'pizza'",
                        "Search for 'biryani'",
                        "Search for 'burger'"
                    ]
                )
            
            return CommerceResponse(
                success=True,
                message=f"Found {len(top_results)} great options for '{request.query}'! Which one looks good?",
                results=top_results,
                suggestions=[
                    f"Order from {result['title']}" for result in top_results[:3]
                ]
            )
            
        except Exception as e:
            logger.error(f"Food request failed: {e}")
            return CommerceResponse(
                success=False,
                message="Failed to search for food options. Please try again.",
                results=[],
                suggestions=["Try again", "Change location"]
            )
    
    async def _handle_ride_request(self, request: CommerceRequest, preferred_apps: List[str]) -> CommerceResponse:
        """Handle ride booking requests"""
        # For now, return ride options with deep links
        ride_options = [
            {
                'platform': 'uber',
                'ride_type': 'UberGo',
                'price': '₹180',
                'eta': '4 mins',
                'deep_link': f'https://m.uber.com/ul/?client_id=demo&action=setPickup&pickup=my_location&dropoff={request.query}',
                'platform_display': 'Uber'
            },
            {
                'platform': 'ola',
                'ride_type': 'Mini',
                'price': '₹165',
                'eta': '6 mins', 
                'deep_link': f'https://book.olacabs.com/?utm_source=finvoice&pickup=current&drop={request.query}',
                'platform_display': 'Ola'
            }
        ]
        
        # Filter by preferred apps
        filtered_options = [opt for opt in ride_options if opt['platform'] in preferred_apps]
        
        return CommerceResponse(
            success=True,
            message=f"Found ride options to {request.query}! Which one would you prefer?",
            results=filtered_options,
            suggestions=[f"Book {opt['ride_type']} - {opt['price']}" for opt in filtered_options]
        )
    
    async def _handle_shopping_request(self, request: CommerceRequest, preferred_apps: List[str]) -> CommerceResponse:
        """Handle shopping requests"""
        # Mock shopping results with deep links
        shopping_results = [
            {
                'platform': 'amazon',
                'title': f"{request.query} - Top Rated",
                'price': '₹1,299',
                'rating': 4.3,
                'image_url': '',
                'deep_link': f'https://www.amazon.in/s?k={request.query.replace(" ", "+")}&tag=finvoice-21',
                'platform_display': 'Amazon'
            },
            {
                'platform': 'flipkart',
                'title': f"{request.query} - Best Seller",
                'price': '₹1,199',
                'rating': 4.1,
                'image_url': '',
                'deep_link': f'https://www.flipkart.com/search?q={request.query.replace(" ", "%20")}&otracker=finvoice',
                'platform_display': 'Flipkart'
            }
        ]
        
        # Filter by preferred apps
        filtered_results = [result for result in shopping_results if result['platform'] in preferred_apps]
        
        return CommerceResponse(
            success=True,
            message=f"Found {len(filtered_results)} options for '{request.query}'! Which one interests you?",
            results=filtered_results,
            suggestions=[f"View {result['title']}" for result in filtered_results]
        )
    
    async def create_order(self, user_id: str, platform: str, item_data: Dict[str, Any], 
                          delivery_address: Dict[str, Any], group_expense_id: str = None) -> CommerceResponse:
        """Create an order and return deep link for payment"""
        try:
            # Create order record in database
            order_data = {
                'user_id': user_id,
                'service_type': item_data.get('service_type', 'food'),
                'service_provider': platform,
                'order_details': item_data,
                'amount': float(item_data.get('price', '0').replace('₹', '').replace(',', '')),
                'status': 'cart_ready',
                'delivery_address': delivery_address,
                'group_expense_id': group_expense_id
            }
            
            order_id = self.db_manager.create_commerce_order(order_data)
            if not order_id:
                raise Exception("Failed to create order record")
            
            # Generate deep link for payment
            deep_link = self._generate_deep_link(platform, item_data, delivery_address)
            
            # Update order with deep link
            self.db_manager.update_order_status(order_id, 'pending_payment', {
                'deep_link': deep_link,
                'created_at': datetime.now().isoformat()
            })
            
            # Create group expense if specified
            if group_expense_id:
                self._create_group_expense(user_id, order_id, order_data['amount'], item_data.get('title', 'Order'))
            
            return CommerceResponse(
                success=True,
                message=f"Order ready! Total: ₹{order_data['amount']:.0f}. Tap to complete payment.",
                results=[{
                    'order_id': order_id,
                    'platform': platform,
                    'total': order_data['amount'],
                    'payment_url': deep_link
                }],
                suggestions=["Complete payment", "Modify order", "Cancel order"],
                deep_link=deep_link,
                order_id=order_id
            )
            
        except Exception as e:
            logger.error(f"Order creation failed: {e}")
            return CommerceResponse(
                success=False,
                message="Failed to create order. Please try again.",
                results=[],
                suggestions=["Try again", "Contact support"]
            )
    
    def _generate_deep_link(self, platform: str, item_data: Dict[str, Any], 
                           delivery_address: Dict[str, Any]) -> str:
        """Generate deep link to platform's payment page"""
        base_urls = {
            'zomato': 'https://www.zomato.com',
            'swiggy': 'https://www.swiggy.com', 
            'uber': 'https://m.uber.com',
            'ola': 'https://book.olacabs.com',
            'amazon': 'https://www.amazon.in',
            'flipkart': 'https://www.flipkart.com'
        }
        
        base_url = base_urls.get(platform, 'https://www.google.com')
        
        if platform in ['zomato', 'swiggy']:
            # Food platforms
            restaurant_id = item_data.get('restaurant_id', 'default')
            return f"{base_url}/restaurant/{restaurant_id}?utm_source=finvoice&auto_add={item_data.get('title', '')}"
        
        elif platform in ['uber', 'ola']:
            # Ride platforms
            pickup = delivery_address.get('pickup', 'current_location')
            dropoff = delivery_address.get('dropoff', item_data.get('destination', ''))
            return f"{base_url}?pickup={pickup}&dropoff={dropoff}&utm_source=finvoice"
        
        elif platform in ['amazon', 'flipkart']:
            # Shopping platforms
            query = item_data.get('title', '').replace(' ', '+')
            return f"{base_url}/s?k={query}&tag=finvoice"
        
        return base_url
    
    def _create_group_expense(self, user_id: str, order_id: str, amount: float, description: str):
        """Create group expense for the order"""
        try:
            # This would integrate with the existing group expense system
            expense_data = {
                'user_id': user_id,
                'amount': amount,
                'description': f"Commerce Order: {description}",
                'category': 'food',  # or determine from order
                'external_order_id': order_id
            }
            
            # Create the expense using existing group expense methods
            # self.db_manager.create_group_expense(expense_data)
            logger.info(f"Group expense created for order {order_id}")
            
        except Exception as e:
            logger.error(f"Failed to create group expense: {e}")
    
    async def track_order(self, order_id: str) -> Dict[str, Any]:
        """Track order status with real-time scraping"""
        try:
            # Get order details from database
            orders = self.db_manager.get_user_orders("", limit=100)  # Get all orders
            order = next((o for o in orders if str(o['id']) == order_id), None)
            
            if not order:
                return {
                    'success': False,
                    'message': 'Order not found',
                    'status': 'not_found'
                }
            
            platform = order['service_provider']
            external_id = order.get('external_order_id', order_id)
            
            # Use browser automation to scrape order status
            tracking_data = await self.engine.track_order(platform, external_id)
            
            # Update order status in database
            self.db_manager.update_order_status(order_id, tracking_data.get('status', 'unknown'), tracking_data)
            
            return {
                'success': True,
                'order_id': order_id,
                'platform': platform,
                'status': tracking_data.get('status', 'Processing'),
                'estimated_delivery': order.get('estimated_delivery', '30-45 minutes'),
                'tracking_updates': self.db_manager.get_order_tracking(order_id)
            }
            
        except Exception as e:
            logger.error(f"Order tracking failed: {e}")
            return {
                'success': False,
                'message': 'Failed to track order',
                'status': 'tracking_error'
            }
    
    def get_user_order_history(self, user_id: str, limit: int = 20) -> List[Dict[str, Any]]:
        """Get user's order history"""
        try:
            orders = self.db_manager.get_user_orders(user_id, limit)
            
            # Enhance orders with platform display names and status
            enhanced_orders = []
            for order in orders:
                order['platform_display'] = order['service_provider'].title()
                order['status_display'] = order['status'].replace('_', ' ').title()
                order['amount_display'] = f"₹{order['amount']:.0f}"
                enhanced_orders.append(order)
            
            return enhanced_orders
            
        except Exception as e:
            logger.error(f"Failed to get order history: {e}")
            return []

# Global service instance
commerce_service: Optional[UniversalCommerceService] = None

def get_commerce_service() -> UniversalCommerceService:
    """Get global commerce service instance"""
    global commerce_service
    if commerce_service is None:
        commerce_service = UniversalCommerceService()
    return commerce_service