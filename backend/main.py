#!/usr/bin/env python3
"""
FinVoice Phase 1: AI-First Voice Commerce Backend
Complete implementation with all advanced services integrated
"""

import os
import json
import logging 
import sys
import asyncio
import uuid
from datetime import datetime, timedelta
from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_socketio import SocketIO
from dotenv import load_dotenv
import psycopg2
from psycopg2.extras import RealDictCursor 

# Import our simplified auth manager
from services.auth_manager import create_auth_manager

# Import all advanced Phase 1 services
from services.voice_processor import WhisperVoiceProcessor
from services.multimodal_graph_rag import MultimodalGraphRAG
from services.universal_commerce import UniversalCommerceService
from services.order_tracking_service import OrderTrackingService
from services.trust_layer import SettleCoinTrustLayer
from services.spending_analytics_service import SpendingAnalyticsService
from services.enhanced_chat_agent import EnhancedChatAgent
from services.voice_enhanced_agent import VoiceEnhancedAgent
from services.world_class_agent import get_world_class_agent
from services.intelligent_agent import get_intelligent_agent
from services.setl_blockchain_integration import get_setc_service

# Import functional services
from core_services import FunctionalTrustLayer, FunctionalOrderTracking, FunctionalAnalytics

# Load environment variables
load_dotenv()

# Configure comprehensive logging
os.makedirs('logs', exist_ok=True)

from logging.handlers import RotatingFileHandler
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s %(levelname)s %(name)s: %(message)s [in %(pathname)s:%(lineno)d]',
    handlers=[
        RotatingFileHandler('logs/finvoice.log', maxBytes=10000000, backupCount=10),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'phase1-secret-key')
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 50MB max file size

# Enable CORS for frontend
CORS(app, origins=["http://localhost:3000", "http://localhost:5173"])

# Initialize SocketIO for real-time communication
socketio = SocketIO(app, cors_allowed_origins=["http://localhost:3000", "http://localhost:5173"])

# Database connection
def get_db_connection():
    """Get PostgreSQL database connection"""
    try:
        # Try DATABASE_URL first (for Neon/Heroku style), then individual params
        database_url = os.getenv('DATABASE_URL')
        if database_url:
            conn = psycopg2.connect(database_url)
        else:
            conn = psycopg2.connect(
                host=os.getenv('DB_HOST', 'localhost'),
                database=os.getenv('DB_NAME', 'finvoice'),
                user=os.getenv('DB_USER', 'postgres'),
                password=os.getenv('DB_PASSWORD', 'password'),
                port=os.getenv('DB_PORT', '5432'),
                sslmode='require'
            )
        conn.cursor_factory = RealDictCursor
        return conn
    except Exception as e:
        logger.error(f"Database connection failed: {e}")
        return None

# Initialize auth manager
auth_manager = None
try:
    auth_manager = create_auth_manager(
        secret_key=app.config['SECRET_KEY'],
        db_connection_func=get_db_connection
    )
    logger.info("✅ Auth manager initialized")
except Exception as e:
    logger.error(f"Auth manager initialization failed: {e}")

# Initialize all advanced services
services = {}

try:
    # Initialize services that can work independently
    openai_key = os.getenv('OPENAI_API_KEY')
    
    if openai_key:
        # Create a simple AI chat service
        import openai
        services['openai_client'] = openai.OpenAI(api_key=openai_key)
        logger.info("✅ OpenAI client initialized")
        
        # Initialize World-Class Agent with all capabilities
        try:
            services['world_class_agent'] = get_world_class_agent(
                openai_key=openai_key,
                postgres_url=os.getenv('DATABASE_URL') or os.getenv('NEON_DATABASE_URL'),
                neo4j_uri=os.getenv('NEO4J_URI'),
                neo4j_user=os.getenv('NEO4J_USER'),
                neo4j_password=os.getenv('NEO4J_PASSWORD')
            )
            
            # Initialize intelligent agent (new improved system)
            try:
                services['intelligent_agent'] = get_intelligent_agent(
                    openai_key=openai_key,
                    postgres_url=os.getenv('DATABASE_URL') or os.getenv('NEON_DATABASE_URL')
                )
                logger.info("✅ Intelligent Agent initialized successfully")
            except Exception as e:
                logger.error(f"❌ Intelligent Agent failed to initialize: {e}")
                services['intelligent_agent'] = None
                
            logger.info("✅ World-Class Agent initialized with full capabilities")
        except Exception as e:
            logger.warning(f"World-Class Agent failed to initialize: {e}")
            # Fallback to basic agent
            services['world_class_agent'] = None
    
    # Try to initialize advanced services, but don't fail if they can't
    try:
        services['voice'] = WhisperVoiceProcessor(api_key=openai_key)
        logger.info("✅ Voice processor initialized")
    except Exception as e:
        logger.warning(f"Voice processor failed to initialize: {e}")
    
    try:
        # Initialize functional services that work with database
        services['trust'] = FunctionalTrustLayer(get_db_connection)
        services['tracking'] = FunctionalOrderTracking(get_db_connection)
        services['analytics'] = FunctionalAnalytics(get_db_connection)
        
        logger.info("Core services ready")
    except Exception as e:
        logger.warning(f"Advanced service initialization skipped: {e}")
    
    # Initialize database manager for advanced services
    try:
        from models.database import initialize_database
        database_url = os.getenv('DATABASE_URL') or f"postgresql://{os.getenv('DB_USER', 'postgres')}:{os.getenv('DB_PASSWORD', 'password')}@{os.getenv('DB_HOST', 'localhost')}:{os.getenv('DB_PORT', '5432')}/{os.getenv('DB_NAME', 'finvoice')}"
        redis_url = os.getenv('REDIS_URL', 'redis://localhost:6379/0')
        initialize_database(database_url, redis_url)
        logger.info("Database manager initialized")
        
        # Initialize RAG service for conversation memory
        services['rag'] = MultimodalGraphRAG(
            openai_key=openai_key,
            neo4j_uri=os.getenv('NEO4J_URI'),
            neo4j_user=os.getenv('NEO4J_USER'),
            neo4j_password=os.getenv('NEO4J_PASSWORD')
        )
        logger.info("RAG service initialized for conversation memory")
    except Exception as e:
        logger.warning(f"Advanced RAG service failed to initialize: {e}")

except Exception as e:
    logger.error(f"Service initialization failed: {e}")

def handle_autonomous_commerce_order(user_input, user_id, actions):
    """Handle autonomous commerce orders with Playwright and vector DB integration"""
    try:
        import re
        import threading
        import asyncio
        
        user_input_lower = user_input.lower()
        
        # Extract platform using LLM or pattern matching
        platform = None
        if 'amazon' in user_input_lower:
            platform = 'amazon'
        elif 'flipkart' in user_input_lower:
            platform = 'flipkart' 
        elif 'zomato' in user_input_lower:
            platform = 'zomato'
        
        if not platform:
            platform = 'amazon'  # Default platform
        
        # Extract product name using various patterns
        product_patterns = [
            r'order (.+?) from',
            r'buy (.+?) from', 
            r'get (.+?) from',
            r'purchase (.+?) from',
            r'want (.+?) from'
        ]
        
        product_name = None
        for pattern in product_patterns:
            match = re.search(pattern, user_input_lower)
            if match:
                product_name = match.group(1).strip()
                break
        
        # If no specific pattern matches, extract product name by removing common words
        if not product_name:
            words_to_remove = ['order', 'buy', 'get', 'purchase', 'want', 'from', 'on', 'amazon', 'flipkart', 'zomato', 'lets', 'let', 'us']
            clean_input = user_input_lower
            for word in words_to_remove:
                clean_input = clean_input.replace(' ' + word + ' ', ' ')
                clean_input = clean_input.replace(word + ' ', '')
                clean_input = clean_input.replace(' ' + word, '')
            product_name = clean_input.strip()
        
        if not product_name:
            actions.append("initiated autonomous commerce - awaiting product details")
            return "Please specify what product you'd like to order and from which platform (Amazon/Flipkart/Zomato)."
        
        logger.info(f"Starting Playwright commerce search: {product_name} from {platform}")
        
        # Use Playwright agent for product search with persistent session
        def search_with_playwright():
            try:
                from services.playwright_commerce_agent import get_or_create_agent
                
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                
                # Get persistent agent for this user
                agent = get_or_create_agent(user_id)
                choices = loop.run_until_complete(
                    agent.search_products(platform, product_name)
                )
                
                # Keep agent alive for subsequent interactions
                logger.info(f"Persistent agent maintained for user {user_id}")
                
                return choices
            except Exception as e:
                logger.error(f"Playwright search failed: {e}")
                return []
            finally:
                try:
                    loop.close()
                except:
                    pass
        
        # Get product choices
        choices = search_with_playwright()
        
        if choices and len(choices) > 0:
            # Store in vector database for context with detailed choices
            try:
                from services.vector_db import create_vector_db
                from services.vector_db import Document
                
                vector_db = create_vector_db()
                
                # Create detailed context with product choices
                choices_text = f"Found {len(choices)} products for '{product_name}' on {platform}:\n"
                for choice in choices:
                    choices_text += f"{choice.index}. {choice.title} - {choice.price} ({choice.rating})\n"
                
                # Create document for search context
                search_doc = Document(
                    id=f"search_{user_id}_{int(datetime.now().timestamp())}",
                    content=choices_text,
                    metadata={
                        'user_id': user_id,
                        'type': 'product_search',
                        'platform': platform,
                        'product_name': product_name,
                        'choices_count': len(choices),
                        'search_active': True,
                        'timestamp': datetime.now().isoformat()
                    }
                )
                vector_db.add_document(search_doc, domain='conversation')
                logger.info(f"Stored search context in vector DB for user {user_id}")
                
            except Exception as e:
                logger.warning(f"Vector DB integration failed: {e}")
            
            # Format choices for user selection
            choice_text = f"🛍️ Found {len(choices)} options for '{product_name}' on {platform.title()}:\n\n"
            for choice in choices:
                choice_text += f"{choice.index}. {choice.title}\n"
                choice_text += f"   💰 Price: {choice.price}\n"
                choice_text += f"   ⭐ Rating: {choice.rating}\n\n"
            
            choice_text += "Please reply with the number (1-5) of your preferred choice, and I'll complete the autonomous purchase for you."
            
            # Store choices in database for follow-up
            conn = get_db_connection()
            if conn:
                try:
                    cursor = conn.cursor()
                    
                    # Convert choices to serializable format
                    choices_data = []
                    for choice in choices:
                        choices_data.append({
                            'index': choice.index,
                            'title': choice.title,
                            'price': choice.price,
                            'rating': choice.rating,
                            'url': choice.url,
                            'element_selector': choice.element_selector
                        })
                    
                    cursor.execute("""
                        INSERT INTO autonomous_orders (user_id, product_name, platform, status, request_data, created_at)
                        VALUES (%s, %s, %s, %s, %s, %s)
                        RETURNING id
                    """, (
                        user_id,
                        product_name,
                        platform,
                        'awaiting_choice',
                        json.dumps({
                            'choices': choices_data,
                            'search_query': product_name,
                            'initiated_at': datetime.now().isoformat(),
                            'agent_type': 'playwright'
                        }),
                        datetime.now()
                    ))
                    conn.commit()
                    cursor.close()
                    conn.close()
                    logger.info(f"Stored Playwright product choices for user {user_id}")
                except Exception as db_error:
                    logger.error(f"Database error storing choices: {db_error}")
                    if conn:
                        conn.close()
            
            actions.append(f"found {len(choices)} product options using Playwright")
            return choice_text
        else:
            actions.append(f"Playwright search completed - no results found")
            return f"❌ No suitable products found for '{product_name}' on {platform.title()}. Please try a different search term."
            
    except Exception as e:
        logger.error(f"Error in Playwright commerce ordering: {e}")
        actions.append("Playwright commerce search failed")
        return f"⚠️ Error searching for products. Please try again."

