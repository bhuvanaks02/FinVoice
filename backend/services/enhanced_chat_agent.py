"""
Enhanced Conversational Agent for FinVoice
Integrates commerce, group expenses, and AI chat
"""

import os
import json
import logging
import asyncio
import re
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
import openai

from .universal_commerce import get_commerce_service, CommerceRequest
from .deep_link_handler import get_deep_link_handler
from .setl_blockchain_integration import get_setl_service
try:
    from models.database import get_db_manager
except ImportError:
    get_db_manager = None

logger = logging.getLogger(__name__)

class EnhancedChatAgent:
    """Enhanced chat agent with full commerce integration"""
    
    def __init__(self, openai_key: str):
        self.openai_key = openai_key
        openai.api_key = openai_key
        
        self.commerce_service = get_commerce_service()
        self.deep_link_handler = get_deep_link_handler()
        self.setl_service = get_setl_service()
        self.db_manager = get_db_manager()
        
        # Context storage
        self.active_contexts = {}  # user_id -> context
        
        # Intent patterns
        self.intent_patterns = {
            'food_order': [
                r'order\s+(.*?)(?:\s+from\s+(\w+))?',
                r'(hungry|food|eat|restaurant|biryani|pizza|burger)',
                r'get\s+(.*?)\s+delivered',
                r'(zomato|swiggy|dunzo|ubereats)'
            ],
            'ride_booking': [
                r'book\s+(?:a\s+)?(?:cab|taxi|ride|uber|ola)',
                r'go\s+to\s+(.*)',
                r'travel\s+to\s+(.*)',
                r'(uber|ola|rapido)\s+to\s+(.*)'
            ],
            'shopping': [
                r'buy\s+(.*)',
                r'shop\s+for\s+(.*)',
                r'purchase\s+(.*)',
                r'(amazon|flipkart|myntra|nykaa)'
            ],
            'group_expense': [
                r'split\s+(.*?)(?:\s+with\s+(.*))?',
                r'group\s+expense',
                r'divide\s+(?:the\s+)?bill',
                r'expense\s+(?:for\s+)?(.*)'
            ],
            'balance_check': [
                r'balance',
                r'money|wallet|account',
                r'setl\s+token',
                r'trust\s+score'
            ],
            'order_track': [
                r'track\s+(?:my\s+)?order',
                r'order\s+status',
                r'delivery\s+status',
                r'where\s+is\s+my\s+(order|food|ride)'
            ]
        }
    
    async def process_message(self, user_id: str, message: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Process user message with full context awareness"""
        try:
            # Get user preferences
            user_prefs = self.db_manager.get_user_app_preferences(user_id)
            
            # Enhanced context with user data
            enhanced_context = {
                **(context or {}),
                'user_id': user_id,
                'preferences': user_prefs,
                'timestamp': datetime.now().isoformat()
            }
            
            # Detect intent
            intent, entities = self._detect_intent(message)
            
            # Route to appropriate handler
            if intent == 'food_order':
                return await self._handle_food_order(user_id, message, entities, enhanced_context)
            elif intent == 'ride_booking':
                return await self._handle_ride_booking(user_id, message, entities, enhanced_context)
            elif intent == 'shopping':
                return await self._handle_shopping(user_id, message, entities, enhanced_context)
            elif intent == 'group_expense':
                return await self._handle_group_expense(user_id, message, entities, enhanced_context)
            elif intent == 'balance_check':
                return await self._handle_balance_check(user_id, enhanced_context)
            elif intent == 'order_track':
                return await self._handle_order_tracking(user_id, message, enhanced_context)
            else:
                return await self._handle_general_chat(user_id, message, enhanced_context)
                
        except Exception as e:
            logger.error(f"Message processing failed: {e}")
            return {
                'success': False,
                'message': "I encountered an error. Please try again.",
                'suggestions': ['Try again', 'Check your connection']
            }
    
    def _detect_intent(self, message: str) -> Tuple[str, Dict[str, Any]]:
        """Detect user intent and extract entities"""
        message_lower = message.lower()
        entities = {}
        
        # Check patterns for each intent
        for intent, patterns in self.intent_patterns.items():
            for pattern in patterns:
                match = re.search(pattern, message_lower)
                if match:
                    if intent == 'food_order':
                        entities = {
                            'food_item': match.group(1) if match.groups() else None,
                            'platform': match.group(2) if len(match.groups()) > 1 else None
                        }
                    elif intent == 'ride_booking':
                        entities = {
                            'destination': match.group(1) if match.groups() else None
                        }
                    elif intent == 'shopping':
                        entities = {
                            'item': match.group(1) if match.groups() else None
                        }
                    elif intent == 'group_expense':
                        entities = {
                            'expense_description': match.group(1) if match.groups() else None,
                            'group_members': match.group(2) if len(match.groups()) > 1 else None
                        }
                    
                    return intent, entities
        
        return 'general_chat', {}
    
    async def _handle_food_order(self, user_id: str, message: str, entities: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Handle food ordering requests with preference-based search"""
        try:
            food_item = entities.get('food_item') or self._extract_food_from_message(message)
            platform_pref = entities.get('platform')
            
            if not food_item:
                return {
                    'success': True,
                    'message': "What would you like to order?",
                    'suggestions': ['Biryani', 'Pizza', 'Burger', 'Chinese food']
                }
            
            # Check for raw search intent (bypass preferences)
            raw_search = any(word in message.lower() for word in ['search everywhere', 'all apps', 'raw search', 'show all'])
            
            if raw_search:
                # Override user preferences for raw search
                search_preferences = {
                    'food': {
                        'preferred': ['zomato', 'swiggy', 'dunzo', 'ubereats'],
                        'fallback': []
                    }
                }
                context['preferences'] = search_preferences
            
            # Check if user wants group expense
            is_group_expense = any(word in message.lower() for word in ['split', 'group', 'share', 'divide'])
            
            # Create commerce request
            commerce_request = CommerceRequest(
                user_id=user_id,
                service_type='food',
                query=food_item,
                location=context.get('location', 'Bangalore'),
                preferences=context.get('preferences', {}),
                group_expense_id=context.get('group_id') if is_group_expense else None
            )
            
            # Process request
            response = await self.commerce_service.process_commerce_request(commerce_request)
            
            if response.success and response.results:
                # Enhance response with group expense option
                if is_group_expense:
                    response.message += " Should I create a group expense for this?"
                    response.suggestions.append("Yes, split with my group")
                    response.suggestions.append("No, personal order")
                
                return {
                    'success': True,
                    'message': response.message,
                    'results': response.results,
                    'suggestions': response.suggestions,
                    'intent': 'food_order',
                    'has_group_option': is_group_expense
                }
            else:
                return {
                    'success': response.success,
                    'message': response.message,
                    'suggestions': response.suggestions
                }
                
        except Exception as e:
            logger.error(f"Food order handling failed: {e}")
            return {
                'success': False,
                'message': "Failed to process food order request.",
                'suggestions': ['Try again', 'Be more specific']
            }
    
    async def _handle_ride_booking(self, user_id: str, message: str, entities: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Handle ride booking requests"""
        try:
            destination = entities.get('destination') or self._extract_destination(message)
            
            if not destination:
                return {
                    'success': True,
                    'message': "Where would you like to go?",
                    'suggestions': ['Airport', 'Office', 'Mall', 'Home']
                }
            
            # Create commerce request
            commerce_request = CommerceRequest(
                user_id=user_id,
                service_type='ride',
                query=destination,
                location=context.get('current_location', 'Current location'),
                preferences=context.get('preferences', {})
            )
            
            response = await self.commerce_service.process_commerce_request(commerce_request)
            
            return {
                'success': response.success,
                'message': response.message,
                'results': response.results,
                'suggestions': response.suggestions,
                'intent': 'ride_booking'
            }
            
        except Exception as e:
            logger.error(f"Ride booking handling failed: {e}")
            return {
                'success': False,
                'message': "Failed to process ride booking request.",
                'suggestions': ['Try again', 'Specify destination']
            }
    
    async def _handle_shopping(self, user_id: str, message: str, entities: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Handle shopping requests"""
        try:
            item = entities.get('item') or self._extract_item_from_message(message)
            
            if not item:
                return {
                    'success': True,
                    'message': "What are you looking to buy?",
                    'suggestions': ['Electronics', 'Clothes', 'Books', 'Home & Kitchen']
                }
            
            commerce_request = CommerceRequest(
                user_id=user_id,
                service_type='shopping',
                query=item,
                location='India',
                preferences=context.get('preferences', {})
            )
            
            response = await self.commerce_service.process_commerce_request(commerce_request)
            
            return {
                'success': response.success,
                'message': response.message,
                'results': response.results,
                'suggestions': response.suggestions,
                'intent': 'shopping'
            }
            
        except Exception as e:
            logger.error(f"Shopping handling failed: {e}")
            return {
                'success': False,
                'message': "Failed to process shopping request.",
                'suggestions': ['Try again', 'Be more specific']
            }
    
    async def _handle_group_expense(self, user_id: str, message: str, entities: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Handle group expense creation"""
        try:
            # Extract amount and description
            amount_match = re.search(r'₹?(\d+(?:\.\d{2})?)', message)
            amount = float(amount_match.group(1)) if amount_match else None
            
            description = entities.get('expense_description', 'Group expense')
            members = entities.get('group_members', 'friends')
            
            if not amount:
                return {
                    'success': True,
                    'message': "What's the total amount to split?",
                    'suggestions': ['₹500', '₹1000', '₹1500']
                }
            
            # Get user's groups
            user_groups = self.db_manager.get_user_groups(user_id)
            
            if not user_groups:
                return {
                    'success': True,
                    'message': f"I can split ₹{amount} but you'll need to create a group first. Should I help you create one?",
                    'suggestions': ['Create new group', 'Split manually']
                }
            
            # Suggest groups
            group_suggestions = [f"Split with {group['name']}" for group in user_groups[:3]]
            
            return {
                'success': True,
                'message': f"I can split ₹{amount} for '{description}'. Which group?",
                'results': [
                    {
                        'group_id': group['id'],
                        'group_name': group['name'],
                        'member_count': group['member_count'],
                        'split_amount': amount / group['member_count'],
                        'your_share': amount / group['member_count']
                    }
                    for group in user_groups
                ],
                'suggestions': group_suggestions,
                'intent': 'group_expense'
            }
            
        except Exception as e:
            logger.error(f"Group expense handling failed: {e}")
            return {
                'success': False,
                'message': "Failed to process group expense request.",
                'suggestions': ['Try again', 'Specify amount']
            }
    
    async def _handle_balance_check(self, user_id: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Handle balance and financial queries with SETL integration"""
        try:
            # Get traditional balance
            balance_data = self.db_manager.get_user_balance(user_id)
            
            # Get live SETL balance from blockchain
            setl_balance_info = self.setl_service.get_user_setl_balance(user_id)
            
            # Get trust score impact
            trust_impact = self.setl_service.get_trust_score_impact(user_id)
            
            # Enhanced message with blockchain data
            message = f"💰 **Financial Overview**\n\n"
            message += f"**Account Balance:** ₹{balance_data['balance']:,.2f}\n"
            
            if setl_balance_info['success']:
                message += f"**SETL Tokens:** {setl_balance_info['balance']:.2f} SETL\n"
                message += f"**Trust Level:** {trust_impact['trust_level']} ({trust_impact['trust_score']}/100)\n"
                message += f"**Reward Multiplier:** {trust_impact['reward_multiplier']:.1f}x\n\n"
                
                if trust_impact['trust_level'] != 'Platinum':
                    next_level = {'Bronze': 'Silver', 'Silver': 'Gold', 'Gold': 'Platinum'}[trust_impact['trust_level']]
                    message += f"💡 Tip: Complete more transactions to reach {next_level} level!"
            else:
                message += f"**SETL Status:** {setl_balance_info.get('error', 'Wallet not connected')}\n"
                if 'Wallet not connected' in setl_balance_info.get('error', ''):
                    message += "\n🔗 Connect your wallet to start earning SETL rewards!"
            
            return {
                'success': True,
                'message': message,
                'balance_data': {
                    **balance_data,
                    'setl_balance_live': setl_balance_info.get('balance', 0),
                    'trust_score': trust_impact
                },
                'suggestions': [
                    'Connect wallet' if not setl_balance_info['success'] else 'View SETL transactions',
                    'Show spending breakdown',
                    'Check group expenses',
                    'Earn more SETL rewards'
                ],
                'intent': 'balance_check'
            }
            
        except Exception as e:
            logger.error(f"Balance check failed: {e}")
            return {
                'success': False,
                'message': "Unable to fetch balance information.",
                'suggestions': ['Try again', 'Check connection']
            }
    
    async def _handle_order_tracking(self, user_id: str, message: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Handle order tracking requests"""
        try:
            # Get recent orders
            orders = self.commerce_service.get_user_order_history(user_id, limit=5)
            
            if not orders:
                return {
                    'success': True,
                    'message': "You don't have any recent orders to track.",
                    'suggestions': ['Order food', 'Book a ride', 'Shop online']
                }
            
            # Show recent orders with tracking
            recent_orders = []
            for order in orders:
                tracking_data = await self.commerce_service.track_order(str(order['id']))
                recent_orders.append({
                    'order_id': order['id'],
                    'platform': order['platform_display'],
                    'status': tracking_data.get('status', 'Unknown'),
                    'amount': order['amount_display'],
                    'created_at': order['created_at']
                })
            
            return {
                'success': True,
                'message': f"Here are your recent {len(recent_orders)} orders:",
                'results': recent_orders,
                'suggestions': [f"Track order {order['order_id']}" for order in recent_orders[:2]],
                'intent': 'order_tracking'
            }
            
        except Exception as e:
            logger.error(f"Order tracking failed: {e}")
            return {
                'success': False,
                'message': "Failed to get order information.",
                'suggestions': ['Try again', 'Check order manually']
            }
    
    async def _handle_general_chat(self, user_id: str, message: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Handle general chat with AI"""
        try:
            # Use OpenAI for general conversation
            system_prompt = """You are FinVoice, an AI assistant for voice commerce and expense management. 
            You can help users order food, book rides, shop online, manage group expenses, and handle payments with SETL tokens.
            Be helpful, concise, and suggest relevant actions."""
            
            response = openai.ChatCompletion.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": message}
                ],
                max_tokens=200,
                temperature=0.7
            )
            
            ai_message = response.choices[0].message.content
            
            return {
                'success': True,
                'message': ai_message,
                'suggestions': [
                    'Order food from nearby restaurants',
                    'Book a cab to destination',
                    'Split bill among friends',
                    'Check my balance'
                ],
                'intent': 'general_chat'
            }
            
        except Exception as e:
            logger.error(f"General chat failed: {e}")
            return {
                'success': True,
                'message': "Hello! I'm your FinVoice AI assistant. I can help you order food, book rides, split expenses, and manage your finances. What would you like to do?",
                'suggestions': [
                    'Order food from nearby restaurants',
                    'Book a cab to destination', 
                    'Split bill among friends',
                    'Check my balance'
                ]
            }
    
    def _extract_food_from_message(self, message: str) -> str:
        """Extract food item from message"""
        food_keywords = ['biryani', 'pizza', 'burger', 'sandwich', 'pasta', 'chinese', 'south indian', 'north indian']
        message_lower = message.lower()
        
        for keyword in food_keywords:
            if keyword in message_lower:
                return keyword
        
        # Extract after "order" or "get"
        order_match = re.search(r'(?:order|get|want)\s+(.*?)(?:\s+(?:from|for|delivered))?', message_lower)
        if order_match:
            return order_match.group(1).strip()
        
        return ""
    
    def _extract_destination(self, message: str) -> str:
        """Extract destination from message"""
        # Look for "to" patterns
        to_match = re.search(r'(?:to|go to|travel to)\s+(.*?)(?:\s|$)', message.lower())
        if to_match:
            return to_match.group(1).strip()
        
        # Common destinations
        destinations = ['airport', 'office', 'home', 'mall', 'station', 'hospital']
        message_lower = message.lower()
        
        for dest in destinations:
            if dest in message_lower:
                return dest
        
        return ""
    
    def _extract_item_from_message(self, message: str) -> str:
        """Extract shopping item from message"""
        # Extract after "buy", "shop", "purchase"
        buy_match = re.search(r'(?:buy|shop|purchase|get)\s+(.*?)(?:\s|$)', message.lower())
        if buy_match:
            return buy_match.group(1).strip()
        
        return ""
    
    async def create_order_with_payment(self, user_id: str, platform: str, item_data: Dict[str, Any], 
                                      delivery_address: Dict[str, Any], group_expense_id: str = None) -> Dict[str, Any]:
        """Create order with payment link"""
        try:
            # Create order
            order_response = await self.commerce_service.create_order(
                user_id, platform, item_data, delivery_address, group_expense_id
            )
            
            if not order_response.success:
                return order_response.__dict__
            
            # Generate payment link
            payment_redirect = self.deep_link_handler.generate_payment_link(
                order_response.order_id, platform, item_data
            )
            
            # Get payment instructions
            instructions = self.deep_link_handler.get_payment_instructions(platform)
            
            return {
                'success': True,
                'message': f"Order created! {instructions['title']}",
                'order_id': order_response.order_id,
                'payment_url': payment_redirect.payment_url,
                'instructions': instructions,
                'estimated_time': instructions['estimated_time'],
                'return_url': payment_redirect.return_url
            }
            
        except Exception as e:
            logger.error(f"Order creation with payment failed: {e}")
            return {
                'success': False,
                'message': "Failed to create order with payment.",
                'suggestions': ['Try again', 'Contact support']
            }

# Global agent instance
enhanced_chat_agent: Optional[EnhancedChatAgent] = None

def get_enhanced_chat_agent(openai_key: str) -> EnhancedChatAgent:
    """Get global enhanced chat agent instance"""
    global enhanced_chat_agent
    if enhanced_chat_agent is None:
        enhanced_chat_agent = EnhancedChatAgent(openai_key)
    return enhanced_chat_agent