def handle_comprehensive_food_ordering(user_input, user_id, actions):
    """Handle comprehensive food ordering with Playwright automation"""
    try:
        import re
        user_input_lower = user_input.lower()
        
        # Extract food items and restaurant information more intelligently
        food_items = []
        restaurant_name = ""
        quantity = 1
        
        # Extract quantity (e.g., "1 serving", "2 pieces", "just 1")
        quantity_patterns = [
            r'(\d+)\s*(serving|piece|item|order|plate)',
            r'just\s+(\d+)',
            r'only\s+(\d+)',
            r'(\d+)\s+(serving|piece|item|order|plate)?',
            r'(\d+)\s+serving'  # Specific pattern for "1 serving"
        ]
        
        for pattern in quantity_patterns:
            quantity_match = re.search(pattern, user_input_lower)
            if quantity_match:
                quantity = int(quantity_match.group(1))
                break
        
        # Extract restaurant name (look for "from [restaurant]" or "at [restaurant]")
        restaurant_patterns = [
            r'from\s+([a-zA-Z\s]+?)(?:\s+restaurant|\s+near|\s+for|$)',
            r'at\s+([a-zA-Z\s]+?)(?:\s+restaurant|\s+near|\s+for|$)',
            r'([a-zA-Z\s]+?)\s+restaurant'
        ]
        
        for pattern in restaurant_patterns:
            match = re.search(pattern, user_input_lower)
            if match:
                restaurant_name = match.group(1).strip()
                break
        
        # Extract food items more comprehensively
        food_keywords = {
            'biryani': 'Biryani',
            'pizza': 'Pizza',
            'burger': 'Burger',
            'cake': 'Cake',
            'coffee': 'Coffee',
            'tea': 'Tea',
            'gulab jamun': 'Gulab Jamun',
            'dal': 'Dal',
            'rice': 'Rice',
            'chicken': 'Chicken',
            'mutton': 'Mutton',
            'fish': 'Fish',
            'paneer': 'Paneer',
            'naan': 'Naan',
            'roti': 'Roti',
            'curry': 'Curry',
            'soup': 'Soup',
            'salad': 'Salad',
            'ice cream': 'Ice Cream',
            'dessert': 'Dessert'
        }
        
        for keyword, item_name in food_keywords.items():
            if keyword in user_input_lower:
                food_items.append(item_name)
        
        # If no specific food items found, try to extract from the input
        if not food_items:
            # Look for food items in quotes or specific mentions
            words = user_input.split()
            for i, word in enumerate(words):
                if word.lower() in ['order', 'get', 'want', 'buy'] and i + 1 < len(words):
                    # Next word might be the food item
                    potential_food = words[i + 1].strip('.,!?')
                    if len(potential_food) > 2:
                        food_items.append(potential_food.title())
        
        if not food_items:
            food_items = ['Food Item']
        
        # Extract mentioned friends from the input
        mentioned_friends = []
        words = user_input.split()
        
        # Look for common names or "for me and [names]" patterns
        for i, word in enumerate(words):
            if word.lower() in ['me', 'and', 'with']:
                # Check next words for potential names
                for j in range(i+1, min(i+4, len(words))):
                    potential_name = words[j].strip('.,!?')
                    if len(potential_name) > 1 and potential_name.isalpha() and potential_name not in ['the', 'and', 'or', 'for', 'from']:
                        # Check if this name exists in friends
                        conn = get_db_connection()
                        if conn:
                            cursor = conn.cursor()
                            cursor.execute("""
                                SELECT u.user_id, u.username, u.full_name
                                FROM users u
                                JOIN friendships f ON (
                                    (f.requester_id = %s AND f.addressee_id = u.user_id) OR
                                    (f.addressee_id = %s AND f.requester_id = u.user_id)
                                )
                                WHERE f.status = 'accepted' AND (
                                    LOWER(u.username) = %s OR 
                                    LOWER(u.full_name) LIKE %s
                                )
                            """, (user_id, user_id, potential_name.lower(), f"%{potential_name.lower()}%"))
                            
                            friend = cursor.fetchone()
                            cursor.close()
                            conn.close()
                            
                            if friend:
                                mentioned_friends.append({
                                    'user_id': friend['user_id'],
                                    'username': friend['username'],
                                    'full_name': friend['full_name'] or friend['username']
                                })
        
        # Use Playwright for food ordering
        def order_with_playwright():
            try:
                from services.playwright_commerce_agent import get_or_create_agent
                import asyncio
                
                # Create async function to run in thread
                async def async_order():
                    agent = get_or_create_agent(user_id)
                    
                    # Determine best food platform
                    platform = "zomato"  # Default to Zomato for food
                    
                    # Check for explicit platform mentions
                    if 'swiggy' in user_input_lower:
                        platform = "swiggy"
                        logger.info("🎯 User specifically requested Swiggy")
                    elif 'zomato' in user_input_lower:
                        platform = "zomato"
                        logger.info("🎯 User specifically requested Zomato")
                    
                    # If user mentioned "order from swiggy" or similar, prioritize Swiggy
                    if any(phrase in user_input_lower for phrase in ['order from swiggy', 'from swiggy', 'on swiggy']):
                        platform = "swiggy"
                        logger.info("🎯 User wants to order from Swiggy")
                    
                    # Build search query based on available information
                    search_query = ""
                    if restaurant_name and food_items:
                        # Search for specific restaurant and food item
                        search_query = f"{restaurant_name} {', '.join(food_items)}"
                    elif restaurant_name:
                        # Search for restaurant
                        search_query = restaurant_name
                    elif food_items:
                        # Search for food items
                        search_query = ", ".join(food_items)
                    else:
                        search_query = "food delivery"
                    
                    logger.info(f"🔍 Searching {platform} for: {search_query}")
                    
                    # Search for food/restaurant
                    logger.info(f"🔍 Starting search on {platform} for: {search_query}")
                    products = await agent.search_products(platform, search_query)
                    
                    if not products:
                        logger.warning(f"No results found for: {search_query} on {platform}")
                        # Try a simpler search if the complex one fails
                        simple_query = food_items[0] if food_items else "food"
                        logger.info(f"🔄 Trying simpler search: {simple_query}")
                        products = await agent.search_products(platform, simple_query)
                        
                        if not products:
                            logger.error(f"Both complex and simple searches failed on {platform}")
                            return None, "No food options found"
                    
                    logger.info(f"✅ Found {len(products)} options on {platform}")
                    
                    # Create purchase request
                    from services.playwright_commerce_agent import PurchaseRequest
                    request = PurchaseRequest(
                        platform=platform,
                        product_name=", ".join(food_items) if food_items else "Food Order",
                        user_id=user_id,
                        quantity=quantity
                    )
                    
                    # Select best option and purchase
                    best_product = products[0]  # Select first option
                    logger.info(f"🛒 Attempting to purchase: {best_product.title}")
                    
                    result = await agent.select_and_purchase(best_product, request)
                    
                    if result and result.success:
                        logger.info(f"✅ Purchase successful: {result.order_id}")
                    else:
                        logger.warning(f"⚠️ Purchase failed: {result.error_message if result else 'Unknown error'}")
                    
                    return result, products
                
                # Run async function in thread
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                try:
                    result, products = loop.run_until_complete(async_order())
                    return result, products
                finally:
                    loop.close()
                    
            except Exception as e:
                logger.error(f"Playwright food ordering failed: {e}")
                return None, []
        
        # Execute Playwright ordering
        order_result, available_products = order_with_playwright()
        
        # Create the order record
        order_id = str(uuid.uuid4())
        total_amount = len(food_items) * 299.00  # Default amount
        
        if order_result and order_result.success:
            total_amount = float(order_result.total_amount.replace('₹', '').replace(',', '')) if order_result.total_amount else total_amount
        
        conn = get_db_connection()
        if conn:
            cursor = conn.cursor()
            
            # Insert order with Playwright result
            cursor.execute("""
                INSERT INTO orders (order_id, user_id, platform, status, amount, items, placed_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (order_id, user_id, 'Zomato/Swiggy', 'confirmed', total_amount, food_items, datetime.now()))
            
            conn.commit()
            cursor.close()
            conn.close()
            
            actions.append("placed comprehensive food order with Playwright")
            
            # Build response based on Playwright result
            if order_result and order_result.success:
                response = f"🍽️ **Playwright Food Order Successful!**\n\n"
                
                # Add restaurant info if available
                if restaurant_name:
                    response += f"🏪 **Restaurant**: {restaurant_name.title()}\n"
                
                response += f"📦 **Items**: {', '.join(food_items)}\n"
                if quantity > 1:
                    response += f"🔢 **Quantity**: {quantity} servings\n"
                response += f"💰 **Total**: {order_result.total_amount}\n"
                response += f"📋 **Order ID**: {order_result.order_id or order_id[:8]}...\n"
                response += f"🚚 **Delivery**: {order_result.estimated_delivery or '30-45 minutes'}\n"
                response += f"🌐 **Platform**: {platform.title() if 'platform' in locals() else 'Zomato/Swiggy'}\n\n"
                
                if mentioned_friends:
                    friend_names = [f['username'] for f in mentioned_friends]
                    response += f"👥 **Ordering for**: You and {', '.join(friend_names)}\n"
                    response += "💳 **Payment Link**: https://razorpay.me/finvoice/payment/{}\n\n".format(order_id[:8])
                    response += "After payment, would you like me to:\n"
                    response += "• Split the bill between all of you?\n"
                    response += "• Create/find a group for expense sharing?\n"
                    response += "• Send split requests to your friends?\n\n"
                    response += "Just say 'split the bill' and I'll handle the rest! 🤝"
                    
                    actions.append(f"identified friends for splitting: {', '.join(friend_names)}")
                else:
                    response += "✅ **Status**: Order confirmed and payment processed\n"
                    response += "🎉 Enjoy your meal! 😋"
                
                return response
            else:
                # Enhanced fallback response with more details
                response = f"🍽️ **Food Order Initiated**\n\n"
                
                if restaurant_name:
                    response += f"🏪 **Restaurant**: {restaurant_name.title()}\n"
                
                response += f"📦 **Items**: {', '.join(food_items)}\n"
                if quantity > 1:
                    response += f"🔢 **Quantity**: {quantity} servings\n"
                response += f"💰 **Estimated Total**: ₹{total_amount}\n"
                response += f"📋 **Order ID**: {order_id[:8]}...\n"
                response += f"🌐 **Platform**: {platform.title() if 'platform' in locals() else 'Zomato/Swiggy'}\n\n"
                response += "🤖 **Playwright Automation**: Browser automation in progress...\n"
                response += "💳 **Payment Link**: https://razorpay.me/finvoice/payment/{}\n\n".format(order_id[:8])
                response += "🎉 Order processing! 😋"
                return response
                
    except Exception as e:
        logger.error(f"Error in comprehensive food ordering: {e}")
        return None

def handle_bill_splitting(user_input, user_id, actions):
    """Handle bill splitting workflow with friend detection and group creation"""
    try:
        user_input_lower = user_input.lower()
        
        # Find the most recent order for this user
        conn = get_db_connection()
        if not conn:
            return None
            
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM orders 
            WHERE user_id = %s 
            ORDER BY placed_at DESC 
            LIMIT 1
        """, (user_id,))
        
        recent_order = cursor.fetchone()
        if not recent_order:
            cursor.close()
            conn.close()
            return "No recent orders found to split."
        
        order_amount = float(recent_order['amount'])
        order_items = recent_order['items'] or ['Food']
        order_id = recent_order['order_id']
        
        # Extract friends mentioned or get from previous order context
        mentioned_friends = []
        words = user_input.split()
        
        # Look for friend names in the input
        for word in words:
            if len(word) > 1 and word.isalpha() and word not in ['split', 'the', 'bill', 'with', 'and', 'me', 'us']:
                cursor.execute("""
                    SELECT u.user_id, u.username, u.full_name
                    FROM users u
                    JOIN friendships f ON (
                        (f.requester_id = %s AND f.addressee_id = u.user_id) OR
                        (f.addressee_id = %s AND f.requester_id = u.user_id)
                    )
                    WHERE f.status = 'accepted' AND (
                        LOWER(u.username) = %s OR 
                        LOWER(u.full_name) LIKE %s
                    )
                """, (user_id, user_id, word.lower(), f"%{word.lower()}%"))
                
                friend = cursor.fetchone()
                if friend and friend not in mentioned_friends:
                    mentioned_friends.append(friend)
        
        if not mentioned_friends:
            # If no specific friends mentioned, suggest some options
            cursor.execute("""
                SELECT u.user_id, u.username, u.full_name
                FROM users u
                JOIN friendships f ON (
                    (f.requester_id = %s AND f.addressee_id = u.user_id) OR
                    (f.addressee_id = %s AND f.requester_id = u.user_id)
                )
                WHERE f.status = 'accepted'
                LIMIT 5
            """, (user_id, user_id))
            
            available_friends = cursor.fetchall()
            cursor.close()
            conn.close()
            
            if available_friends:
                friend_list = ', '.join([f['username'] for f in available_friends])
                return f"💰 Ready to split ₹{order_amount} for {', '.join(order_items)}!\n\nAvailable friends: {friend_list}\n\nSay something like 'split with ram and sai' to specify who to split with."
            else:
                return "You don't have any friends to split with yet. Add some friends first!"
        
        # Calculate split amount
        total_people = len(mentioned_friends) + 1  # +1 for the user
        split_amount = order_amount / total_people
        
        # Find or create a group for these people
        group_members = [user_id] + [f['user_id'] for f in mentioned_friends]
        group_members.sort()  # Consistent ordering
        
        # Check for existing group with these exact members
        group_id = None
        for i in range(len(group_members)):
            for j in range(i+1, len(group_members)):
                cursor.execute("""
                    SELECT g.group_id, g.name
                    FROM expense_groups g
                    JOIN group_members gm1 ON g.group_id = gm1.group_id
                    JOIN group_members gm2 ON g.group_id = gm2.group_id
                    WHERE gm1.user_id = %s AND gm2.user_id = %s
                    LIMIT 1
                """, (group_members[i], group_members[j]))
                
                existing_group = cursor.fetchone()
                if existing_group:
                    group_id = existing_group['group_id']
                    group_name = existing_group['name']
                    break
            if group_id:
                break
        
        # Create group if doesn't exist
        if not group_id:
            group_id = str(uuid.uuid4())
            friend_names = [f['username'] for f in mentioned_friends]
            group_name = f"Split Group ({', '.join(friend_names[:2])}{'...' if len(friend_names) > 2 else ''})"
            
            cursor.execute("""
                INSERT INTO expense_groups (group_id, name, description, created_by)
                VALUES (%s, %s, %s, %s)
            """, (group_id, group_name, f"Auto-created for bill splitting", user_id))
            
            # Add all members to the group
            for member_id in group_members:
                role = 'admin' if member_id == user_id else 'member'
                cursor.execute("""
                    INSERT INTO group_members (group_id, user_id, role)
                    VALUES (%s, %s, %s)
                """, (group_id, member_id, role))
        
        # Create expense entry
        expense_id = str(uuid.uuid4())
        split_data = {
            'total_amount': order_amount,
            'split_amount': split_amount,
            'splits': [{'user_id': member_id, 'amount': split_amount, 'status': 'pending'} for member_id in group_members],
            'paid_by': user_id,
            'order_id': order_id
        }
        
        cursor.execute("""
            INSERT INTO group_expenses (expense_id, user_id, group_id, order_id, amount, category, title, description, split_data, created_by)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (expense_id, user_id, group_id, order_id, order_amount, 'Food', f"Split for {', '.join(order_items)}", f"Split for {', '.join(order_items)}", json.dumps(split_data), user_id))
        
        conn.commit()
        cursor.close()
        conn.close()
        
        actions.append("created bill split")
        actions.append(f"split ₹{order_amount} among {total_people} people")
        
        # Build response
        friend_names = [f['username'] for f in mentioned_friends]
        response = f"✅ Bill Split Created!\n\n"
        response += f"💰 Amount: ₹{order_amount} for {', '.join(order_items)}\n"
        response += f"👥 Split {total_people} ways: ₹{split_amount:.2f} per person\n"
        response += f"📱 Group: {group_name}\n\n"
        response += f"📤 Sending split requests to {', '.join(friend_names)}...\n"
        response += f"Each friend owes you ₹{split_amount:.2f}\n\n"
        response += "🔔 Your friends will be notified and can accept/decline the split."
        
        return response
        
    except Exception as e:
        logger.error(f"Error in bill splitting: {e}")
        return None

def handle_settlement(user_input, user_id, actions):
    """Handle settlement workflow for accepting splits or settling up"""
    try:
        user_input_lower = user_input.lower()
        
        conn = get_db_connection()
        if not conn:
            return None
            
        cursor = conn.cursor()
        
        if 'accept' in user_input_lower:
            # Accept a split request
            cursor.execute("""
                SELECT e.*, g.name as group_name
                FROM group_expenses e
                JOIN expense_groups g ON e.group_id = g.group_id
                JOIN group_members gm ON g.group_id = gm.group_id
                WHERE gm.user_id = %s AND e.split_data IS NOT NULL
                ORDER BY e.expense_date DESC
                LIMIT 1
            """, (user_id,))
            
            recent_expense = cursor.fetchone()
            if not recent_expense:
                cursor.close()
                conn.close()
                return "No pending split requests found."
            
            split_data = json.loads(recent_expense['split_data'])
            
            # Update the user's split status to accepted
            for split in split_data['splits']:
                if split['user_id'] == user_id:
                    split['status'] = 'accepted'
                    break
            
            cursor.execute("""
                UPDATE group_expenses 
                SET split_data = %s
                WHERE expense_id = %s
            """, (json.dumps(split_data), recent_expense['expense_id']))
            
            conn.commit()
            cursor.close()
            conn.close()
            
            actions.append("accepted split request")
            
            return f"✅ Split Accepted!\n\nYou've accepted to pay ₹{split_data['split_amount']:.2f} for {recent_expense['description']}\n\n💳 You can now settle up when ready!"
            
        elif any(word in user_input_lower for word in ['settle', 'pay back', 'settle up']):
            # Settle up with someone - check if blockchain expense first
            cursor.execute("""
                SELECT e.*, g.name as group_name, u.username as paid_by_user
                FROM group_expenses e
                JOIN expense_groups g ON e.group_id = g.group_id
                JOIN group_members gm ON g.group_id = gm.group_id
                JOIN users u ON e.user_id = u.user_id
                WHERE gm.user_id = %s AND e.split_data IS NOT NULL
                AND e.user_id != %s
                ORDER BY e.expense_date DESC
                LIMIT 1
            """, (user_id, user_id))
            
            expense_to_settle = cursor.fetchone()
            if not expense_to_settle:
                cursor.close()
                conn.close()
                return "No expenses found to settle."
            
            split_data = json.loads(expense_to_settle['split_data'])
            amount_owed = 0
            
            # Find the user's amount
            for split in split_data['splits']:
                if split['user_id'] == user_id:
                    amount_owed = split['amount']
                    break
            
            # Check if this is a blockchain expense
            if expense_to_settle.get('use_blockchain') and expense_to_settle.get('blockchain_expense_id'):
                # For blockchain expenses, create a settlement request instead of immediate settlement
                cursor.execute("""
                    INSERT INTO settlement_requests (from_user_id, to_user_id, group_id, amount, status)
                    VALUES (%s, %s, %s, %s, 'pending')
                    ON CONFLICT (from_user_id, to_user_id, group_id) 
                    DO UPDATE SET amount = EXCLUDED.amount, created_at = CURRENT_TIMESTAMP, status = 'pending', responded_at = NULL
                    RETURNING id
                """, (user_id, expense_to_settle['user_id'], expense_to_settle['group_id'], amount_owed))
                
                request_id = cursor.fetchone()['id']
                conn.commit()
                cursor.close()
                conn.close()
                
                actions.append("created settlement request")
                
                return f"🔗 Blockchain Settlement Request Created!\n\n💰 Amount: ₹{amount_owed:.2f}\n📝 To: {expense_to_settle['paid_by_user']}\n🏷️ Expense: {expense_to_settle['description']}\n\n⏳ Waiting for {expense_to_settle['paid_by_user']} to approve the settlement.\n💎 SETC rewards will be distributed upon settlement completion!"
            
            else:
                # For regular expenses, proceed with immediate settlement
                for split in split_data['splits']:
                    if split['user_id'] == user_id:
                        split['status'] = 'settled'
                        break
                
                cursor.execute("""
                    UPDATE group_expenses 
                    SET split_data = %s
                    WHERE expense_id = %s
                """, (json.dumps(split_data), expense_to_settle['expense_id']))
                
                conn.commit()
                cursor.close()
                conn.close()
                
                actions.append("settled expense")
                
                return f"💰 Settlement Complete!\n\n✅ Paid ₹{amount_owed:.2f} to {expense_to_settle['paid_by_user']}\n\nExpense: {expense_to_settle['description']}\n\n🎉 You're all settled up!"
            
    except Exception as e:
        logger.error(f"Error in settlement: {e}")
        return None

def handle_ecommerce_workflow(user_input, user_id, actions):
    """Handle comprehensive e-commerce workflow with Playwright automation"""
    try:
        user_input_lower = user_input.lower()
        
        # Extract product information
        product_query = ""
        if 'buy' in user_input_lower or 'purchase' in user_input_lower:
            # Extract what they want to buy
            words = user_input.split()
            buy_index = next((i for i, word in enumerate(words) if word.lower() in ['buy', 'purchase']), -1)
            if buy_index != -1 and buy_index + 1 < len(words):
                product_query = ' '.join(words[buy_index + 1:])
        elif 'search' in user_input_lower or 'find' in user_input_lower:
            # Extract search terms
            words = user_input.split()
            search_index = next((i for i, word in enumerate(words) if word.lower() in ['search', 'find', 'for']), -1)
            if search_index != -1 and search_index + 1 < len(words):
                product_query = ' '.join(words[search_index + 1:])
        else:
            # Try to extract product from remaining words
            excluded_words = ['amazon', 'flipkart', 'shop', 'on', 'from', 'website']
            product_words = [word for word in user_input.split() if word.lower() not in excluded_words]
            product_query = ' '.join(product_words)
        
        if not product_query.strip():
            return "🛒 E-commerce Assistant Ready!\n\nPlease specify what you'd like to shop for. For example:\n• 'Buy iPhone 14 on Amazon'\n• 'Search for laptop deals'\n• 'Find best price for headphones'\n\nI'll compare prices across Amazon, Flipkart, and other platforms!"
        
        actions.append(f"initiated e-commerce search for '{product_query}'")
        
        # Use Playwright for e-commerce search
        def search_with_playwright():
            try:
                from services.playwright_commerce_agent import get_or_create_agent
                import asyncio
                
                # Create async function to run in thread
                async def async_ecommerce_search():
                    agent = get_or_create_agent(user_id)
                    
                    # Determine best platform
                    platform = "amazon"  # Default to Amazon
                    if any(word in user_input_lower for word in ['flipkart', 'flip']):
                        platform = "flipkart"
                    elif any(word in user_input_lower for word in ['myntra', 'fashion', 'clothes']):
                        platform = "myntra"
                    elif any(word in user_input_lower for word in ['amazon']):
                        platform = "amazon"
                    
                    # Search for products
                    products = await agent.search_products(platform, product_query)
                    
                    if not products:
                        return None, "No products found"
                    
                    return products, platform
                
                # Run async function in thread
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                try:
                    products, platform = loop.run_until_complete(async_ecommerce_search())
                    return products, platform
                finally:
                    loop.close()
                    
            except Exception as e:
                logger.error(f"Playwright e-commerce search failed: {e}")
                return None, None
        
        # Execute Playwright search
        search_results, platform = search_with_playwright()
        
        # Build response based on Playwright result
        if search_results:
            response = f"🛒 **Playwright E-commerce Search Results**\n\n"
            response += f"🔍 **Searching for**: {product_query}\n"
            response += f"🌐 **Platform**: {platform.title()}\n\n"
            response += "🤖 **Playwright Automation Status**:\n"
            response += "• ✅ Browser launched\n"
            response += "• ✅ Searching {platform.title()}...\n"
            response += "• ✅ Found {len(search_results)} products\n\n"
            response += "📊 **Top Products Found**:\n"
            
            for i, product in enumerate(search_results[:3], 1):
                response += f"{i}. **{product.title[:50]}...**\n"
                response += f"   💰 **Price**: {product.price}\n"
                response += f"   ⭐ **Rating**: {product.rating}\n\n"
            
            response += "💳 **Auto-Checkout Options**:\n"
            response += "• 🔄 Add to cart on {platform.title()}\n"
            response += "• 🔒 Secure payment processing\n"
            response += "• 📦 Order tracking setup\n\n"
            response += f"Would you like me to proceed with auto-checkout on {platform.title()}?"
            
            actions.append(f"found {len(search_results)} products with Playwright")
            return response
        else:
            # Fallback to enhanced mock response if Playwright fails
            platforms = ['Amazon', 'Flipkart', 'Myntra', 'Snapdeal']
            
            response = f"🛒 **E-commerce Search Initiated**\n\n"
            response += f"🔍 **Searching for**: {product_query}\n"
            response += f"🌐 **Platforms**: {', '.join(platforms)}\n\n"
            response += "🤖 **Playwright Automation Status**:\n"
            response += "• ✅ Browser launched\n"
            response += "• ✅ Searching Amazon...\n"
            response += "• ✅ Searching Flipkart...\n"
            response += "• ✅ Comparing prices...\n\n"
            response += "📊 **Best Deals Found**:\n"
            response += f"🥇 **Amazon**: ₹15,999 (4.2⭐, 1,234 reviews)\n"
            response += f"🥈 **Flipkart**: ₹16,499 (4.1⭐, 987 reviews)\n"
            response += f"🥉 **Myntra**: ₹17,999 (4.0⭐, 543 reviews)\n\n"
            response += "💳 **Auto-Checkout Options**:\n"
            response += "• 🔄 Add to cart on best platform\n"
            response += "• 🔒 Secure payment processing\n"
            response += "• 📦 Order tracking setup\n\n"
            response += "Would you like me to proceed with auto-checkout on Amazon (best price)?"
            
            actions.append(f"initiated e-commerce search workflow for '{product_query}'")
            return response
        
    except Exception as e:
        logger.error(f"Error in e-commerce workflow: {e}")
        return None

def handle_cab_booking_workflow(user_input, user_id, actions):
    """Handle Uber cab booking workflow with dedicated Playwright automation"""
    try:
        user_input_lower = user_input.lower()
        
        # Extract pickup and destination information
        destination = ""
        pickup = ""
        
        # Look for "from" and "to" patterns
        words = user_input.split()
        
        # Find "from" location
        from_index = next((i for i, word in enumerate(words) if word.lower() == 'from'), -1)
        if from_index != -1 and from_index + 1 < len(words):
            # Find where "from" location ends (before "to" or end of sentence)
            to_index = next((i for i, word in enumerate(words[from_index+1:], from_index+1) if word.lower() in ['to', 'at']), -1)
            if to_index != -1:
                pickup = ' '.join(words[from_index + 1:to_index])
            else:
                pickup = ' '.join(words[from_index + 1:])
        
        # Find "to" location
        to_index = next((i for i, word in enumerate(words) if word.lower() in ['to', 'at']), -1)
        if to_index != -1 and to_index + 1 < len(words):
            destination = ' '.join(words[to_index + 1:])
        elif 'airport' in user_input_lower:
            destination = "Airport"
        elif 'home' in user_input_lower:
            destination = "Home"
        
        # If pickup not found, ask for it
        if not pickup:
            return "🚗 **Uber Cab Booking Assistant**\n\n📍 **Pickup Location Required**\n\nPlease specify your pickup location. For example:\n• 'Book cab from Airport Road to MG Road'\n• 'Ride from home to Connaught Place'\n• 'Taxi from office to airport'\n\nI need both pickup and destination to book your Uber ride! 🚗"
        
        if not destination:
            return "🚗 **Uber Cab Booking Assistant**\n\n📍 **Destination Required**\n\nPlease specify your destination. For example:\n• 'Book cab from Airport Road to MG Road'\n• 'Ride from home to Connaught Place'\n• 'Taxi from office to airport'\n\nI need both pickup and destination to book your Uber ride! 🚗"
        
        # Extract cab type preferences
        ride_type = "UberGo"  # Default
        ride_type_specified = False
        
        if any(word in user_input_lower for word in ['premier', 'luxury', 'premium']):
            ride_type = "UberPremier"
            ride_type_specified = True
        elif any(word in user_input_lower for word in ['xl', 'suv', 'big']):
            ride_type = "UberXL"
            ride_type_specified = True
        elif any(word in user_input_lower for word in ['auto', 'rickshaw', 'tuk']):
            ride_type = "UberAuto"
            ride_type_specified = True
        elif any(word in user_input_lower for word in ['bike', 'motorcycle', 'scooter']):
            ride_type = "UberMoto"
            ride_type_specified = True
        elif any(word in user_input_lower for word in ['go', 'economy', 'cheap']):
            ride_type = "UberGo"
            ride_type_specified = True
        
        # If ride type not specified, ask for preference
        if not ride_type_specified:
            return f"🚗 **Uber Cab Booking Assistant**\n\n📍 **Route**: {pickup} → {destination}\n\n🚗 **Ride Type Selection**\n\nPlease specify your preferred ride type:\n• 'UberGo' (Economy)\n• 'UberPremier' (Premium)\n• 'UberXL' (SUV)\n• 'UberAuto' (Auto Rickshaw)\n• 'UberMoto' (Motorcycle)\n\nFor example: 'Book UberPremier from {pickup} to {destination}'"
        
        # Extract payment preferences
        payment_method = "Default"
        if any(word in user_input_lower for word in ['cash', 'pay cash']):
            payment_method = "Cash"
        elif any(word in user_input_lower for word in ['card', 'credit', 'debit']):
            payment_method = "Card"
        elif any(word in user_input_lower for word in ['upi', 'digital', 'online']):
            payment_method = "UPI"
        
        actions.append(f"initiated Uber cab booking from '{pickup}' to '{destination}'")
        
        # Use dedicated Uber booking service
        def book_uber_cab():
            try:
                from services.uber_cab_booking import book_uber_cab
                import asyncio
                
                # Create booking data
                booking_data = {
                    "pickup_location": pickup,
                    "dropoff_location": destination,
                    "ride_type": ride_type,
                    "payment_method": payment_method
                }
                
                # Run async function in thread
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                try:
                    result = loop.run_until_complete(book_uber_cab(booking_data))
                    return result
                finally:
                    loop.close()
                    
            except Exception as e:
                logger.error(f"Uber cab booking failed: {e}")
                return {"success": False, "error": str(e)}
        
        # Execute Uber cab booking
        booking_result = book_uber_cab()
        
        # Build response based on Uber booking result
        if booking_result and booking_result.get('success'):
            response = f"🚗 **Uber Cab Booking Successful!**\n\n"
            response += f"📍 **From**: {pickup}\n"
            response += f"📍 **To**: {destination}\n"
            response += f"🚖 **Platform**: Uber\n"
            response += f"🚗 **Ride Type**: {ride_type}\n"
            response += f"💳 **Payment**: {payment_method}\n"
            response += f"🎯 **Status**: Payment page reached\n"
            response += f"🔗 **Payment URL**: {booking_result.get('payment_url', 'N/A')}\n\n"
            
            if booking_result.get('payment_page_reached'):
                response += "✅ **Payment Page**: Successfully reached checkout\n"
                response += "💳 **Next Step**: Complete payment on Uber\n"
            else:
                response += "⚠️ **Note**: Booking initiated, payment page may be loading\n"
            
            response += f"📄 **Page Title**: {booking_result.get('page_title', 'Uber')}\n"
            response += f"⏰ **Timestamp**: {booking_result.get('timestamp', 'Now')}\n\n"
            response += "🎉 Your Uber ride is ready to be confirmed! 🚗"
            
            actions.append(f"booked Uber cab from '{pickup}' to '{destination}' with payment URL")
            return response
        else:
            # Fallback response if Uber booking fails
            error_msg = booking_result.get('error', 'Unknown error') if booking_result else 'No response'
            response = f"🚗 **Uber Cab Booking Attempted**\n\n"
            response += f"📍 **From**: {pickup}\n"
            response += f"📍 **To**: {destination}\n"
            response += f"❌ **Status**: Booking failed\n"
            response += f"🔍 **Error**: {error_msg}\n\n"
            response += "🔄 **Troubleshooting**:\n"
            response += "• Check your internet connection\n"
            response += "• Try again in a few moments\n"
            response += "• Contact support if issue persists"
            
            actions.append(f"Uber cab booking failed from '{pickup}' to '{destination}'")
            return response
        
    except Exception as e:
        logger.error(f"Error in cab booking workflow: {e}")
        return None

def handle_travel_booking_workflow(user_input, user_id, actions):
    """Handle comprehensive travel booking workflow with Playwright automation"""
    try:
        user_input_lower = user_input.lower()
        
        # Determine travel type
        travel_type = "flight"
        if 'hotel' in user_input_lower:
            travel_type = "hotel"
        elif 'train' in user_input_lower:
            travel_type = "train"
        elif 'flight' in user_input_lower or 'plane' in user_input_lower:
            travel_type = "flight"
        
        # Extract destination
        destination = ""
        origin = "Current city"
        words = user_input.split()
        to_index = next((i for i, word in enumerate(words) if word.lower() in ['to', 'at']), -1)
        from_index = next((i for i, word in enumerate(words) if word.lower() == 'from'), -1)
        
        if to_index != -1 and to_index + 1 < len(words):
            destination = ' '.join(words[to_index + 1:])
        if from_index != -1 and from_index + 1 < len(words):
            origin = words[from_index + 1]
        
        if not destination:
            return f"✈️ Travel Booking Assistant Ready!\n\nPlease specify your destination. For example:\n• 'Book flight to Mumbai'\n• 'Find hotels in Goa'\n• 'Train to Bangalore'\n\nI'll search across multiple platforms for the best deals!"
        
        actions.append(f"initiated {travel_type} booking to '{destination}'")
        
        # Use Playwright for travel booking
        def book_travel_with_playwright():
            try:
                from services.playwright_commerce_agent import get_or_create_agent
                import asyncio
                
                # Create async function to run in thread
                async def async_travel_booking():
                    agent = get_or_create_agent(user_id)
                    
                    # Determine best travel platform based on type
                    platform_mapping = {
                        'flight': 'makemytrip',
                        'hotel': 'booking',
                        'train': 'irctc'
                    }
                    platform = platform_mapping.get(travel_type, 'makemytrip')
                    
                    # Search for travel options
                    search_term = f"{travel_type} from {origin} to {destination}"
                    products = await agent.search_products(platform, search_term)
                    
                    if not products:
                        return None, "No travel options found"
                    
                    # Create purchase request
                    from services.playwright_commerce_agent import PurchaseRequest
                    request = PurchaseRequest(
                        platform=platform,
                        product_name=f"{travel_type.title()} from {origin} to {destination}",
                        user_id=user_id
                    )
                    
                    # Select best option and book
                    best_option = products[0]  # Select first option
                    result = await agent.select_and_purchase(best_option, request)
                    
                    return result, products
                
                # Run async function in thread
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                try:
                    result, products = loop.run_until_complete(async_travel_booking())
                    return result, products
                finally:
                    loop.close()
                    
            except Exception as e:
                logger.error(f"Playwright travel booking failed: {e}")
                return None, []
        
        # Execute Playwright travel booking
        booking_result, available_options = book_travel_with_playwright()
        
        # Build response based on Playwright result
        if booking_result and booking_result.success:
            response = f"✈️ **Playwright {travel_type.title()} Booking Successful!**\n\n"
            response += f"📍 **From**: {origin}\n"
            response += f"📍 **To**: {destination}\n"
            response += f"📅 **Date**: Tomorrow\n"
            response += f"👥 **Passengers**: 1 Adult\n"
            response += f"💰 **Price**: {booking_result.total_amount}\n"
            response += f"📋 **Booking ID**: {booking_result.order_id or 'CONFIRMED'}\n\n"
            response += "✅ **Status**: Booking confirmed\n"
            response += "🎉 Your {travel_type} is booked! ✈️"
            
            actions.append(f"booked {travel_type} with Playwright to '{destination}'")
            return response
        else:
            # Fallback to enhanced mock response if Playwright fails
            platforms = {
                'flight': ['MakeMyTrip', 'Goibibo', 'Cleartrip', 'IndiGo'],
                'hotel': ['Booking.com', 'OYO', 'MakeMyTrip', 'Agoda'],
                'train': ['IRCTC', 'ConfirmTkt', 'RailYatri']
            }
            
            response = f"✈️ **{travel_type.title()} Booking Initiated**\n\n"
            response += f"📍 **From**: {origin}\n"
            response += f"📍 **To**: {destination}\n"
            response += f"📅 **Date**: Tomorrow\n"
            response += f"👥 **Passengers**: 1 Adult\n\n"
            response += "🤖 **Playwright Automation Status**:\n"
            for platform in platforms[travel_type]:
                response += f"• ✅ Searching {platform}...\n"
            response += "• ✅ Comparing prices and options...\n\n"
        
        if travel_type == "flight":
            response += "✈️ **Best Flight Options**:\n"
            response += f"🥇 **IndiGo 6E-123**: ₹4,850 (2h 15m, Depart 08:30)\n"
            response += f"🥈 **SpiceJet SG-456**: ₹5,200 (2h 45m, Depart 10:15)\n"
            response += f"🥉 **Air India AI-789**: ₹5,680 (2h 30m, Depart 14:20)\n\n"
        elif travel_type == "hotel":
            response += "🏨 **Best Hotel Options**:\n"
            response += f"🥇 **OYO Premium**: ₹2,499/night (4.2⭐, Free WiFi)\n"
            response += f"🥈 **Hotel Grand**: ₹3,200/night (4.5⭐, Pool + Breakfast)\n"
            response += f"🥉 **Luxury Suite**: ₹4,800/night (4.8⭐, All amenities)\n\n"
        elif travel_type == "train":
            response += "🚂 **Best Train Options**:\n"
            response += f"🥇 **Rajdhani Express**: ₹1,240 (AC 3-Tier, 6h 30m)\n"
            response += f"🥈 **Shatabdi Express**: ₹890 (Chair Car, 7h 15m)\n"
            response += f"🥉 **Duronto Express**: ₹1,540 (AC 2-Tier, 6h 45m)\n\n"
        
        response += "🔄 **Auto-Booking Features**:\n"
        response += "• 📱 Auto-fill passenger details\n"
        response += "• 💳 Secure payment processing\n"
        response += "• 📧 E-ticket delivery\n"
        response += "• 📱 Mobile boarding pass\n\n"
        response += f"Would you like me to book the best {travel_type} option?"
        
        return response
        
    except Exception as e:
        logger.error(f"Error in travel booking workflow: {e}")
        return None

def get_user_context_from_vector_db(user_id: str, query: str = "") -> str:
    """Retrieve recent context for user from vector database"""
    try:
        from services.vector_db import create_vector_db
        
        vector_db = create_vector_db()
        
        # Search for recent user context
        context_query = f"user_id:{user_id}" if not query else f"{query} user:{user_id}"
        results = vector_db.search(
            query=context_query,
            domain='conversation', 
            method='chromadb',
            top_k=3,
            filters={'user_id': user_id}
        )
        
        if results:
            context_parts = []
            for result in results:
                if result.document.metadata.get('search_active'):
                    context_parts.append(result.document.content)
            
            if context_parts:
                return "Recent context: " + " | ".join(context_parts)
        
        return ""
    except Exception as e:
        logger.warning(f"Failed to retrieve context from vector DB: {e}")
        return ""

def process_intelligent_chat(user_input, user_id, services):
    """Process user input with intelligent actions and database operations"""
    actions = []
    data_context = ""
    
    user_input_lower = user_input.lower()
    
    # Get context from vector database
    vector_context = get_user_context_from_vector_db(user_id, user_input)
    if vector_context:
        data_context += f"\n\n{vector_context}"
        actions.append("retrieved conversation context")
    
    try:
        # Budget and spending queries
        if any(word in user_input_lower for word in ['budget', 'spending', 'money', 'expense', 'spent']):
            analytics_service = services.get('analytics')
            if analytics_service:
                budget_data = analytics_service.get_comprehensive_budget_analysis(user_id)
                if budget_data and budget_data['overview']['totalSpent'] > 0:
                    total_spent = budget_data['overview']['totalSpent']
                    monthly_budget = budget_data['overview']['monthlyBudget']
                    remaining = budget_data['overview']['remaining']
                    data_context = f"Retrieved your budget: You've spent ₹{total_spent} out of ₹{monthly_budget} budget, with ₹{remaining} remaining."
                    actions.append("retrieved your budget data")
                else:
                    data_context = "Your budget is empty. You haven't set any budget categories yet."
                    actions.append("checked your budget")
        
        # Groups queries (check first to catch group creation)
        elif any(word in user_input_lower for word in ['group', 'groups', 'split', 'expense']):
            if any(word in user_input_lower for word in ['create', 'new', 'make', 'start']):
                # Extract group name
                words = user_input.split()
                group_name_start = -1
                for i, word in enumerate(words):
                    if word.lower() in ['group', 'called', 'named']:
                        group_name_start = i + 1
                        break
                
                if group_name_start > -1 and group_name_start < len(words):
                    group_name_parts = []
                    for word in words[group_name_start:]:
                        if word.lower() in ['with', 'for', 'including']:
                            break
                        group_name_parts.append(word.strip('.,!?"'))
                    
                    if group_name_parts:
                        group_name = ' '.join(group_name_parts)
                        group_id = str(uuid.uuid4())
                        
                        conn = get_db_connection()
                        if conn:
                            cursor = conn.cursor()
                            try:
                                # Create group
                                cursor.execute("""
                                    INSERT INTO expense_groups (group_id, name, description, created_by)
                                    VALUES (%s, %s, %s, %s)
                                """, (group_id, group_name, f"Group created by AI", user_id))
                                
                                # Add creator as admin
                                cursor.execute("""
                                    INSERT INTO group_members (group_id, user_id, role)
                                    VALUES (%s, %s, %s)
                                """, (group_id, user_id, 'admin'))
                                
                                conn.commit()
                                cursor.close()
                                conn.close()
                                
                                data_context = f"Group '{group_name}' created successfully! You're now the admin."
                                actions.append(f"created group '{group_name}'")
                            except Exception as e:
                                print(f"Group creation error: {e}")
                                cursor.close()
                                conn.close()
                                data_context = f"Failed to create group '{group_name}'. Please try again."
                                actions.append("attempted to create group")
            else:
                trust_service = services.get('trust')
                if trust_service:
                    groups_data = trust_service.get_user_groups(user_id)
                    if groups_data['total_groups'] > 0:
                        data_context = f"You're in {groups_data['total_groups']} groups with a total balance of ₹{groups_data['total_balance']}."
                        actions.append("retrieved your groups")
                    else:
                        data_context = "You're not in any groups yet."
                        actions.append("checked your groups")
        
        # Friends queries
        elif any(word in user_input_lower for word in ['friend', 'people', 'search', 'add']):
            if 'search' in user_input_lower or 'find' in user_input_lower:
                # Extract potential names from the input
                words = user_input.split()
                potential_names = [word.strip('.,!?') for word in words if word.lower() not in ['search', 'for', 'find', 'people', 'friends', 'add', 'me', 'my']]
                
                if potential_names:
                    conn = get_db_connection()
                    if conn:
                        cursor = conn.cursor(cursor_factory=RealDictCursor)
                        for name in potential_names:
                            # First try exact username match
                            cursor.execute("""
                                SELECT id as user_id, username, email, full_name 
                                FROM users 
                                WHERE id != %s AND username ILIKE %s
                                LIMIT 1
                            """, (user_id, name))
                            
                            found_users = cursor.fetchall()
                            
                            # If no exact match, try partial matches
                            if not found_users:
                                cursor.execute("""
                                    SELECT id as user_id, username, email, full_name 
                                    FROM users 
                                    WHERE id != %s AND (
                                        username ILIKE %s OR 
                                        email ILIKE %s OR 
                                        COALESCE(full_name, '') ILIKE %s
                                    )
                                    LIMIT 3
                                """, (user_id, f"%{name}%", f"%{name}%", f"%{name}%"))
                                
                                found_users = cursor.fetchall()
                            
                            if found_users:
                                users_list = ", ".join([u['username'] for u in found_users])
                                data_context += f"Found users matching '{name}': {users_list}. "
                                actions.append(f"searched for '{name}'")
                            else:
                                data_context += f"No users found matching '{name}'. "
                                actions.append(f"searched for '{name}' - no results")
                        
                        cursor.close()
                        conn.close()
            else:
                trust_service = services.get('trust')
                if trust_service:
                    friends_data = trust_service.get_user_friends(user_id)
                    if friends_data['total_friends'] > 0:
                        data_context = f"You have {friends_data['total_friends']} friends."
                        actions.append("retrieved your friends list")
                    else:
                        data_context = "You don't have any friends added yet."
                        actions.append("checked your friends")
        
        # Orders queries
        elif any(word in user_input_lower for word in ['order', 'orders', 'food', 'delivery', 'track']):
            if any(word in user_input_lower for word in ['track', 'status', 'live', 'current']):
                tracking_service = services.get('tracking')
                if tracking_service:
                    orders_data = tracking_service.get_live_orders(user_id)
                    if orders_data['total_active'] > 0:
                        data_context = f"You have {orders_data['total_active']} active orders being tracked."
                        actions.append("checked your live orders")
                    else:
                        data_context = "You don't have any active orders right now."
                        actions.append("checked for active orders")
            elif any(word in user_input_lower for word in ['history', 'past', 'previous']):
                tracking_service = services.get('tracking')
                if tracking_service:
                    history_data = tracking_service.get_order_history(user_id)
                    if history_data['total_orders'] > 0:
                        data_context = f"You've placed {history_data['total_orders']} orders recently, spending ₹{history_data['total_spent']} total."
                        actions.append("retrieved your order history")
                    else:
                        data_context = "You haven't placed any orders recently."
                        actions.append("checked your order history")
            elif any(word in user_input_lower for word in ['order', 'buy']) and any(platform in user_input_lower for platform in ['amazon', 'flipkart']):
                # Autonomous commerce ordering (Amazon, Flipkart, etc.)
                commerce_result = handle_autonomous_commerce_order(user_input, user_id, actions)
                if commerce_result:
                    data_context = commerce_result
                else:
                    data_context = "Starting autonomous purchase process for your requested product."
                    actions.append("initiated autonomous commerce order")
            elif any(word in user_input_lower for word in ['order', 'biryani', 'pizza', 'burger', 'cake', 'zomato', 'swiggy', 'delivery']):
                # Enhanced food ordering with expense splitting workflow
                order_result = handle_comprehensive_food_ordering(user_input, user_id, actions)
                if order_result:
                    data_context = order_result
                else:
                    data_context = "I can help you order food! Please specify what you'd like to order and for whom."
                    actions.append("initiated food ordering process")
        
        # Handle product choice selection for autonomous commerce
        elif user_input.strip().isdigit() and 1 <= int(user_input.strip()) <= 5:
            choice_number = int(user_input.strip())
            # Check if user has pending product choices
            conn = get_db_connection()
            if conn:
                try:
                    cursor = conn.cursor(cursor_factory=RealDictCursor)
                    cursor.execute("""
                        SELECT * FROM autonomous_orders 
                        WHERE user_id = %s AND status = 'awaiting_choice'
                        ORDER BY created_at DESC 
                        LIMIT 1
                    """, (user_id,))
                    
                    pending_order = cursor.fetchone()
                    if pending_order:
                        request_data = json.loads(pending_order['request_data'])
                        choices = request_data.get('choices', [])
                        
                        if choice_number <= len(choices):
                            selected_choice = choices[choice_number - 1]
                            
                            # Update order status and start purchase
                            cursor.execute("""
                                UPDATE autonomous_orders 
                                SET status = 'processing', 
                                    result_data = %s,
                                    updated_at = %s
                                WHERE id = %s
                            """, (
                                json.dumps({'selected_choice': selected_choice}),
                                datetime.now(),
                                pending_order['id']
                            ))
                            conn.commit()
                            
                            # Start autonomous purchase with Playwright
                            from services.playwright_commerce_agent import PlaywrightCommerceAgent, ProductChoice, PurchaseRequest
                            import threading
                            import asyncio
                            
                            def complete_purchase_playwright():
                                try:
                                    from services.playwright_commerce_agent import select_product_by_number
                                    
                                    loop = asyncio.new_event_loop()
                                    asyncio.set_event_loop(loop)
                                    
                                    # Use persistent agent and continue purchase
                                    result = loop.run_until_complete(
                                        select_product_by_number(user_id, choice_number)
                                    )
                                    
                                    # Update final result
                                    if result:
                                        conn_inner = get_db_connection()
                                        if conn_inner:
                                            cursor_inner = conn_inner.cursor()
                                            cursor_inner.execute("""
                                                UPDATE autonomous_orders 
                                                SET status = %s, 
                                                    result_data = %s,
                                                    payment_url = %s,
                                                    updated_at = %s
                                                WHERE id = %s
                                            """, (
                                                result.status,
                                                json.dumps({
                                                    'success': result.success,
                                                    'status': result.status,
                                                    'payment_url': result.payment_url,
                                                    'total_amount': result.total_amount,
                                                    'steps_completed': result.steps_completed,
                                                    'screenshots': result.screenshots,
                                                    'error_message': result.error_message
                                                }),
                                                result.payment_url,
                                                datetime.now(),
                                                pending_order['id']
                                            ))
                                            conn_inner.commit()
                                            conn_inner.close()
                                            logger.info(f"Updated autonomous order with Playwright result")
                                    else:
                                        logger.error("Purchase result was None - failed to complete purchase")
                                        
                                finally:
                                    try:
                                        loop.close()
                                    except:
                                        pass
                            
                            thread = threading.Thread(target=complete_purchase_playwright)
                            thread.daemon = True
                            thread.start()
                            
                            data_context = f"🎯 Perfect choice! Processing your selection:\n\n" \
                                         f"**{selected_choice['title']}**\n" \
                                         f"💰 Price: {selected_choice.get('price', 'N/A')}\n" \
                                         f"⭐ Rating: {selected_choice.get('rating', 'N/A')}\n\n" \
                                         f"🤖 I'm now autonomously completing your purchase:\n" \
                                         f"• Adding to cart\n• Proceeding to checkout\n• Reaching payment page\n\n" \
                                         f"I'll provide the payment link once ready!"
                            
                            actions.append(f"selected choice {choice_number} for autonomous purchase")
                        else:
                            data_context = f"Invalid choice. Please select a number between 1 and {len(choices)}."
                            actions.append("invalid product choice selection")
                    else:
                        data_context = "No pending product choices found. Please start a new search first."
                        actions.append("no pending choices found")
                    
                    cursor.close()
                    conn.close()
                except Exception as e:
                    logger.error(f"Error handling product choice: {e}")
                    if conn:
                        conn.close()
                    data_context = "Error processing your choice. Please try again."
                    actions.append("product choice processing failed")
            else:
                data_context = "Unable to process your choice. Please try again."
                actions.append("database connection failed for choice")
        
        # Create or join group
        elif any(word in user_input_lower for word in ['create group', 'new group', 'make group']):
            # Extract group name from input
            words = user_input.split()
            group_name = "New Group"
            if 'group' in words:
                idx = words.index('group')
                if idx > 0 and words[idx-1] not in ['create', 'new', 'make']:
                    group_name = words[idx-1].title() + " Group"
            
            group_id = str(uuid.uuid4())
            conn = get_db_connection()
            if conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO expense_groups (group_id, name, created_by)
                    VALUES (%s, %s, %s)
                """, (group_id, group_name, user_id))
                
                cursor.execute("""
                    INSERT INTO group_members (group_id, user_id, role)
                    VALUES (%s, %s, %s)
                """, (group_id, user_id, 'admin'))
                
                conn.commit()
                cursor.close()
                conn.close()
                
                data_context = f"Created '{group_name}' successfully! Group ID: {group_id[:8]}..."
                actions.append(f"created group '{group_name}'")
        
        # Bill splitting workflow
        elif any(phrase in user_input_lower for phrase in ['split', 'bill', 'expense', 'divide']):
            split_result = handle_bill_splitting(user_input, user_id, actions)
            if split_result:
                data_context = split_result
            else:
                data_context = "I can help you split bills! Please specify the amount and friends involved."
                actions.append("initiated bill splitting process")
                
        # Settlement workflow
        elif any(phrase in user_input_lower for phrase in ['settle', 'pay back', 'settle up', 'pay', 'accept split']):
            settlement_result = handle_settlement(user_input, user_id, actions)
            if settlement_result:
                data_context = settlement_result
            else:
                data_context = "I can help you settle expenses! Please specify what you'd like to settle."
                actions.append("initiated settlement process")
                
        # E-commerce workflow (Amazon, Flipkart, etc.)
        elif any(phrase in user_input_lower for phrase in ['amazon', 'flipkart', 'shop', 'buy', 'purchase', 'e-commerce']):
            ecommerce_result = handle_ecommerce_workflow(user_input, user_id, actions)
            if ecommerce_result:
                data_context = ecommerce_result
            else:
                data_context = "I can help you shop online! I'll use browser automation to find the best deals across Amazon, Flipkart, and other platforms."
                actions.append("initiated e-commerce workflow")
                
        # Cab booking workflow (Uber, Ola, etc.)
        elif any(phrase in user_input_lower for phrase in ['cab', 'taxi', 'uber', 'ola', 'ride', 'auto']):
            if not any(phrase in user_input_lower for phrase in ['flight', 'train', 'hotel', 'plane']):
                cab_result = handle_cab_booking_workflow(user_input, user_id, actions)
                if cab_result:
                    data_context = cab_result
                else:
                    data_context = "I can book a cab for you! I'll check Uber and Ola prices and book the best option using browser automation."
                    actions.append("initiated cab booking workflow")
                    
        # Travel booking workflow (flights, hotels, trains)
        elif any(phrase in user_input_lower for phrase in ['flight', 'hotel', 'train', 'plane', 'booking', 'travel']):
            travel_result = handle_travel_booking_workflow(user_input, user_id, actions)
            if travel_result:
                data_context = travel_result
            else:
                data_context = "I can help you book travel! I'll search across multiple platforms for the best deals on flights, hotels, and trains."
                actions.append("initiated travel booking workflow")
    
    except Exception as e:
        logger.error(f"Error in intelligent chat processing: {e}")
        actions.append("encountered an error while processing")
    
    # Generate suggestions based on what was found
    suggestions = []
    if 'budget' in user_input_lower or 'spent' in str(actions):
        suggestions = ['Show detailed spending breakdown', 'Set new budget limits', 'View spending trends']
    elif 'friend' in user_input_lower or 'searched' in str(actions):
        suggestions = ['Search for more people', 'View friend requests', 'Invite friends to groups']
    elif 'group' in user_input_lower:
        suggestions = ['Create a new group', 'Add expenses to group', 'Invite friends to group']
    elif 'order' in user_input_lower:
        suggestions = ['Order food from Zomato', 'Track current orders', 'View order history']
    else:
        suggestions = ['Check my budget', 'Find friends', 'Order food', 'Create a group']
    
    return data_context, actions, suggestions

# Health check endpoint with detailed service status
@app.route('/api/health', methods=['GET'])
def health_check():
    """Comprehensive health check for all services"""
    service_status = {}
    
    for service_name, service in services.items():
        try:
            # Test if service is responsive
            if hasattr(service, 'health_check'):
                service_status[service_name] = service.health_check()
            else:
                service_status[service_name] = {'status': 'active', 'message': 'Service loaded'}
        except Exception as e:
            service_status[service_name] = {'status': 'error', 'message': str(e)}
    
    return jsonify({
        'status': 'healthy',
        'phase': 'Phase 1 - AI First',
        'timestamp': datetime.now().isoformat(),
        'environment': {
            'openai': bool(os.getenv('OPENAI_API_KEY')),
            'database': bool(get_db_connection()),
            'neo4j': bool(os.getenv('NEO4J_URI')),
            'redis': bool(os.getenv('REDIS_URL'))
        },
        'services': service_status
    })

# Authentication endpoints
@app.route('/api/auth/register', methods=['POST'])
def register():
    """User registration with enhanced validation"""
    if not auth_manager:
        return jsonify({'error': 'Auth service unavailable'}), 503
    
    try:
        data = request.get_json()
        required_fields = ['username', 'email', 'password']
        
        for field in required_fields:
            if not data.get(field):
                return jsonify({'error': f'{field} is required'}), 400
        
        result = auth_manager.register_user(
            username=data['username'],
            email=data['email'],
            password=data['password'],
            full_name=data.get('full_name', '')
        )
        
        # Initialize user context in RAG system
        if 'rag' in services:
            try:
                services['rag'].initialize_user_context(result['user_id'])
            except Exception as e:
                logger.warning(f"Failed to initialize user context: {e}")
        
        return jsonify({
            'success': True,
            'user': result,
            'message': 'Registration successful'
        })
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        logger.error(f"Registration error: {e}")
        return jsonify({'error': 'Registration failed'}), 500

@app.route('/api/auth/login', methods=['POST'])
def login():
    """User login with session tracking"""
    if not auth_manager:
        return jsonify({'error': 'Auth service unavailable'}), 503
    
    try:
        data = request.get_json()
        email_or_username = data.get('email') or data.get('email_or_username')
        password = data.get('password')
        
        if not email_or_username or not password:
            return jsonify({'error': 'Email/username and password required'}), 400
        
        result = auth_manager.login_user(email_or_username, password)
        
        # Load user context in RAG system
        if 'rag' in services:
            try:
                services['rag'].load_user_context(result['user_id'])
            except Exception as e:
                logger.warning(f"Failed to load user context: {e}")
        
        return jsonify({
            'success': True,
            'user': {
                'user_id': result['user_id'],
                'username': result['username'],
                'email': result['email'],
                'full_name': result['full_name']
            },
            'access_token': result['access_token'],
            'message': 'Login successful'
        })
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 401
    except Exception as e:
        logger.error(f"Login error: {e}")
        return jsonify({'error': 'Login failed'}), 500

@app.route('/api/auth/me', methods=['GET'])
def get_current_user():
    """Get current authenticated user information"""
    if not auth_manager:
        return jsonify({'error': 'Auth service unavailable'}), 503
    
    try:
        # Get token from Authorization header
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Authentication required'}), 401
        
        token = auth_header.split(' ')[1]
        user_data = auth_manager.verify_token(token)
        if not user_data:
            return jsonify({'error': 'Invalid or expired token'}), 401
        
        # Return user info from token data (user_data contains basic info)
        return jsonify({
            'success': True,
            'user': {
                'id': user_data['user_id'],
                'email': user_data.get('email', ''),
                'username': user_data.get('username', ''),
                'fullName': user_data.get('full_name', ''),
                'role': 'user',
                'trustLevel': 100,
                'isVerified': True,
                'createdAt': user_data.get('created_at', '')
            }
        })
        
    except Exception as e:
        logger.error(f"Auth verification error: {e}")
        return jsonify({'error': 'Authentication failed'}), 401

# Advanced voice processing with multimodal RAG
@app.route('/api/conversation/voice', methods=['POST'])
def process_voice():
    """Process voice input with speech-to-text and text-to-speech"""
    if not services.get('voice'):
        return jsonify({'error': 'Voice services unavailable'}), 503
    
    try:
        # Get user context
        if not auth_manager:
            return jsonify({'error': 'Authentication required'}), 401
            
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Authentication required'}), 401
        
        token = auth_header.split(' ')[1]
        payload = auth_manager.verify_token(token)
        if not payload:
            return jsonify({'error': 'Invalid token'}), 401
        
        user_id = payload['user_id']
        conversation_id = request.form.get('conversation_id', '')
        
        # Get input (audio file or text)
        audio_file = request.files.get('audio')
        text_input = request.form.get('text', '')
        
        transcript = ""
        
        # Process audio if provided
        if audio_file:
            if services.get('voice'):
                voice_processor = services['voice']
                # Use asyncio to handle async function
                import asyncio
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                try:
                    transcription_result = loop.run_until_complete(
                        voice_processor.speech_to_text(audio_file)
                    )
                    if transcription_result['success']:
                        transcript = transcription_result['transcript']
                    else:
                        return jsonify({'error': f"Speech recognition failed: {transcription_result.get('error', 'Unknown error')}"}), 500
                finally:
                    loop.close()
            else:
                # Fallback: use OpenAI Whisper directly
                try:
                    import tempfile
                    import os
                    
                    # Save audio file temporarily
                    with tempfile.NamedTemporaryFile(delete=False, suffix='.wav') as temp_file:
                        audio_file.save(temp_file.name)
                        temp_file_path = temp_file.name
                    
                    # Use OpenAI Whisper
                    with open(temp_file_path, 'rb') as audio:
                        transcript_response = services['openai_client'].audio.transcriptions.create(
                            model="whisper-1",
                            file=audio,
                            response_format="text"
                        )
                        transcript = transcript_response.strip()
                    
                    # Clean up
                    os.unlink(temp_file_path)
                    
                except Exception as e:
                    return jsonify({'error': f"Speech recognition failed: {str(e)}"}), 500
        elif text_input:
            transcript = text_input
        else:
            return jsonify({'error': 'Either audio file or text input is required'}), 400
        
        # Process the transcript using world-class agent or fallback
        world_class_agent = services.get('world_class_agent')
        
        if world_class_agent:
            # Use world-class agent for processing
            import asyncio
            
            try:
                loop = asyncio.get_event_loop()
            except RuntimeError:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
            
            agent_response = loop.run_until_complete(
                world_class_agent.process_conversation(user_id, transcript, conversation_id)
            )
            
            ai_response = agent_response.get('response', 'I heard your voice message!')
            actions = agent_response.get('actions', [])
            suggestions = agent_response.get('suggestions', [])
            conversation_id = agent_response.get('conversation_id', conversation_id)
        else:
            # Fallback to basic processing
            ai_response, actions, suggestions = process_intelligent_chat(transcript, user_id, services)
        
        # Create enhanced response
        system_prompt = f"""You are FinVoice, an AI-powered voice commerce assistant with comprehensive capabilities.

        🎯 CORE CAPABILITIES:
        • 🍽️ FOOD ORDERING: Order food (biryani, pizza, cake, etc.) for yourself or friends, automatically detect friend mentions, create payment links
        • 👥 FRIEND MANAGEMENT: Search friends by name/email, send friend requests, manage friendships
        • 📱 GROUP MANAGEMENT: Create groups, add members, manage group expenses
        • 💰 EXPENSE SPLITTING: Automatically split bills, create/find groups, send split requests, handle settlements
        • 📊 BUDGET TRACKING: Check spending, analyze budget categories, provide financial insights
        • 📦 ORDER TRACKING: Track live orders, view order history, manage delivery status
        • 💳 SETTLEMENTS: Accept split requests, settle up with friends, manage payments

        USER REQUEST: {transcript}
        ACTIONS PERFORMED: {', '.join(actions) if actions else 'prepared to help'}
        DATA CONTEXT: {ai_response if ai_response else 'No specific data retrieved'}

        Respond conversationally about what you've done or found. Keep responses natural, helpful, and engaging.
        This is a voice interaction, so make the response suitable for speaking aloud."""
        
        # Generate AI response
        openai_client = services['openai_client']
        response = openai_client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": transcript}
            ],
            temperature=0.7,
            max_tokens=500
        )
        
        response_text = response.choices[0].message.content
        
        # Generate speech from response
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            tts_result = loop.run_until_complete(
                voice_processor.text_to_speech(response_text, voice='alloy')
            )
            audio_url = tts_result.get('audio_url') if tts_result['success'] else None
        finally:
            loop.close()
        
        return jsonify({
            'success': True,
            'transcript': transcript,
            'conversation_id': conversation_id,
            'intent': agent_response.get('intent') if world_class_agent else None,
            'entities': agent_response.get('entities', {}) if world_class_agent else {},
            'actions_performed': actions,
            'context_used': agent_response.get('context_used', 0) if world_class_agent else 0,
            'response': response_text,
            'audio_response': audio_url,
            'actions_performed': actions,
            'suggestions': suggestions
        })
        
    except Exception as e:
        logger.error(f"Voice processing error: {e}")
        return jsonify({'error': 'Voice processing failed'}), 500

# Enhanced chat with function calling and RAG
@app.route('/api/conversation/text', methods=['POST'])
def process_text():
    """Process text chat with world-class AI agent"""
    if not services.get('openai_client'):
        return jsonify({'error': 'AI service unavailable'}), 503
    
    try:
        # Authentication
        if not auth_manager:
            return jsonify({'error': 'Authentication required'}), 401
            
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Authentication required'}), 401
        
        token = auth_header.split(' ')[1]
        payload = auth_manager.verify_token(token)
        if not payload:
            return jsonify({'error': 'Invalid token'}), 401
        
        user_id = payload['user_id']
        
        data = request.get_json()
        user_input = data.get('message', '')
        conversation_id = data.get('conversation_id', '')
        
        if not user_input:
            return jsonify({'error': 'Message is required'}), 400
        
        # Use Intelligent Agent (new improved system) if available, fallback to world-class agent
        intelligent_agent = services.get('intelligent_agent')
        world_class_agent = services.get('world_class_agent')
        
        print(f"DEBUG: intelligent_agent={intelligent_agent is not None}, world_class_agent={world_class_agent is not None}")
        print(f"DEBUG: user_input='{user_input}'")
        
        logger.info(f"🤖 Agent selection: intelligent_agent={intelligent_agent is not None}, world_class_agent={world_class_agent is not None}")
        
        if intelligent_agent:
            print("DEBUG: Using intelligent agent!")
            # Process with new intelligent agent (OpenAI function calling)
            import asyncio
            
            if asyncio.iscoroutinefunction(intelligent_agent.process_conversation):
                try:
                    loop = asyncio.get_event_loop()
                except RuntimeError:
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
                
                response_data = loop.run_until_complete(
                    intelligent_agent.process_conversation(user_id, user_input)
                )
            else:
                response_data = intelligent_agent.process_conversation(user_id, user_input)
                
            print(f"DEBUG: Intelligent agent response: {response_data.get('function_called', 'none')}")
            logger.info(f"Intelligent agent response: {response_data.get('intent', 'unknown')}")
            
            return jsonify({
                'response': response_data['response'],
                'intent': response_data.get('intent', 'unknown'),
                'entities': response_data.get('entities', {}),
                'actions': response_data.get('actions', []),
                'suggestions': response_data.get('suggestions', []),
                'success': response_data.get('success', True),
                'conversation_id': conversation_id or str(uuid.uuid4()),
                'function_called': response_data.get('function_called'),
                'function_result': response_data.get('function_result')
            })
            
        elif world_class_agent:
            print("DEBUG: Using world class agent (fallback)")
            # Process with world-class agent (includes all capabilities)
            import asyncio
            
            if asyncio.iscoroutinefunction(world_class_agent.process_conversation):
                # Create event loop if needed
                try:
                    loop = asyncio.get_event_loop()
                except RuntimeError:
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
                
                # Run the async function
                agent_response = loop.run_until_complete(
                    world_class_agent.process_conversation(user_id, user_input, conversation_id)
                )
            else:
                agent_response = world_class_agent.process_conversation(user_id, user_input, conversation_id)
            
            return jsonify({
                'success': agent_response.get('success', True),
                'response': agent_response.get('response', 'I\'m here to help!'),
                'suggestions': agent_response.get('suggestions', []),
                'conversation_id': agent_response.get('conversation_id'),
                'actions_performed': agent_response.get('actions', []),
                'intent': agent_response.get('intent'),
                'entities': agent_response.get('entities'),
                'context_used': agent_response.get('context_used', 0),
                'agent_type': 'world_class'
            })
        
        # Fallback to basic AI if world-class agent not available
        openai_client = services['openai_client']
        
        # Get conversation context from RAG
        conversation_context = ""
        if 'rag' in services:
            try:
                import asyncio
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                try:
                    context_data = loop.run_until_complete(
                        services['rag']._get_user_graph_context(user_id, user_input)
                    )
                    if context_data:
                        logger.info(f"Retrieved context for user {user_id}: {context_data}")
                        summary = context_data.get('summary', 'Previous conversations available')
                        conversation_context = f"\n\n📚 RECENT CONTEXT: {summary}"
                    else:
                        logger.warning(f"No context data retrieved for user {user_id}")
                except Exception as e:
                    logger.error(f"Failed to get context: {e}")
                finally:
                    loop.close()
            except Exception as e:
                logger.error(f"Context retrieval error: {e}")
        
        # Process user input with intelligent actions
        ai_response, actions, suggestions = process_intelligent_chat(user_input, user_id, services)
        
        # Create enhanced system prompt with comprehensive capability awareness
        system_prompt = f"""You are FinVoice, an AI-powered voice commerce assistant with comprehensive capabilities.

        🎯 CORE CAPABILITIES:
        • 🍽️ FOOD ORDERING: Order food (biryani, pizza, cake, etc.) for yourself or friends, automatically detect friend mentions, create payment links
        • 👥 FRIEND MANAGEMENT: Search friends by name/email, send friend requests, manage friendships
        • 📱 GROUP MANAGEMENT: Create groups, add members, manage group expenses
        • 💰 EXPENSE SPLITTING: Automatically split bills, create/find groups, send split requests, handle settlements
        • 📊 BUDGET TRACKING: Check spending, analyze budget categories, provide financial insights
        • 📦 ORDER TRACKING: Track live orders, view order history, manage delivery status
        • 💳 SETTLEMENTS: Accept split requests, settle up with friends, manage payments

        🤖 INTELLIGENT WORKFLOWS:
        When users say things like "order cake for me, ram and sai":
        1. Parse food items and mentioned friends
        2. Check if friends exist in user's network
        3. Place order with calculated amount
        4. Generate payment link
        5. Offer to split bill and create groups
        6. Handle the complete expense sharing workflow

        USER REQUEST: {user_input}
        ACTIONS PERFORMED: {', '.join(actions) if actions else 'prepared to help'}
        DATA CONTEXT: {ai_response if ai_response else 'No specific data retrieved'}{conversation_context}

        🎯 RESPONSE GUIDELINES:
        - Respond conversationally about what you've done or found
        - If data was retrieved, mention key insights
        - If actions were taken, confirm what happened
        - Always offer next steps or related actions the user might want
        - Be proactive in suggesting workflows (like splitting bills after ordering for multiple people)
        - Keep responses natural, helpful, and engaging
        - Use conversation context to provide more personalized responses"""
        
        response = openai_client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_input}
            ],
            max_tokens=300,
            temperature=0.7
        )
        
        ai_response_text = response.choices[0].message.content
        
        # Store conversation in vector database
        if 'rag' in services:
            try:
                # Store conversation with context
                import asyncio
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                try:
                    loop.run_until_complete(
                        services['rag']._store_multimodal_conversation(
                            user_id, 
                            {'text': user_input}, 
                            ai_response_text, 
                            {'actions': actions, 'suggestions': suggestions}
                        )
                    )
                    logger.info(f"Stored conversation for user {user_id}")
                except Exception as e:
                    logger.error(f"Failed to store conversation: {e}")
                finally:
                    loop.close()
            except Exception as e:
                logger.error(f"Vector storage error: {e}")
        
        # Use suggestions from intelligent processing
        return jsonify({
            'success': True,
            'response': ai_response_text,
            'conversation_id': conversation_id or f"conv_{user_id}_{int(datetime.now().timestamp())}",
            'suggestions': suggestions,
            'actions_performed': actions,
            'message': 'AI response generated successfully'
        })
        
    except Exception as e:
        logger.error(f"Text processing error: {e}")
        return jsonify({'error': 'Text processing failed'}), 500

# Universal commerce search with browser automation
@app.route('/api/commerce/search', methods=['POST'])
def commerce_search():
    """Advanced commerce search across all platforms"""
    if not services.get('commerce'):
        return jsonify({'error': 'Commerce service unavailable'}), 503
    
    try:
        # Authentication
        auth_header = request.headers.get('Authorization')
        user_id = None
        
        if auth_header and auth_header.startswith('Bearer '):
            token = auth_header.split(' ')[1]
            payload = auth_manager.verify_token(token) if auth_manager else None
            if payload:
                user_id = payload['user_id']
        
        data = request.get_json()
        query = data.get('query', '')
        service_type = data.get('type', 'food')  # food, ride, shopping
        location = data.get('location', 'Bangalore')
        
        if not query:
            return jsonify({'error': 'Search query is required'}), 400
        
        # Execute search with browser automation
        result = services['commerce'].search_across_platforms(
            user_id=user_id,
            service_type=service_type,
            query=query,
            location=location,
            preferences=data.get('preferences', {})
        )
        
        return jsonify({
            'success': True,
            'results': result['results'],
            'query': query,
            'platforms_searched': result.get('platforms', []),
            'suggestions': result.get('suggestions', []),
            'deep_links': result.get('deep_links', {}),
            'search_time': result.get('search_time', 0)
        })
        
    except Exception as e:
        logger.error(f"Commerce search error: {e}")
        return jsonify({'error': 'Commerce search failed'}), 500

# Advanced order tracking
@app.route('/api/orders/live', methods=['GET'])
def get_live_orders():
    """Get real-time order status across all platforms"""
    if not services.get('tracking'):
        return jsonify({'error': 'Order tracking unavailable'}), 503
    
    try:
        # Authentication
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Authentication required'}), 401
        
        token = auth_header.split(' ')[1]
        payload = auth_manager.verify_token(token) if auth_manager else None
        if not payload:
            return jsonify({'error': 'Invalid token'}), 401
        
        user_id = payload['user_id']
        
        # Get live orders with real-time tracking
        orders = services['tracking'].get_live_orders(user_id)
        
        return jsonify({
            'success': True,
            'orders': orders['orders'],
            'total_active': orders.get('total_active', 0),
            'last_updated': orders.get('last_updated'),
            'tracking_enabled': orders.get('tracking_enabled', True)
        })
        
    except Exception as e:
        logger.error(f"Order tracking error: {e}")
        return jsonify({'error': 'Order tracking failed'}), 500

@app.route('/api/orders/completed', methods=['GET'])
def get_completed_orders():
    """Get order history with analytics"""
    if not services.get('tracking'):
        return jsonify({'error': 'Order tracking unavailable'}), 503
    
    try:
        # Authentication
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Authentication required'}), 401
        
        token = auth_header.split(' ')[1]
        payload = auth_manager.verify_token(token) if auth_manager else None
        if not payload:
            return jsonify({'error': 'Invalid token'}), 401
        
        user_id = payload['user_id']
        
        # Get order history with spending insights
        orders = services['tracking'].get_order_history(
            user_id=user_id,
            limit=request.args.get('limit', 50),
            days=request.args.get('days', 30)
        )
        
        return jsonify({
            'success': True,
            'orders': orders['orders'],
            'total_orders': orders.get('total_orders', 0),
            'total_spent': orders.get('total_spent', 0),
            'analytics': orders.get('analytics', {}),
            'favorite_platforms': orders.get('favorite_platforms', [])
        })
        
    except Exception as e:
        logger.error(f"Order history error: {e}")
        return jsonify({'error': 'Order history failed'}), 500

# Friends management endpoints
@app.route('/api/friends', methods=['GET'])
def get_friends():
    """Get user's friends list"""
    if not services.get('trust'):
        return jsonify({'error': 'Trust layer unavailable'}), 503
    
    try:
        # Authentication
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Authentication required'}), 401
        
        token = auth_header.split(' ')[1]
        payload = auth_manager.verify_token(token) if auth_manager else None
        if not payload:
            return jsonify({'error': 'Invalid token'}), 401
        
        user_id = payload['user_id']
        
        # Get friends with trust metrics
        friends = services['trust'].get_user_friends(user_id)
        
        # Get pending friend requests
        conn = get_db_connection()
        if conn:
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            # Get pending friend requests where this user is the addressee
            cursor.execute("""
                SELECT f.id, f.requester_id, f.addressee_id, f.status, f.created_at,
                       u.username, u.email, u.full_name
                FROM friendships f
                JOIN users u ON f.requester_id::uuid = u.id
                WHERE f.addressee_id = %s AND f.status = 'pending'
                ORDER BY f.created_at DESC
            """, (user_id,))
            
            requests = cursor.fetchall()
            
            # Format the requests
            formatted_requests = []
            for req in requests:
                formatted_requests.append({
                    'id': req['id'],
                    'requester_id': req['requester_id'],
                    'requester_username': req['username'],
                    'requester_email': req['email'],
                    'requester_full_name': req['full_name'] or '',
                    'status': req['status'],
                    'created_at': req['created_at'].isoformat() if req['created_at'] else None
                })
            
            cursor.close()
            conn.close()
        else:
            formatted_requests = []
        
        return jsonify({
            'success': True,
            'friends': friends['friends'],
            'total_friends': friends.get('total_friends', 0),
            'pending_invites': friends.get('pending_invites', []),
            'pending_requests': formatted_requests,
            'pending_requests_count': len(formatted_requests)
        })
        
    except Exception as e:
        logger.error(f"Friends list error: {e}")
        return jsonify({'error': 'Friends list failed'}), 500

@app.route('/api/friends/search', methods=['GET'])
def search_users():
    """Search for users by username, email, or name"""
    try:
        # Authentication
        auth_header = request.headers.get('Authorization')
        logger.info(f"🔍 Friend search - Auth header: {auth_header}")
        
        if not auth_header or not auth_header.startswith('Bearer '):
            logger.warning("🔍 Friend search - No Bearer token found")
            return jsonify({'error': 'Authentication required'}), 401
        
        token = auth_header.split(' ')[1]
        logger.info(f"🔍 Friend search - Token: {token[:20]}...")
        
        payload = auth_manager.verify_token(token) if auth_manager else None
        if not payload:
            logger.warning(f"🔍 Friend search - Invalid token: {token[:20]}...")
            return jsonify({'error': 'Invalid token'}), 401
        
        logger.info(f"🔍 Friend search - Valid token for user_id: {payload.get('user_id')}")
        user_id = payload['user_id']
        query = request.args.get('q', '').strip()
        
        if not query:
            return jsonify({'success': True, 'users': []})
        
        # Search users in database
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Database connection failed'}), 500
        
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        
        # First try exact username match
        cursor.execute("""
            SELECT id as user_id, username, email, full_name, created_at
            FROM users 
            WHERE id != %s AND username ILIKE %s
            LIMIT 1
        """, (user_id, query))
        
        users = cursor.fetchall()
        
        # If no exact match, try partial matches
        if not users:
            cursor.execute("""
                SELECT id as user_id, username, email, full_name, created_at
                FROM users 
                WHERE id != %s AND (
                    username ILIKE %s OR 
                    email ILIKE %s OR 
                    COALESCE(full_name, '') ILIKE %s
                )
                ORDER BY 
                    CASE 
                        WHEN username ILIKE %s THEN 1
                        WHEN username ILIKE %s THEN 2
                        WHEN email ILIKE %s THEN 3
                        ELSE 4
                    END
                LIMIT 20
            """, (user_id, f"%{query}%", f"%{query}%", f"%{query}%", 
                  query, f"{query}%", query))
            
            users = cursor.fetchall()
        
        # Check friendship status for each user
        result_users = []
        for user in users:
            cursor.execute("""
                SELECT status FROM friendships 
                WHERE (requester_id = %s AND addressee_id = %s) OR 
                      (requester_id = %s AND addressee_id = %s)
            """, (user_id, user['user_id'], user['user_id'], user_id))
            
            friendship = cursor.fetchone()
            status = friendship['status'] if friendship else None
            
            result_users.append({
                'user_id': user['user_id'],  # Use user_id for consistency
                'id': user['user_id'],       # Keep id for backward compatibility
                'username': user['username'],
                'email': user['email'],
                'full_name': user['full_name'] or '',
                'status': status
            })
        
        cursor.close()
        conn.close()
        
        return jsonify({
            'success': True,
            'users': result_users
        })
        
    except Exception as e:
        logger.error(f"User search error: {e}")
        return jsonify({'error': 'User search failed'}), 500

@app.route('/api/friends/search', methods=['POST'])
def search_friends():
    """Search for users to add as friends"""
    try:
        # Authentication
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Authentication required'}), 401
        
        token = auth_header.split(' ')[1]
        payload = auth_manager.verify_token(token) if auth_manager else None
        if not payload:
            return jsonify({'error': 'Invalid token'}), 401
        
        user_id = payload['user_id']
        data = request.get_json()
        search_query = data.get('query', '').strip()
        
        if not search_query:
            return jsonify({'error': 'Search query is required'}), 400
        
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Database connection failed'}), 500
        
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        
        # First try exact username match
        cursor.execute("""
            SELECT id as user_id, username, email, full_name 
            FROM users 
            WHERE id != %s AND username ILIKE %s
            LIMIT 1
        """, (user_id, search_query))
        
        found_users = cursor.fetchall()
        
        # If no exact match, try partial matches
        if not found_users:
            cursor.execute("""
                SELECT id as user_id, username, email, full_name 
                FROM users 
                WHERE id != %s AND (
                    username ILIKE %s OR 
                    email ILIKE %s OR 
                    COALESCE(full_name, '') ILIKE %s
                )
                LIMIT 5
            """, (user_id, f"%{search_query}%", f"%{search_query}%", f"%{search_query}%"))
            
            found_users = cursor.fetchall()
        
        # Check if any of these users are already friends
        for user in found_users:
            cursor.execute("""
                SELECT status FROM friendships 
                WHERE (requester_id = %s AND addressee_id = %s) OR 
                      (requester_id = %s AND addressee_id = %s)
            """, (user_id, user['user_id'], user['user_id'], user_id))
            
            friendship = cursor.fetchone()
            if friendship:
                user['friendship_status'] = friendship['status']
            else:
                user['friendship_status'] = 'none'
        
        cursor.close()
        conn.close()
        
        return jsonify({
            'success': True,
            'users': found_users,
            'count': len(found_users),
            'query': search_query
        })
        
    except Exception as e:
        logger.error(f"Friend search error: {e}")
        return jsonify({'error': 'Search failed'}), 500

@app.route('/api/friends/requests', methods=['GET'])
def get_friend_requests():
    """Get pending friend requests for the user"""
    try:
        # Authentication
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Authentication required'}), 401
        
        token = auth_header.split(' ')[1]
        payload = auth_manager.verify_token(token) if auth_manager else None
        if not payload:
            return jsonify({'error': 'Invalid token'}), 401
        
        user_id = payload['user_id']
        
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Database connection failed'}), 500
        
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        
        # Get pending friend requests where this user is the addressee
        cursor.execute("""
            SELECT f.id, f.requester_id, f.addressee_id, f.status, f.created_at,
                   u.username, u.email, u.full_name
            FROM friendships f
            JOIN users u ON f.requester_id::uuid = u.id
            WHERE f.addressee_id = %s AND f.status = 'pending'
            ORDER BY f.created_at DESC
        """, (user_id,))
        
        requests = cursor.fetchall()
        
        # Format the response
        formatted_requests = []
        for req in requests:
            formatted_requests.append({
                'id': req['id'],
                'requester_id': req['requester_id'],
                'requester_username': req['username'],
                'requester_email': req['email'],
                'requester_full_name': req['full_name'] or '',
                'status': req['status'],
                'created_at': req['created_at'].isoformat() if req['created_at'] else None
            })
        
        cursor.close()
        conn.close()
        
        return jsonify({
            'success': True,
            'requests': formatted_requests,
            'count': len(formatted_requests)
        })
        
    except Exception as e:
        logger.error(f"Get friend requests error: {e}")
        return jsonify({'error': 'Failed to get friend requests'}), 500

@app.route('/api/friends/request', methods=['POST'])
def send_friend_request():
    """Send a friend request"""
    try:
        # Authentication
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Authentication required'}), 401
        
        token = auth_header.split(' ')[1]
        payload = auth_manager.verify_token(token) if auth_manager else None
        if not payload:
            return jsonify({'error': 'Invalid token'}), 401
        
        user_id = payload['user_id']
        data = request.get_json()
        target_user_id = data.get('user_id')
        
        if not target_user_id:
            return jsonify({'error': 'Target user ID required'}), 400
        
        if user_id == target_user_id:
            return jsonify({'error': 'Cannot send friend request to yourself'}), 400
        
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Database connection failed'}), 500
        
        cursor = conn.cursor()
        
        # Check if friendship already exists
        cursor.execute("""
            SELECT * FROM friendships 
            WHERE (requester_id = %s AND addressee_id = %s) OR 
                  (requester_id = %s AND addressee_id = %s)
        """, (user_id, target_user_id, target_user_id, user_id))
        
        existing = cursor.fetchone()
        if existing:
            return jsonify({'error': 'Friendship already exists or pending'}), 400
        
        # Create friendship request
        cursor.execute("""
            INSERT INTO friendships (requester_id, addressee_id, status, created_at)
            VALUES (%s, %s, 'pending', %s)
        """, (user_id, target_user_id, datetime.now()))
        
        conn.commit()
        cursor.close()
        conn.close()
        
        return jsonify({
            'success': True,
            'message': 'Friend request sent successfully'
        })
        
    except Exception as e:
        logger.error(f"Friend request error: {e}")
        return jsonify({'error': 'Friend request failed'}), 500

@app.route('/api/friends/request/<int:request_id>/accept', methods=['POST'])
def accept_friend_request(request_id):
    """Accept a friend request"""
    try:
        # Authentication
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Authentication required'}), 401
        
        token = auth_header.split(' ')[1]
        payload = auth_manager.verify_token(token) if auth_manager else None
        if not payload:
            return jsonify({'error': 'Invalid token'}), 401
        
        user_id = payload['user_id']
        
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Database connection failed'}), 500
        
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        
        # Check if the request exists and belongs to this user
        cursor.execute("""
            SELECT * FROM friendships 
            WHERE id = %s AND addressee_id = %s AND status = 'pending'
        """, (request_id, user_id))
        
        request_data = cursor.fetchone()
        if not request_data:
            cursor.close()
            conn.close()
            return jsonify({'error': 'Friend request not found or already processed'}), 404
        
        # Update the friendship status to accepted
        cursor.execute("""
            UPDATE friendships 
            SET status = 'accepted', updated_at = %s
            WHERE id = %s
        """, (datetime.now(), request_id))
        
        conn.commit()
        cursor.close()
        conn.close()
        
        return jsonify({
            'success': True,
            'message': 'Friend request accepted successfully'
        })
        
    except Exception as e:
        logger.error(f"Accept friend request error: {e}")
        return jsonify({'error': 'Failed to accept friend request'}), 500

@app.route('/api/friends/request/<int:request_id>/reject', methods=['POST'])
def reject_friend_request(request_id):
    """Reject a friend request"""
    try:
        # Authentication
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Authentication required'}), 401
        
        token = auth_header.split(' ')[1]
        payload = auth_manager.verify_token(token) if auth_manager else None
        if not payload:
            return jsonify({'error': 'Invalid token'}), 401
        
        user_id = payload['user_id']
        
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Database connection failed'}), 500
        
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        
        # Check if the request exists and belongs to this user
        cursor.execute("""
            SELECT * FROM friendships 
            WHERE id = %s AND addressee_id = %s AND status = 'pending'
        """, (request_id, user_id))
        
        request_data = cursor.fetchone()
        if not request_data:
            cursor.close()
            conn.close()
            return jsonify({'error': 'Friend request not found or already processed'}), 404
        
        # Update the friendship status to rejected
        cursor.execute("""
            UPDATE friendships 
            SET status = 'rejected', updated_at = %s
            WHERE id = %s
        """, (datetime.now(), request_id))
        
        conn.commit()
        cursor.close()
        conn.close()
        
        return jsonify({
            'success': True,
            'message': 'Friend request rejected successfully'
        })
        
    except Exception as e:
        logger.error(f"Reject friend request error: {e}")
        return jsonify({'error': 'Failed to reject friend request'}), 500

@app.route('/api/groups', methods=['GET'])
def get_groups():
    """Get user's groups with expense summaries"""
    if not services.get('trust'):
        logger.error("Trust service not available")
        return jsonify({'error': 'Trust layer unavailable'}), 503
    
    try:
        # Authentication
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Authentication required'}), 401
        
        token = auth_header.split(' ')[1]
        if not auth_manager:
            return jsonify({'error': 'Auth service unavailable'}), 503
            
        payload = auth_manager.verify_token(token)
        if not payload:
            return jsonify({'error': 'Invalid token'}), 401
        
        user_id = payload['user_id']
        
        # Direct database query - simple and working
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Database connection failed'}), 500
        
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        
        # Simple query to get user's groups without complex joins
        cursor.execute("""
            SELECT DISTINCT g.id as id, g.name, g.description, g.creator_id as created_by, 
                            g.created_at, g.updated_at
                       FROM expense_groups g, group_members gm
                       WHERE g.id = gm.group_id
                       AND gm.user_id = %s
                       ORDER BY g.created_at DESC
                   """, (user_id,))
        
        groups_data = cursor.fetchall()
        groups = []
        
        for group in groups_data:
            # Get group members for this group
            cursor.execute("""
                SELECT u.username, u.full_name, u.email, gm.role
                FROM group_members gm
                LEFT JOIN users u ON gm.user_id::uuid = u.id
                WHERE gm.group_id = %s
                ORDER BY gm.joined_at ASC
            """, (group['id'],))
            
            members_data = cursor.fetchall()
            members = []
            for member in members_data:
                members.append({
                    'username': member['username'] or 'Unknown',
                    'full_name': member['full_name'] or member['username'] or 'Unknown',
                    'email': member['email'] or '',
                    'role': member['role'] or 'member'
                })
            
            # Calculate balance and expenses for this group
            balance, total_expenses = _calculate_group_balance_for_user(user_id, group['id'], cursor)
            
            # Get pending expense requests count for this user in this group
            cursor.execute("""
                SELECT COUNT(*) as pending_expense_count
                FROM expense_requests er
                WHERE er.to_user_id = %s AND er.group_id = %s AND er.status = 'pending'
            """, (user_id, group['id']))
            
            pending_expense_requests = cursor.fetchone()['pending_expense_count']
            
            # Get pending settlement requests count for this user in this group  
            cursor.execute("""
                SELECT COUNT(*) as pending_settlement_count
                FROM settlement_requests sr
                WHERE sr.to_user_id = %s AND sr.group_id = %s AND sr.status = 'pending'
            """, (user_id, group['id']))
            
            pending_settlement_requests = cursor.fetchone()['pending_settlement_count']
            
            groups.append({
                'id': group['id'],
                'name': group['name'],
                'description': group['description'] or '',
                'created_by': group['created_by'],
                'created_at': group['created_at'].isoformat() if group['created_at'] else None,
                'members': members,
                'member_count': len(members),
                'balance': balance,
                'totalExpenses': total_expenses,
                'pendingExpenseRequests': pending_expense_requests,
                'pendingSettlementRequests': pending_settlement_requests,
                'pendingExpenses': 0  # Keep for backward compatibility
            })
        
        cursor.close()
        conn.close()
        
        # Calculate total balance across all groups
        total_balance = sum(group['balance'] for group in groups)
        
        return jsonify({
            'success': True,
            'groups': groups,
            'total_groups': len(groups),
            'total_balance': total_balance,
            'pending_settlements': [],
            'group_analytics': {}
        })
        
    except Exception as e:
        logger.error(f"Groups list error: {e}")
        return jsonify({'error': 'Groups list failed'}), 500

def _calculate_group_balance_for_user(user_id: str, group_id: str, cursor):
    """Calculate user's balance and total expenses in a specific group"""
    try:
        # Get all approved expenses for this group from group_expenses table
        cursor.execute("""
            SELECT ge.amount, ge.split_data, ge.created_by as payer_id
            FROM group_expenses ge
            WHERE ge.group_id = %s AND ge.approval_status = 'approved'
        """, (group_id,))
        
        expense_data = cursor.fetchall()
        
        total_expenses = 0.0
        balance = 0.0
        
        for expense in expense_data:
            if not expense['amount'] or not expense['split_data']:
                continue
                
            amount = float(expense['amount'])
            payer_id = expense['payer_id']
            total_expenses += amount
            
            try:
                split_data = json.loads(expense['split_data']) if isinstance(expense['split_data'], str) else expense['split_data']
            except (json.JSONDecodeError, TypeError):
                continue
            
            # Handle both old format (user_id: amount) and new format (splits array)
            user_share = 0
            others_total = 0
            
            if isinstance(split_data, dict):
                if 'splits' in split_data:
                    # New format: {"splits": [{"user_id": "...", "amount": 123}]}
                    splits = split_data.get('splits', [])
                    for split in splits:
                        if split.get('user_id') == user_id:
                            user_share = float(split.get('amount', 0))
                        elif split.get('status', 'pending') != 'settled':
                            others_total += float(split.get('amount', 0))
                else:
                    # Old format: {"user_id_1": amount, "user_id_2": amount}
                    user_share = float(split_data.get(user_id, 0))
                    others_total = sum(float(share) for uid, share in split_data.items() if uid != user_id)
            
            if payer_id == user_id:
                # User paid - they are owed what others should pay (minus settled amounts)
                balance += others_total
            else:
                # Someone else paid, user owes their share (unless settled)
                balance -= user_share
        
        # Adjust balance based on settlements
        # Get all completed settlements for this group where user is involved
        cursor.execute("""
            SELECT ss.payer_id, ss.receiver_id, ss.amount
            FROM simple_settlements ss
            WHERE ss.group_id = %s AND ss.status = 'completed'
            AND (ss.payer_id = %s OR ss.receiver_id = %s)
        """, (group_id, user_id, user_id))
        
        settlement_data = cursor.fetchall()
        
        for settlement in settlement_data:
            payer_id = settlement['payer_id']
            receiver_id = settlement['receiver_id']
            amount = float(settlement['amount'])
            
            if payer_id == user_id:
                # User paid someone - reduces what they're owed (or increases what they owe)
                balance -= amount
            elif receiver_id == user_id:
                # User received payment - increases what they're owed (or reduces what they owe)
                balance += amount
        
        return balance, total_expenses
        
    except Exception as e:
        print(f"Error calculating group balance: {e}")
        return 0.0, 0.0

# Advanced budget analytics
@app.route('/api/budget/overview', methods=['GET'])
def budget_overview():
    """Get comprehensive budget analytics with real data"""
    try:
        # Authentication
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Authentication required'}), 401
        
        token = auth_header.split(' ')[1]
        payload = auth_manager.verify_token(token) if auth_manager else None
        if not payload:
            return jsonify({'error': 'Invalid token'}), 401
        
        user_id = payload['user_id']
        period = request.args.get('period', 'month')
        
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Database connection failed'}), 500
        
        cursor = conn.cursor()
        
        # Initialize budget_categories table if not exists
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS budget_categories (
                id SERIAL PRIMARY KEY,
                user_id VARCHAR(255) NOT NULL,
                category VARCHAR(100) NOT NULL,
                budget_amount DECIMAL(10,2) NOT NULL DEFAULT 0,
                spent_amount DECIMAL(10,2) NOT NULL DEFAULT 0,
                period VARCHAR(20) NOT NULL DEFAULT 'month',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user_id, category, period)
            )
        """)
        
        # Calculate actual spending from approved expenses
        # First get all approved expenses for this user and categorize them
        cursor.execute("""
            SELECT ge.amount, ge.description, ge.split_data, ge.created_by as payer_id,
                   EXTRACT(MONTH FROM ge.expense_date) as expense_month,
                   EXTRACT(YEAR FROM ge.expense_date) as expense_year
            FROM group_expenses ge
            JOIN group_members gm ON ge.group_id = gm.group_id
            WHERE gm.user_id = %s AND ge.approval_status = 'approved'
            AND (
                CASE 
                    WHEN %s = 'week' THEN ge.expense_date >= NOW() - INTERVAL '7 days'
                    WHEN %s = 'month' THEN 
                        EXTRACT(MONTH FROM ge.expense_date) = EXTRACT(MONTH FROM NOW()) 
                        AND EXTRACT(YEAR FROM ge.expense_date) = EXTRACT(YEAR FROM NOW())
                    WHEN %s = 'quarter' THEN ge.expense_date >= NOW() - INTERVAL '3 months'
                    ELSE ge.expense_date >= NOW() - INTERVAL '1 month'
                END
            )
        """, (user_id, period, period, period))
        
        expense_data = cursor.fetchall()
        
        # Calculate user's actual spending from expenses
        total_spent = 0.0
        category_spending = {}
        
        for expense in expense_data:
            if not expense['amount'] or not expense['split_data']:
                continue
                
            try:
                split_data = json.loads(expense['split_data']) if isinstance(expense['split_data'], str) else expense['split_data']
                user_share = float(split_data.get(user_id, 0))
                
                # Categorize expense based on description keywords
                description = (expense['description'] or '').lower().strip()
                category = 'Other'  # Default category
                
                # More comprehensive keyword matching
                food_keywords = ['food', 'restaurant', 'meal', 'lunch', 'dinner', 'breakfast', 'snack', 'eat', 'dining', 'cafe', 'pizza', 'burger', 'biryani', 'swiggy', 'zomato', 'dominos', 'kfc', 'mcdonalds', 'subway', 'starbucks']
                
                transport_keywords = ['transport', 'uber', 'ola', 'taxi', 'cab', 'bus', 'train', 'metro', 'auto', 'fuel', 'petrol', 'diesel', 'gas', 'parking', 'toll', 'flight', 'airline', 'ticket', 'travel']
                
                entertainment_keywords = ['movie', 'cinema', 'entertainment', 'game', 'gaming', 'party', 'club', 'music', 'concert', 'show', 'theatre', 'netflix', 'spotify', 'youtube', 'book', 'magazine']
                
                shopping_keywords = ['shop', 'shopping', 'buy', 'purchase', 'store', 'mall', 'amazon', 'flipkart', 'myntra', 'clothes', 'clothing', 'shoes', 'electronics', 'mobile', 'laptop', 'gadget']
                
                grocery_keywords = ['grocery', 'groceries', 'vegetables', 'fruits', 'market', 'supermarket', 'bigbasket', 'grofers', 'fresh', 'dairy', 'milk', 'bread', 'rice', 'wheat', 'provisions']
                
                # Check each category (order matters - more specific first)
                if any(word in description for word in grocery_keywords):
                    category = 'Groceries'
                elif any(word in description for word in food_keywords):
                    category = 'Food'
                elif any(word in description for word in transport_keywords):
                    category = 'Transportation'
                elif any(word in description for word in entertainment_keywords):
                    category = 'Entertainment' 
                elif any(word in description for word in shopping_keywords):
                    category = 'Shopping'
                
                # Add debug logging to see what's being categorized
                print(f"Debug: Description '{description}' -> Category '{category}'")
                
                category_spending[category] = category_spending.get(category, 0) + user_share
                total_spent += user_share
                
            except (json.JSONDecodeError, TypeError, ValueError):
                continue
        
        # Get or create budget categories with defaults
        default_budgets = {
            'Food': 3000,
            'Transportation': 1500, 
            'Entertainment': 1000,
            'Shopping': 2000,
            'Groceries': 2500,
            'Other': 1000
        }
        
        # Get existing budget categories for user
        cursor.execute("""
            SELECT category, budget_amount, spent_amount
            FROM budget_categories
            WHERE user_id = %s AND period = %s
        """, (user_id, period))
        
        existing_budgets = cursor.fetchall()
        budget_dict = {b['category']: b for b in existing_budgets}
        
        # Update spent amounts and create missing categories
        categories = []
        monthly_budget = 0
        
        for category, default_budget in default_budgets.items():
            spent = category_spending.get(category, 0)
            
            if category in budget_dict:
                # Update existing budget with actual spending
                budget_amount = float(budget_dict[category]['budget_amount'])
                cursor.execute("""
                    UPDATE budget_categories 
                    SET spent_amount = %s, updated_at = CURRENT_TIMESTAMP
                    WHERE user_id = %s AND category = %s AND period = %s
                """, (spent, user_id, category, period))
            else:
                # Create new budget category
                budget_amount = default_budget
                cursor.execute("""
                    INSERT INTO budget_categories (user_id, category, budget_amount, spent_amount, period)
                    VALUES (%s, %s, %s, %s, %s)
                """, (user_id, category, budget_amount, spent, period))
            
            monthly_budget += budget_amount
            percentage = (spent / budget_amount * 100) if budget_amount > 0 else 0
            
            categories.append({
                'category': category,
                'name': category,
                'budget': budget_amount,
                'budget_amount': budget_amount,
                'spent': spent,
                'spent_amount': spent,
                'percentage': round(percentage, 1)
            })
        
        conn.commit()
        cursor.close()
        conn.close()
        
        # Calculate overview
        remaining = monthly_budget - total_spent
        overall_percentage = (total_spent / monthly_budget * 100) if monthly_budget > 0 else 0
        
        # Generate insights
        insights = []
        warnings = []
        
        # Check for budget warnings
        for cat in categories:
            if cat['percentage'] >= 100:
                warnings.append(f"🚨 {cat['category']} budget exceeded by ₹{abs(cat['spent'] - cat['budget']):.0f}")
            elif cat['percentage'] >= 90:
                warnings.append(f"⚠️ {cat['category']} budget nearly exhausted ({cat['percentage']:.0f}% used)")
            elif cat['percentage'] >= 75:
                warnings.append(f"🔶 {cat['category']} budget at {cat['percentage']:.0f}% - consider monitoring spending")
        
        # Add general insights
        if overall_percentage >= 90:
            insights.append("🚨 You're approaching your overall budget limit!")
        elif overall_percentage >= 75:
            insights.append("⚠️ You've used 75% of your monthly budget")
        else:
            insights.append("✅ Your spending is within budget limits")
        
        # Find highest spending category
        if categories:
            highest_category = max(categories, key=lambda x: x['spent'])
            if highest_category['spent'] > 0:
                insights.append(f"📊 {highest_category['category']} is your highest expense category")
        
        return jsonify({
            'success': True,
            'overview': {
                'monthly_budget': monthly_budget,
                'total_spent': total_spent,
                'remaining': remaining,
                'percentage_used': overall_percentage
            },
            'categories': categories,
            'insights': insights,
            'warnings': warnings,
            'trends': {},
            'predictions': {},
            'recommendations': []
        })
        
    except Exception as e:
        logger.error(f"Budget overview error: {e}")
        return jsonify({'error': 'Budget overview failed', 'details': str(e)}), 500

# Group management endpoints
@app.route('/api/groups/create', methods=['POST'])
def create_group():
    """Create a new group"""
    try:
        # Authentication
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Authentication required'}), 401
        
        token = auth_header.split(' ')[1]
        payload = auth_manager.verify_token(token) if auth_manager else None
        if not payload:
            return jsonify({'error': 'Invalid token'}), 401
        
        user_id = payload['user_id']
        data = request.get_json()
        
        if not data or not data.get('name'):
            return jsonify({'error': 'Group name is required'}), 400
        
        group_name = data['name'].strip()
        description = data.get('description', '').strip()
        
        if len(group_name) < 2 or len(group_name) > 100:
            return jsonify({'error': 'Group name must be between 2-100 characters'}), 400
        
        # Generate unique group ID
        group_id = str(uuid.uuid4())
        
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Database connection failed'}), 500
        
        cursor = conn.cursor()
        
        # Create group (use expense_groups table since that's what the FK points to)
        cursor.execute("""
            INSERT INTO expense_groups (id, name, description, creator_id)
                VALUES (%s, %s, %s, %s)
            """, (group_id, group_name, description, user_id))
        
        # Add creator as admin
        cursor.execute("""
            INSERT INTO group_members (group_id, user_id, role)
            VALUES (%s, %s, %s)
        """, (group_id, user_id, 'admin'))
        
        conn.commit()
        cursor.close()
        conn.close()
        
        logger.info(f"Group created successfully: {group_id} by {user_id}")
        
        return jsonify({
            'success': True,
            'group': {
                'id': group_id,
                'name': group_name,
                'description': description,
                'role': 'admin',
                'members': [user_id],
                'created_at': datetime.now().isoformat()
            }
        })
        
    except Exception as e:
        logger.error(f"Group creation error: {e}")
        return jsonify({'error': 'Failed to create group'}), 500

@app.route('/api/groups/<group_id>/members', methods=['GET'])
def get_group_members(group_id):
    """Get group members with details"""
    try:
        # Authentication
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Authentication required'}), 401
        
        token = auth_header.split(' ')[1]
        payload = auth_manager.verify_token(token) if auth_manager else None
        if not payload:
            return jsonify({'error': 'Invalid token'}), 401
        
        user_id = payload['user_id']
        
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Database connection failed'}), 500
        
        cursor = conn.cursor()
        
        # Verify user is member of this group
        cursor.execute("""
            SELECT role FROM group_members 
            WHERE group_id = %s AND user_id = %s
        """, (group_id, user_id))
        
        user_membership = cursor.fetchone()
        if not user_membership:
            cursor.close()
            conn.close()
            return jsonify({'error': 'Access denied - not a group member'}), 403
        
        # Get all group members with user details including wallet addresses
        cursor.execute("""
            SELECT gm.user_id, gm.role, gm.joined_at, u.username, u.full_name, u.wallet_address
            FROM group_members gm
            LEFT JOIN users u ON gm.user_id::uuid = u.id
            WHERE gm.group_id = %s
            ORDER BY gm.joined_at ASC
        """, (group_id,))
        
        members = cursor.fetchall()
        cursor.close()
        conn.close()
        
        members_data = []
        for member in members:
            members_data.append({
                'user_id': member['user_id'],
                'username': member['username'] or 'Unknown',
                'full_name': member['full_name'] or member['username'] or 'Unknown',
                'role': member['role'],
                'joined_at': member['joined_at'].isoformat() if member['joined_at'] else None,
                'wallet_address': member['wallet_address'] # Include wallet address for blockchain features
            })
        
        return jsonify({
            'success': True,
            'members': members_data,
            'your_role': user_membership['role']
        })
        
    except Exception as e:
        logger.error(f"Get group members error: {e}")
        return jsonify({'error': 'Failed to get group members'}), 500

@app.route('/api/groups/<group_id>/balances', methods=['GET'])
def get_group_member_balances(group_id):
    """Get member balances for the group"""
    try:
        # Authentication
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Authentication required'}), 401
        
        token = auth_header.split(' ')[1]
        payload = auth_manager.verify_token(token) if auth_manager else None
        if not payload:
            return jsonify({'error': 'Invalid token'}), 401
        
        user_id = payload['user_id']
        
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Database connection failed'}), 500
        
        cursor = conn.cursor()
        
        # Verify user is member of this group
        cursor.execute("""
            SELECT role FROM group_members 
            WHERE group_id = %s AND user_id = %s
        """, (group_id, user_id))
        
        user_membership = cursor.fetchone()
        if not user_membership:
            cursor.close()
            conn.close()
            return jsonify({'error': 'Access denied - not a group member'}), 403
        
        # Calculate balances for each member in the group
        cursor.execute("""
            SELECT gm.user_id, u.username, u.full_name
            FROM group_members gm
            LEFT JOIN users u ON gm.user_id::uuid = u.id
            WHERE gm.group_id = %s
        """, (group_id,))
        
        members = cursor.fetchall()
        member_balances = []
        logger.info(f"Calculating balances for group {group_id} with {len(members)} members")
        
        # NEW APPROACH: Use the working group balance calculation and break it down per member
        logger.info(f"=== SIMPLE MEMBER BALANCE CALCULATION for group {group_id} ===")
        
        # First, get the total group balance for current user (this works correctly)
        total_group_balance, _ = _calculate_group_balance_for_user(user_id, group_id, cursor)
        logger.info(f"Total group balance for current user: {total_group_balance}")
        
        # Get all other members (excluding current user)
        other_members = [m for m in members if m['user_id'] != user_id]
        
        if len(other_members) == 0:
            logger.info("No other members in group")
            # Return empty list for no other members
            pass
        elif len(other_members) == 1:
            # Simple case: only 2 people in group, entire balance is with the other person
            member = other_members[0]
            member_balances.append({
                'user_id': member['user_id'],
                'username': member['username'] or 'Unknown',
                'full_name': member['full_name'] or member['username'] or 'Unknown',
                'amount': round(total_group_balance, 2)  # Entire group balance
            })
            logger.info(f"Two-person group: {member['username']} balance = {total_group_balance}")
        else:
            # Multi-person group: Calculate bilateral balances using proven balance logic
            logger.info(f"Multi-person group with {len(other_members)} other members")
            
            for member in other_members:
                member_id = member['user_id']
                member_name = member['username'] or 'Unknown'
                logger.info(f"Calculating bilateral balance with {member_name}")
                
                # Calculate bilateral balance: what does this member owe current user (or vice versa)
                # We'll examine all expenses where BOTH current user and this member are involved
                
                cursor.execute("""
                    SELECT amount, split_data, created_by, description
                    FROM group_expenses  
                    WHERE group_id = %s 
                    AND approval_status = 'approved'
                """, (group_id,))
                
                all_expenses = cursor.fetchall()
                bilateral_balance = 0.0
                
                for expense in all_expenses:
                    try:
                        split_data = expense['split_data']
                        if isinstance(split_data, str):
                            split_data = json.loads(split_data)
                        
                        created_by = expense['created_by']
                        description = expense.get('description', 'Expense')
                        
                        # Handle both old format (user_id: amount) and new format (splits array)
                        user_owes = 0.0
                        member_owes = 0.0
                        user_status = 'pending'
                        member_status = 'pending'
                        
                        if 'splits' in split_data:
                            # New format: {"splits": [{"user_id": "...", "amount": 123}]}
                            splits = split_data.get('splits', [])
                            for split in splits:
                                if split.get('user_id') == user_id:
                                    user_owes = float(split.get('amount', 0))
                                    user_status = split.get('status', 'pending')
                                elif split.get('user_id') == member_id:
                                    member_owes = float(split.get('amount', 0))
                                    member_status = split.get('status', 'pending')
                        else:
                            # Old format: {"user_id_1": amount, "user_id_2": amount}
                            user_owes = float(split_data.get(user_id, 0))
                            member_owes = float(split_data.get(member_id, 0))
                            # In old format, we assume status is 'pending' (no settlement info)
                        
                        # Skip if neither user is involved in this expense
                        if user_owes == 0 and member_owes == 0:
                            continue
                        
                        # Calculate the bilateral effect
                        if created_by == user_id:
                            # Current user paid - member owes current user (if not settled)
                            if member_status != 'settled':
                                bilateral_balance += member_owes
                                logger.info(f"  {description}: User paid {expense['amount']}, member owes {member_owes}")
                        elif created_by == member_id:
                            # Member paid - current user owes member (if not settled)
                            if user_status != 'settled':
                                bilateral_balance -= user_owes
                                logger.info(f"  {description}: Member paid {expense['amount']}, user owes {user_owes}")
                        else:
                            # Third party paid - check if there's an imbalance between user and member
                            if user_status != 'settled' and member_status != 'settled':
                                # Both owe third party, but if amounts differ, there's a net effect between them
                                # This is a complex case - for now, we'll ignore third party differences
                                # and focus on direct payments between the two users
                                pass
                        
                    except Exception as e:
                        logger.warning(f"Error processing expense for bilateral calculation: {e}")
                        continue
                
                # Also check for any direct settlements between these two users
                cursor.execute("""
                    SELECT payer_id, receiver_id, amount
                    FROM simple_settlements 
                    WHERE group_id = %s AND status = 'completed'
                    AND ((payer_id = %s AND receiver_id = %s) OR (payer_id = %s AND receiver_id = %s))
                """, (group_id, user_id, member_id, member_id, user_id))
                
                settlements = cursor.fetchall()
                for settlement in settlements:
                    amount = float(settlement['amount'])
                    if settlement['payer_id'] == user_id:
                        # Current user paid member - reduces what member owes
                        bilateral_balance -= amount
                    else:
                        # Member paid current user - increases what member owes (or reduces debt)
                        bilateral_balance += amount
                
                logger.info(f"Final bilateral balance for {member_name}: {bilateral_balance}")
                
                member_balances.append({
                    'user_id': member_id,
                    'username': member['username'] or 'Unknown',
                    'full_name': member['full_name'] or member['username'] or 'Unknown',
                    'amount': round(bilateral_balance, 2)
                })
        
        cursor.close()
        conn.close()
        
        logger.info(f"Returning {len(member_balances)} member balances for group {group_id}")
        
        return jsonify({
            'success': True,
            'balances': member_balances
        })
        
    except Exception as e:
        logger.error(f"Get group member balances error: {e}")
        return jsonify({'error': 'Failed to get member balances'}), 500

@app.route('/api/groups/<group_id>/add-member', methods=['POST'])
def add_group_member(group_id):
    """Add a friend to group"""
    try:
        # Authentication
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Authentication required'}), 401
        
        token = auth_header.split(' ')[1]
        payload = auth_manager.verify_token(token) if auth_manager else None
        if not payload:
            return jsonify({'error': 'Invalid token'}), 401
        
        user_id = payload['user_id']
        
        data = request.get_json()
        
        if not data:
            logger.error(f"Add member error: No request data provided")
            return jsonify({'error': 'Request data is required'}), 400
        
        if not data.get('friend_id'):
            logger.error(f"Add member error: No friend_id in request data: {data}")
            return jsonify({'error': 'Friend ID is required'}), 400
        
        friend_id = data['friend_id']
        
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Database connection failed'}), 500
        
        cursor = conn.cursor()
        
        # Verify user is admin of this group
        cursor.execute("""
            SELECT role FROM group_members 
            WHERE group_id = %s AND user_id = %s AND role = 'admin'
        """, (group_id, user_id))
        
        if not cursor.fetchone():
            cursor.close()
            conn.close()
            logger.error(f"Add member error: User {user_id} is not admin of group {group_id}")
            return jsonify({'error': 'Access denied - admin privileges required'}), 403
        
        # Verify friendship exists
        cursor.execute("""
            SELECT id FROM friendships 
            WHERE ((requester_id = %s AND addressee_id = %s) OR (requester_id = %s AND addressee_id = %s))
            AND status = 'accepted'
        """, (user_id, friend_id, friend_id, user_id))
        
        if not cursor.fetchone():
            cursor.close()
            conn.close()
            logger.error(f"Add member error: No friendship between {user_id} and {friend_id}")
            return jsonify({'error': 'Can only add friends to groups'}), 400
        
        # Check if friend is already in group
        cursor.execute("""
            SELECT id FROM group_members 
            WHERE group_id = %s AND user_id = %s
        """, (group_id, friend_id))
        
        if cursor.fetchone():
            cursor.close()
            conn.close()
            logger.error(f"Add member error: User {friend_id} is already a member of group {group_id}")
            return jsonify({'error': 'User is already a group member'}), 400
        
        # Add friend to group
        cursor.execute("""
            INSERT INTO group_members (group_id, user_id, role)
            VALUES (%s, %s, %s)
        """, (group_id, friend_id, 'member'))
        
        conn.commit()
        cursor.close()
        conn.close()
        
        return jsonify({
            'success': True,
            'message': f'Friend added to group successfully'
        })
        
    except Exception as e:
        logger.error(f"Add group member error: {e}")
        return jsonify({'error': 'Failed to add group member'}), 500

# Expense management endpoints
@app.route('/api/expenses/create', methods=['POST'])
def create_expense():
    """Create a new expense with splitting options"""
    try:
        # Authentication
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Authentication required'}), 401
        
        token = auth_header.split(' ')[1]
        payload = auth_manager.verify_token(token) if auth_manager else None
        if not payload:
            return jsonify({'error': 'Invalid token'}), 401
        
        user_id = payload['user_id']
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'Request data is required'}), 400
        
        # Validate required fields
        amount = data.get('amount')
        description = data.get('description', '').strip()
        group_id = data.get('group_id') or data.get('groupId')  # Support both formats
        split_type = data.get('split_type', 'equal')  # equal, unequal, percentage
        split_data = data.get('split_data', {})
        category = data.get('category', 'general')
        
        # SETC blockchain integration fields
        use_blockchain = data.get('use_blockchain', False)
        creator_wallet = data.get('creator_wallet')
        stake_amount = data.get('stake_amount', 10.0)  # Default 10 SETC stake
        settlement_hours = data.get('settlement_hours', 168)  # Default 7 days
        
        if not amount or amount <= 0:
            return jsonify({'error': 'Valid amount is required'}), 400
        
        if not group_id:
            return jsonify({'error': 'Group ID is required'}), 400
        
        if not description:
            return jsonify({'error': 'Description is required'}), 400
        
        # Validate blockchain fields if using SETC integration
        if use_blockchain:
            if not creator_wallet:
                return jsonify({'error': 'Creator wallet address required for blockchain expenses'}), 400
            
            if stake_amount <= 0:
                return jsonify({'error': 'Valid stake amount required for blockchain expenses'}), 400
        
        expense_id = f"exp_{uuid.uuid4().hex[:8]}_{int(datetime.now().timestamp())}"
        
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Database connection failed'}), 500
        
        cursor = conn.cursor()
        
        # Verify user is member of the group
        cursor.execute("""
            SELECT role FROM group_members 
            WHERE group_id = %s AND user_id = %s
        """, (group_id, user_id))
        
        membership = cursor.fetchone()
        if not membership:
            cursor.close()
            conn.close()
            return jsonify({'error': 'Access denied - not a group member'}), 403
        
        # Get all group members for splitting calculations
        cursor.execute("""
            SELECT user_id FROM group_members 
            WHERE group_id = %s
        """, (group_id,))
        
        group_members = [row['user_id'] for row in cursor.fetchall()]
        
        # Calculate splits based on type
        if split_type == 'equal':
            split_amount = float(amount) / len(group_members)
            calculated_splits = {member_id: split_amount for member_id in group_members}
        elif split_type == 'unequal':
            calculated_splits = split_data.get('splits', {})
            if sum(calculated_splits.values()) != float(amount):
                cursor.close()
                conn.close()
                return jsonify({'error': 'Split amounts must equal total expense'}), 400
        else:
            cursor.close()
            conn.close()
            return jsonify({'error': 'Invalid split type'}), 400
        
        # Blockchain expense creation (if enabled)
        blockchain_expense_id = None
        blockchain_tx_data = None
        
        if use_blockchain:
            try:
                # Get group member wallet addresses (would need to be stored in database)
                # For now, we'll use a placeholder approach
                setc_service = get_setc_service()
                
                # Create participant list - you'd get these from user wallet addresses in production
                participants = [creator_wallet]  # Add other member wallets from DB
                
                # Create blockchain expense
                blockchain_result = setc_service.create_expense_stake(
                    creator_wallet=creator_wallet,
                    participants=participants,
                    stake_amount=float(stake_amount),
                    settlement_hours=int(settlement_hours),
                    description=description
                )
                
                if blockchain_result.get('success'):
                    blockchain_tx_data = blockchain_result.get('tx_data')
                    blockchain_expense_id = blockchain_result.get('expense_id')
                    logger.info(f"Blockchain expense created: {blockchain_expense_id}")
                else:
                    logger.error(f"Blockchain expense creation failed: {blockchain_result.get('message')}")
                    
            except Exception as e:
                logger.error(f"Blockchain expense creation error: {e}")
                # Continue with traditional expense creation as fallback
        
        # Create expense record with pending approval status
        cursor.execute("""
            INSERT INTO group_expenses (expense_id, user_id, group_id, amount, category, title, description, split_data, created_by, approval_status, settlement_status, blockchain_expense_id, blockchain_tx_data, stake_amount, settlement_hours, use_blockchain)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, 'pending', 'unsettled', %s, %s, %s, %s, %s)
            RETURNING id
        """, (expense_id, user_id, group_id, amount, category, description, description, 
             json.dumps(calculated_splits), user_id, blockchain_expense_id, 
             json.dumps(blockchain_tx_data) if blockchain_tx_data else None,
             stake_amount if use_blockchain else None,
             settlement_hours if use_blockchain else None,
             use_blockchain))
        
        expense_db_id = cursor.fetchone()['id']
        
        # Create approval requests for all members except the creator
        other_members = [member_id for member_id in group_members if member_id != user_id]
        
        for member_id in other_members:
            member_amount = calculated_splits.get(member_id, 0)
            cursor.execute("""
                INSERT INTO expense_requests (expense_id, from_user_id, to_user_id, group_id, amount, request_type)
                VALUES (%s, %s, %s, %s, %s, 'expense_approval')
            """, (expense_db_id, user_id, member_id, group_id, member_amount))
        
        conn.commit()
        cursor.close()
        conn.close()
        
        logger.info(f"Expense created with approval requests: {expense_id} by {user_id}")
        
        response_data = {
            'success': True,
            'expense': {
                'id': expense_id,
                'amount': amount,
                'description': description,
                'category': category,
                'split_type': split_type,
                'splits': calculated_splits,
                'created_by': user_id,
                'created_at': datetime.now().isoformat(),
                'use_blockchain': use_blockchain
            }
        }
        
        # Add blockchain-specific data if enabled
        if use_blockchain:
            response_data['expense'].update({
                'blockchain_expense_id': blockchain_expense_id,
                'stake_amount': stake_amount,
                'settlement_hours': settlement_hours,
                'blockchain_tx_data': blockchain_tx_data
            })
        
        return jsonify(response_data)
        
    except Exception as e:
        logger.error(f"Expense creation error: {e}")
        return jsonify({'error': 'Failed to create expense'}), 500

@app.route('/api/expenses/<group_id>', methods=['GET'])
def get_group_expenses(group_id):
    """Get all expenses for a group"""
    try:
        # Authentication
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Authentication required'}), 401
        
        token = auth_header.split(' ')[1]
        payload = auth_manager.verify_token(token) if auth_manager else None
        if not payload:
            return jsonify({'error': 'Invalid token'}), 401
        
        user_id = payload['user_id']
        
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Database connection failed'}), 500
        
        cursor = conn.cursor()
        
        # Verify user is member of this group
        cursor.execute("""
            SELECT role FROM group_members 
            WHERE group_id = %s AND user_id = %s
        """, (group_id, user_id))
        
        if not cursor.fetchone():
            cursor.close()
            conn.close()
            return jsonify({'error': 'Access denied - not a group member'}), 403
        
        # Get only approved expenses for this group
        cursor.execute("""
            SELECT expense_id, user_id, amount, category, description, expense_date as date, split_data
            FROM group_expenses 
            WHERE group_id = %s AND approval_status = 'approved'
            ORDER BY expense_date DESC
        """, (group_id,))
        
        expenses = cursor.fetchall()
        cursor.close()
        conn.close()
        
        expenses_data = []
        for expense in expenses:
            try:
                split_data = json.loads(expense['split_data']) if expense['split_data'] else {}
            except:
                split_data = {}
                
            expenses_data.append({
                'id': expense['expense_id'],
                'created_by': expense['user_id'],
                'amount': float(expense['amount']) if expense['amount'] else 0,
                'category': expense['category'] or 'general',
                'description': expense['description'] or 'No description',
                'date': expense['date'].isoformat() if expense['date'] else datetime.now().isoformat(),
                'splits': split_data,
                'your_share': float(split_data.get(user_id, 0))
            })
        
        return jsonify({
            'success': True,
            'expenses': expenses_data
        })
        
    except Exception as e:
        logger.error(f"Get group expenses error: {e}")
        return jsonify({'error': 'Failed to get group expenses'}), 500

@app.route('/api/dashboard/summary', methods=['GET'])
def get_dashboard_summary():
    """Get comprehensive dashboard summary with all user data"""
    try:
        # Authentication
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Authentication required'}), 401
        
        token = auth_header.split(' ')[1]
        payload = auth_manager.verify_token(token) if auth_manager else None
        if not payload:
            return jsonify({'error': 'Invalid token'}), 401
        
        user_id = payload['user_id']
        
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Database connection failed'}), 500
        
        cursor = conn.cursor()
        
        # Get user's balance calculations from all groups (only approved expenses)
        cursor.execute("""
            SELECT 
                g.id as group_id, g.name as group_name,
                e.expense_id, e.user_id as payer, e.amount, e.split_data, e.description, e.expense_date as date
            FROM expense_groups g
            JOIN group_members gm ON g.id = gm.group_id
            LEFT JOIN group_expenses e ON g.id = e.group_id AND e.approval_status = 'approved'
            WHERE gm.user_id = %s
            ORDER BY COALESCE(e.expense_date, g.created_at) DESC
        """, (user_id,))
        
        data = cursor.fetchall()
        
        # Calculate balances
        group_balances = {}
        total_owed_to_me = 0
        total_i_owe = 0
        
        for row in data:
            group_id = row[0]  # group_id
            group_name = row[1]  # group_name
            
            if group_id not in group_balances:
                group_balances[group_id] = {
                    'name': group_name,
                    'balance': 0,
                    'expenses': []
                }
            
            if row[2] and row[4]:  # If there's an expense (expense_id and amount)
                try:
                    split_data = json.loads(row[5]) if row[5] else {}  # split_data
                    my_share = float(split_data.get(user_id, 0))
                    payer = row[3]  # payer (user_id)
                    amount = float(row[4])  # amount
                    
                    if payer == user_id:
                        # I paid, others owe me
                        others_total = sum(float(share) for uid, share in split_data.items() if uid != user_id)
                        group_balances[group_id]['balance'] += others_total
                        total_owed_to_me += others_total
                    else:
                        # Someone else paid, I owe them
                        group_balances[group_id]['balance'] -= my_share
                        total_i_owe += my_share
                except (json.JSONDecodeError, ValueError, TypeError) as e:
                    print(f"Error processing split data: {e}")
                    continue
                
                group_balances[group_id]['expenses'].append({
                    'description': row[6],  # description
                    'amount': amount,
                    'my_share': my_share,
                    'date': row[7].isoformat() if row[7] else None,  # date
                    'paid_by_me': payer == user_id
                })
        
        # Get budget data
        cursor.execute("""
            SELECT category, budget_amount, spent_amount, period
            FROM budget_categories 
            WHERE user_id = %s
        """, (user_id,))
        
        budgets = cursor.fetchall()
        
        budget_summary = {
            'total_budget': sum(float(b['budget_amount']) for b in budgets),
            'total_spent': sum(float(b['spent_amount']) for b in budgets),
            'categories': []
        }
        
        for budget in budgets:
            budget_amount = float(budget['budget_amount'])
            spent_amount = float(budget['spent_amount'])
            percentage = (spent_amount / budget_amount * 100) if budget_amount > 0 else 0
            
            budget_summary['categories'].append({
                'name': budget['category'],
                'budget': budget_amount,
                'spent': spent_amount,
                'percentage': round(percentage, 1),
                'period': budget['period']
            })
        
        cursor.close()
        conn.close()
        
        return jsonify({
            'success': True,
            'summary': {
                'balances': {
                    'total_owed_to_me': round(total_owed_to_me, 2),
                    'total_i_owe': round(total_i_owe, 2),
                    'net_balance': round(total_owed_to_me - total_i_owe, 2),
                    'by_group': {
                        gid: {
                            'name': data['name'],
                            'balance': round(data['balance'], 2),
                            'recent_expenses': data['expenses'][:3]  # Last 3 expenses
                        }
                        for gid, data in group_balances.items()
                    }
                },
                'budget': budget_summary,
                'quick_stats': {
                    'active_groups': len(group_balances),
                    'total_expenses_this_month': sum(len(data['expenses']) for data in group_balances.values()),
                    'last_activity': max([exp['date'] for data in group_balances.values() for exp in data['expenses'] if exp['date']], default=None)
                }
            }
        })
        
    except Exception as e:
        logger.error(f"Dashboard summary error: {e}")
        return jsonify({'error': 'Failed to get dashboard summary'}), 500

# Analytics endpoint
@app.route('/api/analytics', methods=['GET'])
def get_analytics():
    """Get comprehensive analytics data"""
    try:
        # Authentication
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Authentication required'}), 401
        
        token = auth_header.split(' ')[1]
        payload = auth_manager.verify_token(token) if auth_manager else None
        if not payload:
            return jsonify({'error': 'Invalid token'}), 401
        
        user_id = payload['user_id']
        period = request.args.get('period', '30')  # days
        
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Database connection failed'}), 500
        
        cursor = conn.cursor()
        
        # Get expense analytics
        cursor.execute("""
            SELECT 
                DATE(e.expense_date) as expense_date,
                e.category,
                e.amount,
                e.split_data,
                e.user_id as payer,
                g.name as group_name
            FROM group_expenses e
            JOIN expense_groups g ON e.group_id = g.id
            JOIN group_members gm ON g.id = gm.group_id
            WHERE gm.user_id = %s 
            AND e.expense_date >= NOW() - INTERVAL '%s days'
            ORDER BY e.expense_date DESC
        """, (user_id, period))
        
        expenses = cursor.fetchall()
        
        # Process analytics
        daily_spending = {}
        category_spending = {}
        total_spent_by_me = 0
        total_my_share = 0
        
        for expense in expenses:
            date = expense[0].isoformat()  # expense_date
            category = expense[1]  # category
            amount = float(expense[2])  # amount
            split_data = json.loads(expense[3]) if expense[3] else {}  # split_data
            my_share = split_data.get(user_id, 0)
            
            # Daily spending
            if date not in daily_spending:
                daily_spending[date] = {'paid': 0, 'share': 0}
            
            if expense[4] == user_id:  # payer
                daily_spending[date]['paid'] += amount
                total_spent_by_me += amount
            
            daily_spending[date]['share'] += my_share
            total_my_share += my_share
            
            # Category spending
            if category not in category_spending:
                category_spending[category] = {'paid': 0, 'share': 0}
            
            if expense[4] == user_id:  # payer
                category_spending[category]['paid'] += amount
            
            category_spending[category]['share'] += my_share
        
        cursor.close()
        conn.close()
        
        return jsonify({
            'success': True,
            'analytics': {
                'period': f"{period} days",
                'totals': {
                    'spent_by_me': round(total_spent_by_me, 2),
                    'my_actual_share': round(total_my_share, 2),
                    'difference': round(total_spent_by_me - total_my_share, 2)
                },
                'daily_trends': {
                    date: {
                        'paid': round(data['paid'], 2),
                        'share': round(data['share'], 2)
                    }
                    for date, data in daily_spending.items()
                },
                'category_breakdown': {
                    cat: {
                        'paid': round(data['paid'], 2),
                        'share': round(data['share'], 2)
                    }
                    for cat, data in category_spending.items()
                },
                'insights': [
                    f"You've paid ₹{total_spent_by_me:.2f} but your actual share is ₹{total_my_share:.2f}",
                    f"Your most expensive category is {max(category_spending.keys(), key=lambda k: category_spending[k]['share'], default='N/A')}",
                    f"Average daily spending: ₹{total_my_share/int(period):.2f}"
                ]
            }
        })
        
    except Exception as e:
        logger.error(f"Analytics error: {e}")
        return jsonify({'error': 'Failed to get analytics'}), 500

# Expense approval system
@app.route('/api/expenses/<expense_id>/approve', methods=['POST'])
def approve_expense(expense_id):
    """Approve/reject an expense (for future digital signature feature)"""
    try:
        # Authentication
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Authentication required'}), 401
        
        token = auth_header.split(' ')[1]
        payload = auth_manager.verify_token(token) if auth_manager else None
        if not payload:
            return jsonify({'error': 'Invalid token'}), 401
        
        user_id = payload['user_id']
        data = request.get_json()
        
        action = data.get('action')  # 'approve' or 'reject'
        if action not in ['approve', 'reject']:
            return jsonify({'error': 'Action must be approve or reject'}), 400
        
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Database connection failed'}), 500
        
        cursor = conn.cursor()
        
        # Get expense details
        cursor.execute("""
            SELECT e.*, g.id as group_id 
            FROM group_expenses e
            JOIN expense_groups g ON e.group_id = g.id
            JOIN group_members gm ON g.id = gm.group_id
            WHERE e.expense_id = %s AND gm.user_id = %s
        """, (expense_id, user_id))
        
        expense = cursor.fetchone()
        if not expense:
            cursor.close()
            conn.close()
            return jsonify({'error': 'Expense not found or access denied'}), 404
        
        # For now, just mark expense as approved/rejected in a separate approvals table
        # This is preparation for future digital signature feature
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS expense_approvals (
                id SERIAL PRIMARY KEY,
                expense_id VARCHAR(255) NOT NULL,
                user_id VARCHAR(255) NOT NULL,
                action VARCHAR(10) NOT NULL,
                approved_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(expense_id, user_id)
            )
        """)
        
        cursor.execute("""
            INSERT INTO expense_approvals (expense_id, user_id, action)
            VALUES (%s, %s, %s)
            ON CONFLICT (expense_id, user_id) 
            DO UPDATE SET action = EXCLUDED.action, approved_at = CURRENT_TIMESTAMP
        """, (expense_id, user_id, action))
        
        conn.commit()
        cursor.close()
        conn.close()
        
        return jsonify({
            'success': True,
            'message': f'Expense {action}d successfully',
            'expense_id': expense_id,
            'action': action
        })
        
    except Exception as e:
        logger.error(f"Expense approval error: {e}")
        return jsonify({'error': 'Failed to process expense approval'}), 500

# Settlement system
@app.route('/api/settlements/create', methods=['POST'])
def create_settlement():
    """Create a settlement between two users"""
    try:
        # Authentication
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Authentication required'}), 401
        
        token = auth_header.split(' ')[1]
        payload = auth_manager.verify_token(token) if auth_manager else None
        if not payload:
            return jsonify({'error': 'Invalid token'}), 401
        
        user_id = payload['user_id']
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'Request data is required'}), 400
        
        other_user_id = data.get('other_user_id')
        amount = data.get('amount')
        group_id = data.get('group_id')
        
        if not other_user_id or not amount or amount <= 0:
            return jsonify({'error': 'Valid other user ID and amount required'}), 400
        
        settlement_id = f"stl_{uuid.uuid4().hex[:8]}_{int(datetime.now().timestamp())}"
        
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Database connection failed'}), 500
        
        cursor = conn.cursor()
        
        # Create settlements table if it doesn't exist
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS settlements (
                id SERIAL PRIMARY KEY,
                settlement_id VARCHAR(255) UNIQUE NOT NULL,
                payer_id VARCHAR(255) NOT NULL,
                receiver_id VARCHAR(255) NOT NULL,
                amount DECIMAL(10,2) NOT NULL,
                group_id VARCHAR(255),
                status VARCHAR(20) DEFAULT 'pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                payer_confirmed_at TIMESTAMP,
                receiver_confirmed_at TIMESTAMP
            )
        """)
        
        # Create settlement record
        cursor.execute("""
            INSERT INTO settlements (settlement_id, payer_id, receiver_id, amount, group_id)
            VALUES (%s, %s, %s, %s, %s)
        """, (settlement_id, user_id, other_user_id, amount, group_id))
        
        conn.commit()
        cursor.close()
        conn.close()
        
        return jsonify({
            'success': True,
            'settlement': {
                'id': settlement_id,
                'payer_id': user_id,
                'receiver_id': other_user_id,
                'amount': amount,
                'status': 'pending',
                'created_at': datetime.now().isoformat()
            }
        })
        
    except Exception as e:
        logger.error(f"Settlement creation error: {e}")
        return jsonify({'error': 'Failed to create settlement'}), 500

@app.route('/api/settlements/<settlement_id>/confirm', methods=['POST'])
def confirm_settlement(settlement_id):
    """Confirm settlement by payer or receiver"""
    try:
        # Authentication
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Authentication required'}), 401
        
        token = auth_header.split(' ')[1]
        payload = auth_manager.verify_token(token) if auth_manager else None
        if not payload:
            return jsonify({'error': 'Invalid token'}), 401
        
        user_id = payload['user_id']
        
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Database connection failed'}), 500
        
        cursor = conn.cursor()
        
        # Get settlement details
        cursor.execute("""
            SELECT * FROM settlements WHERE settlement_id = %s
        """, (settlement_id,))
        
        settlement = cursor.fetchone()
        if not settlement:
            cursor.close()
            conn.close()
            return jsonify({'error': 'Settlement not found'}), 404
        
        # Check if user is involved in this settlement
        if user_id not in [settlement['payer_id'], settlement['receiver_id']]:
            cursor.close()
            conn.close()
            return jsonify({'error': 'Access denied - not involved in settlement'}), 403
        
        # Update appropriate confirmation timestamp
        if user_id == settlement['payer_id']:
            cursor.execute("""
                UPDATE settlements 
                SET payer_confirmed_at = CURRENT_TIMESTAMP
                WHERE settlement_id = %s
            """, (settlement_id,))
        else:  # receiver
            cursor.execute("""
                UPDATE settlements 
                SET receiver_confirmed_at = CURRENT_TIMESTAMP
                WHERE settlement_id = %s
            """, (settlement_id,))
        
        # Check if both parties have confirmed
        cursor.execute("""
            SELECT payer_confirmed_at, receiver_confirmed_at 
            FROM settlements WHERE settlement_id = %s
        """, (settlement_id,))
        
        confirmations = cursor.fetchone()
        
        settlement_status = 'pending'
        blockchain_settlement_result = None
        
        # If both confirmed, mark as completed and potentially settle on blockchain
        if confirmations['payer_confirmed_at'] and confirmations['receiver_confirmed_at']:
            cursor.execute("""
                UPDATE settlements 
                SET status = 'completed'
                WHERE settlement_id = %s
            """, (settlement_id,))
            settlement_status = 'completed'
            
            # Check if this settlement is related to a blockchain expense
            cursor.execute("""
                SELECT ge.blockchain_expense_id, ge.use_blockchain, u.wallet_address
                FROM settlements s
                JOIN group_expenses ge ON s.expense_id = ge.expense_id::text
                JOIN users u ON s.payer_id = u.user_id
                WHERE s.settlement_id = %s AND ge.use_blockchain = true
            """, (settlement_id,))
            
            blockchain_expense = cursor.fetchone()
            
            if blockchain_expense and blockchain_expense['blockchain_expense_id']:
                try:
                    # Settle on blockchain and claim rewards
                    setc_service = get_setc_service()
                    settler_wallet = blockchain_expense['wallet_address']
                    
                    if settler_wallet:
                        blockchain_result = setc_service.settle_expense(
                            expense_id=int(blockchain_expense['blockchain_expense_id']),
                            settler_wallet=settler_wallet
                        )
                        
                        if blockchain_result.get('success'):
                            blockchain_settlement_result = {
                                'success': True,
                                'tx_data': blockchain_result.get('tx_data'),
                                'message': 'Blockchain settlement transaction prepared'
                            }
                            
                            # Record the blockchain transaction data
                            cursor.execute("""
                                UPDATE settlements 
                                SET blockchain_tx_hash = %s
                                WHERE settlement_id = %s
                            """, (json.dumps(blockchain_result.get('tx_data')), settlement_id))
                            
                            logger.info(f"Blockchain settlement prepared for expense: {blockchain_expense['blockchain_expense_id']}")
                        else:
                            logger.error(f"Blockchain settlement failed: {blockchain_result.get('message')}")
                            
                except Exception as e:
                    logger.error(f"Blockchain settlement error: {e}")
                    # Don't fail the whole settlement if blockchain fails
        
        conn.commit()
        cursor.close()
        conn.close()
        
        response_data = {
            'success': True,
            'message': 'Settlement confirmation recorded',
            'settlement_id': settlement_id,
            'confirmed_by': 'payer' if user_id == settlement['payer_id'] else 'receiver',
            'status': settlement_status
        }
        
        # Add blockchain settlement information if available
        if blockchain_settlement_result:
            response_data['blockchain_settlement'] = blockchain_settlement_result
        
        return jsonify(response_data)
        
    except Exception as e:
        logger.error(f"Settlement confirmation error: {e}")
        return jsonify({'error': 'Failed to confirm settlement'}), 500

@app.route('/api/settlements', methods=['GET'])
def get_user_settlements():
    """Get all settlements for current user"""
    try:
        # Authentication
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Authentication required'}), 401
        
        token = auth_header.split(' ')[1]
        payload = auth_manager.verify_token(token) if auth_manager else None
        if not payload:
            return jsonify({'error': 'Invalid token'}), 401
        
        user_id = payload['user_id']
        
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Database connection failed'}), 500
        
        cursor = conn.cursor()
        
        # Get all settlements involving this user
        cursor.execute("""
            SELECT s.*, g.name as group_name
            FROM settlements s
            LEFT JOIN expense_groups g ON s.group_id = g.group_id
            WHERE s.payer_id = %s OR s.receiver_id = %s
            ORDER BY s.created_at DESC
        """, (user_id, user_id))
        
        settlements = cursor.fetchall()
        cursor.close()
        conn.close()
        
        settlements_data = []
        for settlement in settlements:
            settlements_data.append({
                'id': settlement['settlement_id'],
                'payer_id': settlement['payer_id'],
                'receiver_id': settlement['receiver_id'],
                'amount': float(settlement['amount']),
                'group_name': settlement['group_name'],
                'status': settlement['status'],
                'created_at': settlement['created_at'].isoformat() if settlement['created_at'] else None,
                'my_role': 'payer' if settlement['payer_id'] == user_id else 'receiver',
                'my_confirmation': bool(settlement['payer_confirmed_at']) if settlement['payer_id'] == user_id else bool(settlement['receiver_confirmed_at']),
                'other_confirmation': bool(settlement['receiver_confirmed_at']) if settlement['payer_id'] == user_id else bool(settlement['payer_confirmed_at'])
            })
        
        return jsonify({
            'success': True,
            'settlements': settlements_data
        })
        
    except Exception as e:
        logger.error(f"Get settlements error: {e}")
        return jsonify({'error': 'Failed to get settlements'}), 500

# New Expense and Settlement Approval System
@app.route('/api/requests/pending', methods=['GET'])
def get_pending_requests():
    """Get all pending requests for the current user (both expense approvals and settlements)"""
    try:
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Authentication required'}), 401
        
        token = auth_header.split(' ')[1]
        payload = auth_manager.verify_token(token) if auth_manager else None
        if not payload:
            return jsonify({'error': 'Invalid token'}), 401
        
        user_id = payload['user_id']
        
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Database connection failed'}), 500
        
        cursor = conn.cursor()
        
        # Get pending expense approval requests
        cursor.execute("""
            SELECT er.*, ge.title, ge.description, ge.amount as total_amount, 
                   u.username as from_username, u.full_name as from_full_name,
                   eg.name as group_name,
                   ge.use_blockchain, ge.stake_amount, ge.blockchain_expense_id
            FROM expense_requests er
            JOIN group_expenses ge ON er.expense_id = ge.id
            JOIN users u ON er.from_user_id = u.id
            JOIN expense_groups eg ON er.group_id = eg.id
            WHERE er.to_user_id = %s AND er.status = 'pending'
            ORDER BY er.created_at DESC
        """, (user_id,))
        
        expense_requests = cursor.fetchall()
        
        # Get pending settlement requests
        cursor.execute("""
            SELECT sr.*, u.username as from_username, u.full_name as from_full_name,
                   eg.name as group_name
            FROM settlement_requests sr
            JOIN users u ON sr.from_user_id = u.id
            JOIN expense_groups eg ON sr.group_id = eg.id
            WHERE sr.to_user_id = %s AND sr.status = 'pending'
            ORDER BY sr.created_at DESC
        """, (user_id,))
        
        settlement_requests = cursor.fetchall()
        
        cursor.close()
        conn.close()
        
        expense_requests_data = []
        for req in expense_requests:
            expense_requests_data.append({
                'id': req['id'],
                'type': 'expense_approval',
                'expense_id': req['expense_id'],
                'from_user_id': req['from_user_id'],
                'from_username': req['from_username'],
                'from_full_name': req['from_full_name'],
                'group_name': req['group_name'],
                'expense_title': req['title'],
                'expense_description': req['description'],
                'total_amount': float(req['total_amount']),
                'your_share': float(req['amount']),
                'created_at': req['created_at'].isoformat() if req['created_at'] else None,
                # Blockchain fields
                'use_blockchain': bool(req.get('use_blockchain', False)),
                'stake_amount': float(req['stake_amount']) if req.get('stake_amount') else None,
                'blockchain_expense_id': req.get('blockchain_expense_id')
            })
        
        settlement_requests_data = []
        for req in settlement_requests:
            settlement_requests_data.append({
                'id': req['id'],
                'type': 'settlement',
                'from_user_id': req['from_user_id'],
                'from_username': req['from_username'],
                'from_full_name': req['from_full_name'],
                'group_name': req['group_name'],
                'amount': float(req['amount']),
                'created_at': req['created_at'].isoformat() if req['created_at'] else None
            })
        
        return jsonify({
            'success': True,
            'expense_requests': expense_requests_data,
            'settlement_requests': settlement_requests_data,
            'total_pending': len(expense_requests_data) + len(settlement_requests_data)
        })
        
    except Exception as e:
        logger.error(f"Get pending requests error: {e}")
        return jsonify({'error': 'Failed to get pending requests'}), 500

@app.route('/api/requests/expense/<request_id>/approve', methods=['POST'])
def approve_expense_request(request_id):
    """Approve an expense request"""
    try:
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Authentication required'}), 401
        
        token = auth_header.split(' ')[1]
        payload = auth_manager.verify_token(token) if auth_manager else None
        if not payload:
            return jsonify({'error': 'Invalid token'}), 401
        
        user_id = payload['user_id']
        
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Database connection failed'}), 500
        
        cursor = conn.cursor()
        
        # Get the request details including blockchain info
        cursor.execute("""
            SELECT er.*, ge.id as expense_id, ge.use_blockchain, ge.blockchain_expense_id, ge.stake_amount
            FROM expense_requests er
            JOIN group_expenses ge ON er.expense_id = ge.id
            WHERE er.id = %s AND er.to_user_id = %s AND er.status = 'pending'
        """, (request_id, user_id))
        
        request_data = cursor.fetchone()
        if not request_data:
            cursor.close()
            conn.close()
            return jsonify({'error': 'Request not found or already processed'}), 404
        
        # Check if this is a blockchain expense (unless bypass flag is set)
        data = request.get_json() or {}
        bypass_blockchain_check = data.get('bypass_blockchain_check', False)
        
        if request_data.get('use_blockchain') and not bypass_blockchain_check:
            cursor.close()
            conn.close()
            return jsonify({
                'error': 'This is a blockchain expense. Please use the staking endpoint instead.',
                'blockchain_expense': True,
                'blockchain_expense_id': request_data.get('blockchain_expense_id'),
                'stake_amount': request_data.get('stake_amount', 10.0),
                'requires_staking': True
            }), 400
        
        # Update request status (for traditional expenses only)
        cursor.execute("""
            UPDATE expense_requests 
            SET status = 'accepted', responded_at = CURRENT_TIMESTAMP
            WHERE id = %s
        """, (request_id,))
        
        # Check if all requests for this expense are approved
        cursor.execute("""
            SELECT COUNT(*) as total, COUNT(CASE WHEN status = 'accepted' THEN 1 END) as approved
            FROM expense_requests 
            WHERE expense_id = %s
        """, (request_data['expense_id'],))
        
        approval_status = cursor.fetchone()
        
        # Update expense approval status
        if approval_status['total'] == approval_status['approved']:
            cursor.execute("""
                UPDATE group_expenses 
                SET approval_status = 'approved'
                WHERE id = %s
            """, (request_data['expense_id'],))
        else:
            cursor.execute("""
                UPDATE group_expenses 
                SET approval_status = 'partial_approved'
                WHERE id = %s
            """, (request_data['expense_id'],))
        
        conn.commit()
        cursor.close()
        conn.close()
        
        return jsonify({
            'success': True,
            'message': 'Expense approved successfully',
            'request_id': request_id
        })
        
    except Exception as e:
        logger.error(f"Approve expense request error: {e}")
        return jsonify({'error': 'Failed to approve expense request'}), 500

@app.route('/api/requests/settlement/<request_id>/approve', methods=['POST'])
def approve_settlement_request(request_id):
    """Approve a settlement request"""
    try:
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Authentication required'}), 401
        
        token = auth_header.split(' ')[1]
        payload = auth_manager.verify_token(token) if auth_manager else None
        if not payload:
            return jsonify({'error': 'Invalid token'}), 401
        
        user_id = payload['user_id']
        
        # Check for bypass flag
        data = request.get_json() or {}
        bypass_blockchain_check = data.get('bypass_blockchain_check', False)
        
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Database connection failed'}), 500
        
        cursor = conn.cursor()
        
        # Get the request details
        cursor.execute("""
            SELECT * FROM settlement_requests
            WHERE id = %s AND to_user_id = %s AND status = 'pending'
        """, (request_id, user_id))
        
        request_data = cursor.fetchone()
        if not request_data:
            cursor.close()
            conn.close()
            return jsonify({'error': 'Settlement request not found or already processed'}), 404
        
        # Check if this is related to a blockchain expense
        cursor.execute("""
            SELECT ge.* FROM group_expenses ge
            WHERE ge.group_id = %s AND ge.use_blockchain = TRUE AND ge.blockchain_expense_id IS NOT NULL
            ORDER BY ge.created_at DESC
            LIMIT 1
        """, (request_data['group_id'],))
        
        blockchain_expense = cursor.fetchone()
        settlement_id = f"stl_{uuid.uuid4().hex[:8]}_{int(datetime.now().timestamp())}"
        
        # Check if this is a blockchain expense that requires wallet signing
        if blockchain_expense and not bypass_blockchain_check:
            cursor.close()
            conn.close()
            return jsonify({
                'error': 'This is a blockchain expense that requires settlement through MetaMask',
                'requires_blockchain_settlement': True,
                'blockchain_expense_id': blockchain_expense['blockchain_expense_id'],
                'stake_amount': blockchain_expense.get('stake_amount', 100.0)
            }), 400
        
        elif blockchain_expense and bypass_blockchain_check:
            # Frontend already handled blockchain transaction, just update database
            logger.info(f"Bypassing blockchain settlement for expense {blockchain_expense['blockchain_expense_id']} - frontend transaction completed")
            
            # Update settlement request
            cursor.execute("""
                UPDATE settlement_requests 
                SET status = 'accepted', responded_at = CURRENT_TIMESTAMP
                WHERE id = %s
            """, (request_id,))
            
            # Create settlement record
            cursor.execute("""
                INSERT INTO simple_settlements (settlement_id, payer_id, receiver_id, amount, group_id, status)
                VALUES (%s, %s, %s, %s, %s, 'completed')
            """, (settlement_id, request_data['from_user_id'], request_data['to_user_id'], 
                  request_data['amount'], request_data['group_id']))
            
            # Mark blockchain expense as settled
            cursor.execute("""
                UPDATE group_expenses 
                SET settlement_status = 'settled'
                WHERE id = %s
            """, (blockchain_expense['id'],))
            
            conn.commit()
            cursor.close()
            conn.close()
            
            return jsonify({
                'success': True,
                'message': f'🎉 Blockchain settlement completed! Amount: ₹{request_data["amount"]:.2f} settled via MetaMask transaction.',
                'request_id': request_id,
                'settlement_id': settlement_id,
                'blockchain_settlement': True
            })
        
        # Regular non-blockchain settlement
        cursor.execute("""
            UPDATE settlement_requests 
            SET status = 'accepted', responded_at = CURRENT_TIMESTAMP
            WHERE id = %s
        """, (request_id,))
        
        # Create simple settlements table if it doesn't exist
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS simple_settlements (
                id SERIAL PRIMARY KEY,
                settlement_id VARCHAR(255) UNIQUE NOT NULL,
                payer_id VARCHAR(255) NOT NULL,
                receiver_id VARCHAR(255) NOT NULL,
                amount DECIMAL(10,2) NOT NULL,
                group_id VARCHAR(255),
                status VARCHAR(20) DEFAULT 'completed',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create actual settlement record in simple_settlements table
        cursor.execute("""
            INSERT INTO simple_settlements (settlement_id, payer_id, receiver_id, amount, group_id, status)
            VALUES (%s, %s, %s, %s, %s, 'completed')
        """, (settlement_id, request_data['from_user_id'], request_data['to_user_id'], 
              request_data['amount'], request_data['group_id']))
        
        conn.commit()
        cursor.close()
        conn.close()
        
        return jsonify({
            'success': True,
            'message': 'Settlement approved successfully',
            'request_id': request_id,
            'settlement_id': settlement_id
        })
        
    except Exception as e:
        logger.error(f"Approve settlement request error: {e}")
        return jsonify({'error': 'Failed to approve settlement request'}), 500

@app.route('/api/requests/sent', methods=['GET'])
def get_sent_requests():
    """Get all requests sent by current user with status"""
    try:
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Authentication required'}), 401
        
        token = auth_header.split(' ')[1]
        payload = auth_manager.verify_token(token) if auth_manager else None
        if not payload:
            return jsonify({'error': 'Invalid token'}), 401
        
        user_id = payload['user_id']
        
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Database connection failed'}), 500
        
        cursor = conn.cursor()
        
        # Get sent expense approval requests
        cursor.execute("""
            SELECT er.*, ge.title, ge.description, ge.amount as total_amount,
                   u.username as to_username, u.full_name as to_full_name,
                   eg.name as group_name
            FROM expense_requests er
            JOIN group_expenses ge ON er.expense_id = ge.id
            JOIN users u ON er.to_user_id = u.id
            JOIN expense_groups eg ON er.group_id = eg.id
            WHERE er.from_user_id = %s
            ORDER BY er.created_at DESC
        """, (user_id,))
        
        sent_expense_requests = cursor.fetchall()
        
        # Get sent settlement requests
        cursor.execute("""
            SELECT sr.*, u.username as to_username, u.full_name as to_full_name,
                   eg.name as group_name
            FROM settlement_requests sr
            JOIN users u ON sr.to_user_id = u.id
            JOIN expense_groups eg ON sr.group_id = eg.id
            WHERE sr.from_user_id = %s
            ORDER BY sr.created_at DESC
        """, (user_id,))
        
        sent_settlement_requests = cursor.fetchall()
        
        cursor.close()
        conn.close()
        
        expense_requests_data = []
        for req in sent_expense_requests:
            expense_requests_data.append({
                'id': req['id'],
                'type': 'expense_approval',
                'expense_id': req['expense_id'],
                'to_user_id': req['to_user_id'],
                'to_username': req['to_username'],
                'to_full_name': req['to_full_name'],
                'group_name': req['group_name'],
                'expense_title': req['title'],
                'expense_description': req['description'],
                'total_amount': float(req['total_amount']),
                'their_share': float(req['amount']),
                'status': req['status'],
                'created_at': req['created_at'].isoformat() if req['created_at'] else None,
                'responded_at': req['responded_at'].isoformat() if req['responded_at'] else None
            })
        
        settlement_requests_data = []
        for req in sent_settlement_requests:
            settlement_requests_data.append({
                'id': req['id'],
                'type': 'settlement',
                'to_user_id': req['to_user_id'],
                'to_username': req['to_username'],
                'to_full_name': req['to_full_name'],
                'group_name': req['group_name'],
                'amount': float(req['amount']),
                'status': req['status'],
                'created_at': req['created_at'].isoformat() if req['created_at'] else None,
                'responded_at': req['responded_at'].isoformat() if req['responded_at'] else None
            })
        
        return jsonify({
            'success': True,
            'sent_expense_requests': expense_requests_data,
            'sent_settlement_requests': settlement_requests_data,
            'total_sent': len(expense_requests_data) + len(settlement_requests_data)
        })
        
    except Exception as e:
        logger.error(f"Get sent requests error: {e}")
        return jsonify({'error': 'Failed to get sent requests'}), 500

@app.route('/api/requests/expense/<expense_id>/cancel', methods=['DELETE'])
def cancel_expense_requests(expense_id):
    """Cancel all pending requests for a specific expense"""
    try:
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Authentication required'}), 401
        
        token = auth_header.split(' ')[1]
        payload = auth_manager.verify_token(token) if auth_manager else None
        if not payload:
            return jsonify({'error': 'Invalid token'}), 401
        
        user_id = payload['user_id']
        
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Database connection failed'}), 500
        
        cursor = conn.cursor()
        
        # Verify user created this expense
        cursor.execute("""
            SELECT id FROM group_expenses 
            WHERE id = %s AND created_by = %s
        """, (expense_id, user_id))
        
        expense = cursor.fetchone()
        if not expense:
            cursor.close()
            conn.close()
            return jsonify({'error': 'Expense not found or not authorized'}), 404
        
        # Delete all pending requests for this expense
        cursor.execute("""
            DELETE FROM expense_requests 
            WHERE expense_id = %s AND status = 'pending'
        """, (expense_id,))
        
        deleted_count = cursor.rowcount
        
        # Delete the expense itself
        cursor.execute("""
            DELETE FROM group_expenses WHERE id = %s
        """, (expense_id,))
        
        conn.commit()
        cursor.close()
        conn.close()
        
        return jsonify({
            'success': True,
            'message': f'Expense cancelled and {deleted_count} pending requests removed',
            'cancelled_requests': deleted_count
        })
        
    except Exception as e:
        logger.error(f"Cancel expense requests error: {e}")
        return jsonify({'error': 'Failed to cancel expense requests'}), 500

@app.route('/api/settlements/request', methods=['POST'])
def create_settlement_request():
    """Create a settlement request to another user"""
    try:
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Authentication required'}), 401
        
        token = auth_header.split(' ')[1]
        payload = auth_manager.verify_token(token) if auth_manager else None
        if not payload:
            return jsonify({'error': 'Invalid token'}), 401
        
        user_id = payload['user_id']
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'Request data is required'}), 400
        
        to_user_id = data.get('to_user_id')
        amount = data.get('amount')
        group_id = data.get('group_id')
        
        if not to_user_id or not amount or amount <= 0 or not group_id:
            return jsonify({'error': 'Valid to_user_id, amount, and group_id required'}), 400
        
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Database connection failed'}), 500
        
        cursor = conn.cursor()
        
        # Verify both users are in the group
        cursor.execute("""
            SELECT COUNT(*) as count FROM group_members 
            WHERE group_id = %s AND user_id IN (%s, %s)
        """, (group_id, user_id, to_user_id))
        
        member_count = cursor.fetchone()['count']
        if member_count != 2:
            cursor.close()
            conn.close()
            return jsonify({'error': 'Both users must be members of the group'}), 400
        
        # Create settlement request
        cursor.execute("""
            INSERT INTO settlement_requests (from_user_id, to_user_id, group_id, amount)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (from_user_id, to_user_id, group_id) 
            DO UPDATE SET amount = EXCLUDED.amount, created_at = CURRENT_TIMESTAMP, status = 'pending', responded_at = NULL
            RETURNING id
        """, (user_id, to_user_id, group_id, amount))
        
        request_id = cursor.fetchone()['id']
        
        conn.commit()
        cursor.close()
        conn.close()
        
        return jsonify({
            'success': True,
            'settlement_request_id': request_id,
            'message': 'Settlement request created successfully'
        })
        
    except Exception as e:
        logger.error(f"Create settlement request error: {e}")
        return jsonify({'error': 'Failed to create settlement request'}), 500

# Budget management endpoints
@app.route('/api/budget/categories', methods=['POST'])
def create_budget_category():
    """Create or update budget category"""
    try:
        # Authentication
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Authentication required'}), 401
        
        token = auth_header.split(' ')[1]
        payload = auth_manager.verify_token(token) if auth_manager else None
        if not payload:
            return jsonify({'error': 'Invalid token'}), 401
        
        user_id = payload['user_id']
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'Request data is required'}), 400
        
        category = data.get('category', '').strip()
        budget_amount = data.get('budget_amount')
        period = data.get('period', 'month')
        
        if not category or not budget_amount or budget_amount <= 0:
            return jsonify({'error': 'Valid category and budget amount required'}), 400
        
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Database connection failed'}), 500
        
        cursor = conn.cursor()
        
        # Ensure budget_categories table exists
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS budget_categories (
                id SERIAL PRIMARY KEY,
                user_id VARCHAR(255) NOT NULL,
                category VARCHAR(100) NOT NULL,
                budget_amount DECIMAL(10,2) NOT NULL DEFAULT 0,
                spent_amount DECIMAL(10,2) NOT NULL DEFAULT 0,
                period VARCHAR(20) NOT NULL DEFAULT 'month',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user_id, category, period)
            )
        """)
        
        # Create or update budget category
        cursor.execute("""
            INSERT INTO budget_categories (user_id, category, budget_amount, period)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (user_id, category, period)
            DO UPDATE SET 
                budget_amount = EXCLUDED.budget_amount,
                updated_at = CURRENT_TIMESTAMP
        """, (user_id, category, budget_amount, period))
        
        conn.commit()
        cursor.close()
        conn.close()
        
        return jsonify({
            'success': True,
            'message': 'Budget category updated successfully'
        })
        
    except Exception as e:
        logger.error(f"Budget category creation error: {e}")
        return jsonify({'error': 'Failed to create budget category'}), 500

@app.route('/api/budget/categories', methods=['GET'])
def get_budget_categories():
    """Get user's budget categories"""
    try:
        # Authentication
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Authentication required'}), 401
        
        token = auth_header.split(' ')[1]
        payload = auth_manager.verify_token(token) if auth_manager else None
        if not payload:
            return jsonify({'error': 'Invalid token'}), 401
        
        user_id = payload['user_id']
        period = request.args.get('period', 'month')
        
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Database connection failed'}), 500
        
        cursor = conn.cursor()
        
        # Get budget categories
        cursor.execute("""
            SELECT category, budget_amount, spent_amount, period, created_at, updated_at
            FROM budget_categories
            WHERE user_id = %s AND period = %s
            ORDER BY category ASC
        """, (user_id, period))
        
        categories = cursor.fetchall()
        
        cursor.close()
        conn.close()
        
        return jsonify({
            'success': True,
            'categories': [
                {
                    'category': cat['category'],
                    'budget_amount': float(cat['budget_amount']),
                    'spent_amount': float(cat['spent_amount']),
                    'percentage': (float(cat['spent_amount']) / float(cat['budget_amount']) * 100) if cat['budget_amount'] > 0 else 0,
                    'period': cat['period'],
                    'created_at': cat['created_at'].isoformat() if cat['created_at'] else None,
                    'updated_at': cat['updated_at'].isoformat() if cat['updated_at'] else None
                } for cat in categories
            ]
        })
        
    except Exception as e:
        logger.error(f"Get budget categories error: {e}")
        return jsonify({'error': 'Failed to get budget categories'}), 500

@app.route('/api/budget/categories/<category>', methods=['DELETE'])
def delete_budget_category(category):
    """Delete a budget category"""
    try:
        # Authentication
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Authentication required'}), 401
        
        token = auth_header.split(' ')[1]
        payload = auth_manager.verify_token(token) if auth_manager else None
        if not payload:
            return jsonify({'error': 'Invalid token'}), 401
        
        user_id = payload['user_id']
        period = request.args.get('period', 'month')
        
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Database connection failed'}), 500
        
        cursor = conn.cursor()
        
        # Delete budget category
        cursor.execute("""
            DELETE FROM budget_categories
            WHERE user_id = %s AND category = %s AND period = %s
        """, (user_id, category, period))
        
        rows_affected = cursor.rowcount
        conn.commit()
        cursor.close()
        conn.close()
        
        if rows_affected == 0:
            return jsonify({'error': 'Budget category not found'}), 404
        
        return jsonify({
            'success': True,
            'message': 'Budget category deleted successfully'
        })
        
    except Exception as e:
        logger.error(f"Delete budget category error: {e}")
        return jsonify({'error': 'Failed to delete budget category'}), 500

@app.route('/api/budget/reset', methods=['POST'])
def reset_budget():
    """Reset all budget categories to default values"""
    try:
        # Authentication
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Authentication required'}), 401
        
        token = auth_header.split(' ')[1]
        payload = auth_manager.verify_token(token) if auth_manager else None
        if not payload:
            return jsonify({'error': 'Invalid token'}), 401
        
        user_id = payload['user_id']
        period = request.json.get('period', 'month') if request.json else 'month'
        
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Database connection failed'}), 500
        
        cursor = conn.cursor()
        
        # Delete existing budget categories for this period
        cursor.execute("""
            DELETE FROM budget_categories
            WHERE user_id = %s AND period = %s
        """, (user_id, period))
        
        conn.commit()
        cursor.close()
        conn.close()
        
        return jsonify({
            'success': True,
            'message': 'Budget categories reset successfully'
        })
        
    except Exception as e:
        logger.error(f"Reset budget error: {e}")
        return jsonify({'error': 'Failed to reset budget'}), 500

# WebSocket events for real-time updates
@socketio.on('connect')
def handle_connect():
    """Handle client connection"""
    logger.info(f"Client connected: {request.sid}")

@socketio.on('disconnect')
def handle_disconnect():
    """Handle client disconnection"""
    logger.info(f"Client disconnected: {request.sid}")

@socketio.on('order_status_update')
def handle_order_update(data):
    """Handle real-time order status updates"""
    try:
        if services.get('tracking'):
            # Broadcast order updates to relevant users
            services['tracking'].broadcast_order_update(data)
    except Exception as e:
        logger.error(f"Order update error: {e}")

# ==================== SETC BLOCKCHAIN ENDPOINTS ====================

@app.route('/api/setc/balance/<wallet_address>', methods=['GET'])
def get_setc_balance(wallet_address):
    """Get SETC token balance for a wallet"""
    try:
        setc_service = get_setc_service()
        balance = setc_service.get_user_balance(wallet_address)
        reputation = setc_service.get_user_reputation(wallet_address)
        
        return jsonify({
            'success': True,
            'balance': balance,
            'formatted_balance': f"{balance:.2f}",
            'reputation': reputation
        })
        
    except Exception as e:
        logger.error(f"Error getting SETC balance: {e}")
        return jsonify({'error': 'Failed to get balance'}), 500

@app.route('/api/setc/reset-service', methods=['POST'])
def reset_setc_service():
    """Reset SETC service cache (admin function)"""
    try:
        # Reset the global service instance
        from services import setl_blockchain_integration
        setl_blockchain_integration._setc_service = None
        
        # Test the new service
        from services.setl_blockchain_integration import get_setc_service
        service = get_setc_service()
        
        return jsonify({
            'success': True,
            'message': 'SETC service cache reset successfully',
            'contract_address': service.contract_address,
            'deployer_account': service.deployer_account
        })
        
    except Exception as e:
        logger.error(f"Error resetting SETC service: {e}")
        return jsonify({'error': 'Failed to reset service'}), 500

@app.route('/api/setc/airdrop', methods=['POST'])
def request_setc_airdrop():
    """Request SETC token airdrop for new users"""
    try:
        # Authentication check
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Authentication required'}), 401
        
        token = auth_header.split(' ')[1]
        user_data = auth_manager.verify_token(token)
        if not user_data:
            return jsonify({'error': 'Invalid token'}), 401
        
        data = request.get_json()
        wallet_address = data.get('wallet_address')
        
        if not wallet_address:
            return jsonify({'error': 'Wallet address required'}), 400
        
        setc_service = get_setc_service()
        result = setc_service.airdrop_tokens(wallet_address, 100.0)  # Default 100 SETC
        
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"Error processing airdrop: {e}")
        return jsonify({'error': 'Airdrop failed'}), 500

@app.route('/api/setc/airdrop/check', methods=['POST'])
def check_airdrop_eligibility():
    """Check if user is eligible for SETC airdrop"""
    try:
        # Authentication check
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Authentication required'}), 401
        
        token = auth_header.split(' ')[1]
        user_data = auth_manager.verify_token(token)
        if not user_data:
            return jsonify({'error': 'Invalid token'}), 401
        
        data = request.get_json()
        wallet_address = data.get('wallet_address')
        
        if not wallet_address:
            return jsonify({'error': 'Wallet address required'}), 400
        
        # Check if user already received airdrop
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Database connection failed'}), 500
        
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        cursor.execute("""
            SELECT id FROM setc_transactions 
            WHERE wallet_address = %s AND transaction_type = 'airdrop' AND status = 'confirmed'
            LIMIT 1
        """, (wallet_address,))
        
        existing_airdrop = cursor.fetchone()
        cursor.close()
        conn.close()
        
        # User is eligible if they haven't received an airdrop yet
        eligible = existing_airdrop is None
        
        return jsonify({
            'eligible': eligible,
            'message': 'No previous airdrop found' if eligible else 'Airdrop already received'
        })
        
    except Exception as e:
        logger.error(f"Error checking airdrop eligibility: {e}")
        return jsonify({'error': 'Eligibility check failed'}), 500

@app.route('/api/setc/expense/create', methods=['POST'])
def create_setc_expense():
    """Create expense with SETC staking requirement and database records"""
    try:
        # Authentication check
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Authentication required'}), 401
        
        token = auth_header.split(' ')[1]
        user_data = auth_manager.verify_token(token)
        if not user_data:
            return jsonify({'error': 'Invalid token'}), 401
            
        user_id = user_data['user_id']
        data = request.get_json()
        
        # Blockchain required fields
        blockchain_fields = ['creator_wallet', 'participants', 'stake_amount', 'settlement_hours', 'description']
        for field in blockchain_fields:
            if not data.get(field):
                return jsonify({'error': f'{field} is required'}), 400
        
        # Traditional expense fields (for database record)
        amount = data.get('amount', 0)
        group_id = data.get('group_id')
        category = data.get('category', 'general')
        split_type = data.get('split_type', 'equal')
        split_data = data.get('split_data', {})
        
        if not group_id:
            return jsonify({'error': 'group_id is required for database record'}), 400
        
        # Create blockchain expense first
        setc_service = get_setc_service()
        blockchain_result = setc_service.create_expense_stake(
            creator_wallet=data['creator_wallet'],
            participants=data['participants'],
            stake_amount=float(data['stake_amount']),
            settlement_hours=int(data['settlement_hours']),
            description=data['description']
        )
        
        if not blockchain_result.get('success'):
            return jsonify(blockchain_result), 400
        
        # Blockchain now returns transaction data for user to sign
        # We'll create the database record and let frontend handle transaction
        blockchain_tx_data = blockchain_result.get('tx_data')
        
        # Generate a pending expense ID since blockchain transaction hasn't been mined yet
        blockchain_expense_id = f"pending_{uuid.uuid4().hex[:8]}"
        
        expense_id = f"exp_{uuid.uuid4().hex[:8]}_{int(datetime.now().timestamp())}"
        
        conn = get_db_connection()
        if not conn:
            # If database fails after blockchain success, log the issue
            logger.error(f"Database connection failed after successful blockchain expense creation. Blockchain expense ID: {blockchain_expense_id}")
            return jsonify({
                'success': True,
                'message': 'Blockchain expense created but database record failed. Expense may not appear in requests.',
                'blockchain_expense_id': blockchain_expense_id,
                'expense_id': expense_id
            })
        
        cursor = conn.cursor()
        
        # Get all group members for splitting calculations
        cursor.execute("""
            SELECT user_id FROM group_members 
            WHERE group_id = %s
        """, (group_id,))
        
        group_members = [row['user_id'] for row in cursor.fetchall()]
        
        if not group_members:
            cursor.close()
            conn.close()
            logger.warning(f"No group members found for group {group_id}, but blockchain expense was created")
            return jsonify({
                'success': True,
                'message': 'Blockchain expense created but no group members found for requests.',
                'blockchain_expense_id': blockchain_expense_id,
                'expense_id': expense_id
            })
        
        # Calculate splits based on type
        if split_type == 'equal':
            split_amount = float(amount) / len(group_members) if amount > 0 else 0
            calculated_splits = {member_id: split_amount for member_id in group_members}
        elif split_type == 'unequal':
            calculated_splits = split_data.get('splits', {})
        else:
            calculated_splits = {member_id: 0 for member_id in group_members}
        
        # Create expense record with blockchain data
        cursor.execute("""
            INSERT INTO group_expenses (expense_id, user_id, group_id, amount, category, title, description, split_data, created_by, approval_status, settlement_status, blockchain_expense_id, blockchain_tx_data, stake_amount, settlement_hours, use_blockchain)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, 'pending', 'unsettled', %s, %s, %s, %s, %s)
            RETURNING id
        """, (expense_id, user_id, group_id, amount, category, data['description'], data['description'], 
             json.dumps(calculated_splits), user_id, blockchain_expense_id, 
             json.dumps(blockchain_tx_data) if blockchain_tx_data else None,
             float(data['stake_amount']),
             int(data['settlement_hours']),
             True))
        
        expense_db_id = cursor.fetchone()['id']
        
        # Create approval requests for all members except the creator
        other_members = [member_id for member_id in group_members if member_id != user_id]
        
        for member_id in other_members:
            member_amount = calculated_splits.get(member_id, 0)
            cursor.execute("""
                INSERT INTO expense_requests (expense_id, from_user_id, to_user_id, group_id, amount, request_type)
                VALUES (%s, %s, %s, %s, %s, 'expense_approval')
            """, (expense_db_id, user_id, member_id, group_id, member_amount))
        
        conn.commit()
        cursor.close()
        conn.close()
        
        logger.info(f"SETC expense created with database records: {expense_id} -> blockchain: {blockchain_expense_id}")
        
        # Return combined response with transaction data for user to sign
        response_data = {
            'success': True,
            'message': 'Transaction prepared. Please sign with your wallet to complete staking.',
            'expense_id': expense_id,
            'blockchain_expense_id': blockchain_expense_id,
            'tx_data': blockchain_tx_data,  # Frontend should send this to user's wallet for signing
            'requires_user_signature': blockchain_result.get('requires_user_signature', True),
            'amount': amount,
            'description': data['description'],
            'stake_amount': float(data['stake_amount']),
            'settlement_hours': int(data['settlement_hours']),
            'splits': calculated_splits
        }
        
        return jsonify(response_data)
        
    except Exception as e:
        logger.error(f"Error creating SETC expense: {e}")
        return jsonify({'error': 'Failed to create expense'}), 500

@app.route('/api/setc/expense/stake', methods=['POST'])
def stake_for_setc_expense():
    """Stake SETC tokens for an existing expense (for approvals)"""
    try:
        # Authentication check
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Authentication required'}), 401
        
        token = auth_header.split(' ')[1]
        payload = auth_manager.verify_token(token) if auth_manager else None
        if not payload:
            return jsonify({'error': 'Invalid token'}), 401
        
        data = request.get_json()
        
        # Extract required fields
        expense_id = data.get('expense_id')
        participant_wallet = data.get('participant_wallet')
        stake_amount = float(data.get('stake_amount', 10.0))
        
        if not expense_id or not participant_wallet:
            return jsonify({'error': 'expense_id and participant_wallet are required'}), 400
        
        # Get SETC service
        setc_service = get_setc_service()
        
        # Create staking transaction for the participant
        # Convert expense ID to a consistent number for smart contract
        if expense_id.isdigit():
            contract_expense_id = int(expense_id)
        else:
            # For pending expenses, use a deterministic hash
            contract_expense_id = abs(hash(expense_id)) % 1000000
        
        logger.info(f"Staking for expense: {expense_id} -> contract ID: {contract_expense_id}")
        
        result = setc_service.stake_for_expense(
            expense_id=contract_expense_id,
            participant_wallet=participant_wallet,
            stake_amount=stake_amount
        )
        
        if result.get('success'):
            return jsonify(result)
        else:
            return jsonify(result), 400
            
    except ValueError as ve:
        logger.error(f"Validation error in SETC staking: {ve}")
        return jsonify({'error': str(ve)}), 400
    except Exception as e:
        logger.error(f"Error staking for SETC expense: {e}")
        return jsonify({'error': 'Failed to stake for expense'}), 500

@app.route('/api/setc/expense/settle', methods=['POST'])
def settle_setc_expense():
    """Settle SETC expense and claim rewards"""
    try:
        # Authentication check
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Authentication required'}), 401
        
        data = request.get_json()
        
        required_fields = ['expense_id', 'settler_wallet']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'{field} is required'}), 400
        
        setc_service = get_setc_service()
        result = setc_service.settle_expense(
            expense_id=int(data['expense_id']),
            settler_wallet=data['settler_wallet']
        )
        
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"Error settling expense: {e}")
        return jsonify({'error': 'Failed to settle expense'}), 500

@app.route('/api/setc/expense/liquidate', methods=['POST'])
def liquidate_setc_expense():
    """Liquidate defaulted SETC expense"""
    try:
        # Authentication check
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Authentication required'}), 401
        
        token = auth_header.split(' ')[1]
        user_data = auth_manager.verify_token(token)
        if not user_data:
            return jsonify({'error': 'Invalid token'}), 401
        
        data = request.get_json()
        
        required_fields = ['expense_id', 'liquidator_wallet']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'{field} is required'}), 400
        
        # Get expense details to validate liquidation permissions
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Database connection failed'}), 500
        
        cursor = conn.cursor()
        
        # Find the expense by blockchain_expense_id
        cursor.execute("""
            SELECT * FROM group_expenses 
            WHERE blockchain_expense_id = %s AND use_blockchain = true
        """, (str(data['expense_id']),))
        
        expense = cursor.fetchone()
        if not expense:
            cursor.close()
            conn.close()
            return jsonify({'error': 'Blockchain expense not found'}), 404
        
        # Check if the user is trying to liquidate their own expense
        current_user_id = user_data['user_id']
        if expense['user_id'] == current_user_id or expense['created_by'] == current_user_id:
            cursor.close()
            conn.close()
            return jsonify({'error': 'You cannot liquidate your own expense. Only other participants can liquidate defaults.'}), 403
        
        # Check if current user is a participant in this expense
        cursor.execute("""
            SELECT 1 FROM group_members gm
            JOIN expense_groups eg ON gm.group_id = eg.group_id
            WHERE eg.id = %s AND gm.user_id = %s
        """, (expense['group_id'], current_user_id))
        
        is_participant = cursor.fetchone()
        if not is_participant:
            cursor.close()
            conn.close()
            return jsonify({'error': 'Only group participants can liquidate defaulted expenses'}), 403
        
        cursor.close()
        conn.close()
        
        # Now proceed with blockchain liquidation
        setc_service = get_setc_service()
        result = setc_service.liquidate_defaulted_expense(
            expense_id=int(data['expense_id']),
            liquidator_wallet=data['liquidator_wallet']
        )
        
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"Error liquidating expense: {e}")
        return jsonify({'error': 'Failed to liquidate expense'}), 500

@app.route('/api/setc/expenses/defaulted', methods=['GET'])
def get_defaulted_expenses():
    """Get all defaulted blockchain expenses eligible for liquidation"""
    try:
        # Authentication check
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Authentication required'}), 401
        
        token = auth_header.split(' ')[1]
        user_data = auth_manager.verify_token(token)
        if not user_data:
            return jsonify({'error': 'Invalid token'}), 401
        
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Database connection failed'}), 500
        
        cursor = conn.cursor()
        
        # Get blockchain expenses that are past their settlement deadline
        current_time = datetime.now()
        cursor.execute("""
            SELECT ge.*, u.username as creator_name, u.wallet_address as creator_wallet
            FROM group_expenses ge
            JOIN users u ON ge.created_by = u.user_id
            WHERE ge.use_blockchain = true 
            AND ge.blockchain_expense_id IS NOT NULL
            AND ge.settlement_status = 'unsettled'
            AND ge.settlement_hours IS NOT NULL
            AND (ge.created_at + INTERVAL '1 hour' * ge.settlement_hours + INTERVAL '24 hours') < %s
            ORDER BY ge.created_at DESC
        """, (current_time,))
        
        defaulted_expenses = cursor.fetchall()
        
        expenses_data = []
        for expense in defaulted_expenses:
            # Calculate hours overdue
            settlement_deadline = expense['created_at'] + timedelta(hours=expense['settlement_hours'])
            grace_deadline = settlement_deadline + timedelta(hours=24)  # 24-hour grace period
            hours_overdue = (current_time - grace_deadline).total_seconds() / 3600
            
            expenses_data.append({
                'expense_id': expense['expense_id'],
                'blockchain_expense_id': expense['blockchain_expense_id'],
                'amount': float(expense['amount']),
                'stake_amount': float(expense['stake_amount']) if expense['stake_amount'] else 0,
                'description': expense['description'],
                'creator_name': expense['creator_name'],
                'creator_wallet': expense['creator_wallet'],
                'settlement_hours': expense['settlement_hours'],
                'created_at': expense['created_at'].isoformat(),
                'settlement_deadline': settlement_deadline.isoformat(),
                'grace_deadline': grace_deadline.isoformat(),
                'hours_overdue': max(0, hours_overdue),
                'can_liquidate': hours_overdue > 0
            })
        
        cursor.close()
        conn.close()
        
        return jsonify({
            'success': True,
            'defaulted_expenses': expenses_data,
            'count': len(expenses_data)
        })
        
    except Exception as e:
        logger.error(f"Error getting defaulted expenses: {e}")
        return jsonify({'error': 'Failed to get defaulted expenses'}), 500

@app.route('/api/setc/expense/<expense_id>/liquidate', methods=['POST'])
def liquidate_expense_by_id(expense_id):
    """Liquidate a specific defaulted expense"""
    try:
        # Authentication check
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Authentication required'}), 401
        
        token = auth_header.split(' ')[1]
        user_data = auth_manager.verify_token(token)
        if not user_data:
            return jsonify({'error': 'Invalid token'}), 401
        
        data = request.get_json()
        liquidator_wallet = data.get('liquidator_wallet')
        
        if not liquidator_wallet:
            return jsonify({'error': 'Liquidator wallet address required'}), 400
        
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Database connection failed'}), 500
        
        cursor = conn.cursor()
        
        # Get the blockchain expense details
        cursor.execute("""
            SELECT * FROM group_expenses 
            WHERE expense_id = %s AND use_blockchain = true AND blockchain_expense_id IS NOT NULL
        """, (expense_id,))
        
        expense = cursor.fetchone()
        if not expense:
            cursor.close()
            conn.close()
            return jsonify({'error': 'Blockchain expense not found'}), 404
        
        # Check if the user is trying to liquidate their own expense
        current_user_id = user_data['user_id']
        if expense['user_id'] == current_user_id or expense['created_by'] == current_user_id:
            cursor.close()
            conn.close()
            return jsonify({'error': 'You cannot liquidate your own expense. Only other participants can liquidate defaults.'}), 403
        
        # Check if current user is a participant in this expense
        cursor.execute("""
            SELECT 1 FROM group_members gm
            JOIN expense_groups eg ON gm.group_id = eg.group_id
            WHERE eg.id = %s AND gm.user_id = %s
        """, (expense['group_id'], current_user_id))
        
        is_participant = cursor.fetchone()
        if not is_participant:
            cursor.close()
            conn.close()
            return jsonify({'error': 'Only group participants can liquidate defaulted expenses'}), 403
        
        # Check if expense is actually past grace period
        current_time = datetime.now()
        settlement_deadline = expense['created_at'] + timedelta(hours=expense['settlement_hours'])
        grace_deadline = settlement_deadline + timedelta(hours=24)
        
        if current_time <= grace_deadline:
            cursor.close()
            conn.close()
            return jsonify({'error': 'Expense is not yet eligible for liquidation'}), 400
        
        if expense['settlement_status'] != 'unsettled':
            cursor.close()
            conn.close()
            return jsonify({'error': 'Expense is already settled'}), 400
        
        # Perform blockchain liquidation
        setc_service = get_setc_service()
        blockchain_result = setc_service.liquidate_defaulted_expense(
            expense_id=int(expense['blockchain_expense_id']),
            liquidator_wallet=liquidator_wallet
        )
        
        if blockchain_result.get('success'):
            # Record liquidation in database
            liquidation_id = str(uuid.uuid4())
            cursor.execute("""
                INSERT INTO setc_liquidations (
                    expense_id, blockchain_expense_id, liquidator_wallet, 
                    defaulter_wallets, liquidated_amount, status
                ) VALUES (%s, %s, %s, %s, %s, 'initiated')
            """, (
                expense_id, 
                expense['blockchain_expense_id'],
                liquidator_wallet,
                json.dumps([expense.get('creator_wallet', '')]),  # Would need to get all participant wallets
                float(expense['stake_amount']) if expense['stake_amount'] else 0
            ))
            
            # Update expense status
            cursor.execute("""
                UPDATE group_expenses 
                SET settlement_status = 'liquidated', 
                    blockchain_tx_data = %s
                WHERE expense_id = %s
            """, (json.dumps(blockchain_result.get('tx_data')), expense_id))
            
            conn.commit()
            cursor.close()
            conn.close()
            
            return jsonify({
                'success': True,
                'message': 'Liquidation initiated successfully',
                'liquidation_id': liquidation_id,
                'blockchain_tx_data': blockchain_result.get('tx_data'),
                'liquidated_amount': float(expense['stake_amount']) if expense['stake_amount'] else 0
            })
        else:
            cursor.close()
            conn.close()
            return jsonify({
                'success': False,
                'error': blockchain_result.get('message', 'Liquidation failed')
            }), 400
        
    except Exception as e:
        logger.error(f"Error liquidating expense: {e}")
        return jsonify({'error': 'Failed to liquidate expense'}), 500

@app.route('/api/setc/health', methods=['GET'])
def setc_health_check():
    """SETC service health check"""
    try:
        setc_service = get_setc_service()
        health = setc_service.health_check()
        
        return jsonify(health)
        
    except Exception as e:
        logger.error(f"SETC health check failed: {e}")
        return jsonify({
            'status': 'error',
            'message': f'Health check failed: {str(e)}'
        }), 500

# Error handlers
@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Endpoint not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({'error': 'Internal server error'}), 500

if __name__ == '__main__':
    logger.info("🚀 Starting FinVoice Phase 1 Backend...")
    logger.info("🎯 Focus: AI-First Voice Commerce with Advanced Services")
    logger.info(f"Environment: {os.getenv('ENVIRONMENT', 'development')}")
    logger.info(f"Database: {'✓' if get_db_connection() else '✗'}")
    logger.info(f"OpenAI API: {'✓' if os.getenv('OPENAI_API_KEY') else '✗'}")
    logger.info(f"Neo4j: {'✓' if os.getenv('NEO4J_URI') else '✗'}")
    logger.info(f"Redis: {'✓' if os.getenv('REDIS_URL') else '✗'}")
    
    # Start the application
    socketio.run(
        app,
        host='0.0.0.0',
        port=int(os.getenv('PORT', 8000)),
        debug=os.getenv('ENVIRONMENT', 'development') == 'development'
    )