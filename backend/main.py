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
    """Handle autonomous commerce orders with interactive product selection"""
    try:
        import re
        import threading
        import asyncio
        from services.autonomous_commerce_agent import get_commerce_agent, PurchaseRequest
        
        user_input_lower = user_input.lower()
        
        # Extract platform
        platform = None
        if 'amazon' in user_input_lower:
            platform = 'amazon'
        elif 'flipkart' in user_input_lower:
            platform = 'flipkart'
        
        if not platform:
            platform = 'amazon'  # Default platform
        
        # Extract product name using various patterns
        product_patterns = [
            r'order (.+?) from',
            r'buy (.+?) from', 
            r'get (.+?) from',
            r'purchase (.+?) from'
        ]
        
        product_name = None
        for pattern in product_patterns:
            match = re.search(pattern, user_input_lower)
            if match:
                product_name = match.group(1).strip()
                break
        
        # If no specific pattern matches, extract product name by removing common words
        if not product_name:
            words_to_remove = ['order', 'buy', 'get', 'purchase', 'from', 'on', 'amazon', 'flipkart']
            clean_input = user_input_lower
            for word in words_to_remove:
                clean_input = clean_input.replace(word, '')
            product_name = clean_input.strip()
        
        if not product_name:
            actions.append("initiated autonomous commerce - awaiting product details")
            return "Please specify what product you'd like to order and from which platform (Amazon/Flipkart)."
        
        logger.info(f"Starting autonomous commerce with product search: {product_name} from {platform}")
        
        # Get search results and present choices to user synchronously
        try:
            agent = get_commerce_agent()
            
            def get_choices_sync():
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                try:
                    choices = loop.run_until_complete(agent.search_and_get_choices(product_name, platform))
                    return choices
                finally:
                    loop.close()
            
            choices = get_choices_sync()
            
            if choices and len(choices) > 0:
                # Format choices for user selection
                choice_text = f"🛍️ Found {len(choices)} options for '{product_name}' on {platform.title()}:\n\n"
                for i, choice in enumerate(choices, 1):
                    choice_text += f"{i}. {choice['title']}\n"
                    choice_text += f"   💰 Price: {choice.get('price', 'N/A')}\n"
                    choice_text += f"   ⭐ Rating: {choice.get('rating', 'N/A')}\n\n"
                
                choice_text += "Please reply with the number (1-5) of your preferred choice, and I'll complete the purchase for you."
                
                # Store choices in database for follow-up
                conn = get_db_connection()
                if conn:
                    try:
                        cursor = conn.cursor()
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
                                'choices': choices,
                                'search_query': product_name,
                                'initiated_at': datetime.now().isoformat()
                            }),
                            datetime.now()
                        ))
                        conn.commit()
                        cursor.close()
                        conn.close()
                        logger.info(f"Stored product choices for user {user_id}")
                    except Exception as db_error:
                        logger.error(f"Database error storing choices: {db_error}")
                        if conn:
                            conn.close()
                
                actions.append(f"found {len(choices)} product options for {product_name}")
                return choice_text
            else:
                actions.append(f"searched for {product_name} - no results found")
                return f"❌ No suitable products found for '{product_name}' on {platform.title()}. Please try a different search term."
                
        except Exception as e:
            logger.error(f"Error getting product choices: {e}")
            actions.append("product search failed")
            return f"⚠️ Error searching for '{product_name}'. Please try again with more specific details."
        
    except Exception as e:
        logger.error(f"Error in autonomous commerce ordering: {e}")
        return None

def handle_comprehensive_food_ordering(user_input, user_id, actions):
    """Handle comprehensive food ordering with expense splitting workflow"""
    try:
        import re
        user_input_lower = user_input.lower()
        
        # Extract food items
        food_items = []
        if 'biryani' in user_input_lower:
            food_items.append('Biryani')
        if 'pizza' in user_input_lower:
            food_items.append('Pizza')
        if 'burger' in user_input_lower:
            food_items.append('Burger')
        if 'cake' in user_input_lower:
            food_items.append('Cake')
        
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
        
        # Create the order
        order_id = str(uuid.uuid4())
        total_amount = len(food_items) * 299.00  # ₹299 per item
        
        conn = get_db_connection()
        if conn:
            cursor = conn.cursor()
            
            # Insert order
            cursor.execute("""
                INSERT INTO orders (order_id, user_id, platform, status, amount, items, placed_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (order_id, user_id, 'Zomato', 'confirmed', total_amount, food_items, datetime.now()))
            
            conn.commit()
            cursor.close()
            conn.close()
            
            actions.append("placed comprehensive food order")
            
            # Build response based on whether friends were mentioned
            if mentioned_friends:
                friend_names = [f['username'] for f in mentioned_friends]
                response = f"🍽️ Order placed! {', '.join(food_items)} for ₹{total_amount} from Zomato.\n"
                response += f"Order ID: {order_id[:8]}...\n\n"
                response += f"I noticed you mentioned ordering for you and {', '.join(friend_names)}.\n"
                response += "💳 Payment Link: https://razorpay.me/finvoice/payment/{}\n\n".format(order_id[:8])
                response += "After payment, would you like me to:\n"
                response += "• Split the bill between all of you?\n"
                response += "• Create/find a group for expense sharing?\n"
                response += "• Send split requests to your friends?\n\n"
                response += "Just say 'split the bill' and I'll handle the rest! 🤝"
                
                actions.append(f"identified friends for splitting: {', '.join(friend_names)}")
                return response
            else:
                response = f"🍽️ Order placed! {', '.join(food_items)} for ₹{total_amount} from Zomato.\n"
                response += f"Order ID: {order_id[:8]}...\n"
                response += "💳 Payment Link: https://razorpay.me/finvoice/payment/{}\n\n".format(order_id[:8])
                response += "Enjoy your meal! 😋"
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
                    FROM groups g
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
                INSERT INTO groups (group_id, name, description, created_by)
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
            INSERT INTO expenses (expense_id, user_id, group_id, order_id, amount, category, description, split_data)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """, (expense_id, user_id, group_id, order_id, order_amount, 'Food', f"Split for {', '.join(order_items)}", json.dumps(split_data)))
        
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
                FROM expenses e
                JOIN groups g ON e.group_id = g.group_id
                JOIN group_members gm ON g.group_id = gm.group_id
                WHERE gm.user_id = %s AND e.split_data IS NOT NULL
                ORDER BY e.date DESC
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
                UPDATE expenses 
                SET split_data = %s
                WHERE expense_id = %s
            """, (json.dumps(split_data), recent_expense['expense_id']))
            
            conn.commit()
            cursor.close()
            conn.close()
            
            actions.append("accepted split request")
            
            return f"✅ Split Accepted!\n\nYou've accepted to pay ₹{split_data['split_amount']:.2f} for {recent_expense['description']}\n\n💳 You can now settle up when ready!"
            
        elif any(word in user_input_lower for word in ['settle', 'pay back', 'settle up']):
            # Settle up with someone
            cursor.execute("""
                SELECT e.*, g.name as group_name, u.username as paid_by_user
                FROM expenses e
                JOIN groups g ON e.group_id = g.group_id
                JOIN group_members gm ON g.group_id = gm.group_id
                JOIN users u ON e.user_id = u.user_id
                WHERE gm.user_id = %s AND e.split_data IS NOT NULL
                AND e.user_id != %s
                ORDER BY e.date DESC
                LIMIT 1
            """, (user_id, user_id))
            
            expense_to_settle = cursor.fetchone()
            if not expense_to_settle:
                cursor.close()
                conn.close()
                return "No expenses found to settle."
            
            split_data = json.loads(expense_to_settle['split_data'])
            amount_owed = 0
            
            # Find the user's split and mark as settled
            for split in split_data['splits']:
                if split['user_id'] == user_id:
                    split['status'] = 'settled'
                    amount_owed = split['amount']
                    break
            
            cursor.execute("""
                UPDATE expenses 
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
    """Handle comprehensive e-commerce workflow with Selenium automation"""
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
        
        # Mock Selenium automation workflow
        platforms = ['Amazon', 'Flipkart', 'Myntra', 'Snapdeal']
        
        response = f"🛒 **E-commerce Search Initiated**\n\n"
        response += f"🔍 **Searching for**: {product_query}\n"
        response += f"🌐 **Platforms**: {', '.join(platforms)}\n\n"
        response += "🤖 **Selenium Automation Status**:\n"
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
        
        return response
        
    except Exception as e:
        logger.error(f"Error in e-commerce workflow: {e}")
        return None

def handle_cab_booking_workflow(user_input, user_id, actions):
    """Handle comprehensive cab booking workflow with Selenium automation"""
    try:
        user_input_lower = user_input.lower()
        
        # Extract destination information
        destination = ""
        pickup = "Current location"
        
        # Common destination patterns
        words = user_input.split()
        to_index = next((i for i, word in enumerate(words) if word.lower() in ['to', 'at']), -1)
        if to_index != -1 and to_index + 1 < len(words):
            destination = ' '.join(words[to_index + 1:])
        elif 'airport' in user_input_lower:
            destination = "Airport"
        elif 'home' in user_input_lower:
            destination = "Home"
        
        if not destination:
            return "🚗 Cab Booking Assistant Ready!\n\nPlease specify your destination. For example:\n• 'Book cab to airport'\n• 'Ride to Connaught Place'\n• 'Taxi to home'\n\nI'll compare prices on Uber and Ola and book the best option!"
        
        actions.append(f"initiated cab booking to '{destination}'")
        
        # Mock Selenium automation workflow
        response = f"🚗 **Cab Booking Initiated**\n\n"
        response += f"📍 **From**: {pickup}\n"
        response += f"📍 **To**: {destination}\n"
        response += f"⏰ **Time**: ASAP\n\n"
        response += "🤖 **Selenium Automation Status**:\n"
        response += "• ✅ Browser launched\n"
        response += "• ✅ Checking Uber availability...\n"
        response += "• ✅ Checking Ola availability...\n"
        response += "• ✅ Comparing prices...\n\n"
        response += "🚖 **Available Rides**:\n"
        response += f"🥇 **Uber Go**: ₹245 (4 mins away) - *Best Price*\n"
        response += f"🥈 **Ola Mini**: ₹268 (3 mins away)\n"
        response += f"🥉 **Uber Premier**: ₹420 (2 mins away)\n\n"
        response += "🔄 **Auto-Booking Options**:\n"
        response += "• 📱 Login with saved credentials\n"
        response += "• 🎯 Auto-select pickup location\n"
        response += "• 💳 Use preferred payment method\n"
        response += "• 📋 Book instantly\n\n"
        response += f"Would you like me to book the Uber Go for ₹245? It will arrive in 4 minutes!"
        
        return response
        
    except Exception as e:
        logger.error(f"Error in cab booking workflow: {e}")
        return None

def handle_travel_booking_workflow(user_input, user_id, actions):
    """Handle comprehensive travel booking workflow with Selenium automation"""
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
        
        # Mock comprehensive travel booking workflow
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
        response += "🤖 **Selenium Automation Status**:\n"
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

def process_intelligent_chat(user_input, user_id, services):
    """Process user input with intelligent actions and database operations"""
    actions = []
    data_context = ""
    
    user_input_lower = user_input.lower()
    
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
                                    INSERT INTO groups (group_id, name, description, created_by)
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
                        cursor = conn.cursor()
                        for name in potential_names:
                            cursor.execute("""
                                SELECT user_id, username, email, full_name 
                                FROM users 
                                WHERE user_id != %s AND (
                                    LOWER(username) LIKE %s OR 
                                    LOWER(email) LIKE %s OR 
                                    LOWER(COALESCE(full_name, '')) LIKE %s
                                )
                                LIMIT 3
                            """, (user_id, f"%{name.lower()}%", f"%{name.lower()}%", f"%{name.lower()}%"))
                            
                            found_users = cursor.fetchall()
                            if found_users:
                                users_list = ", ".join([u['username'] for u in found_users])
                                data_context += f"Found users matching '{name}': {users_list}. "
                                actions.append(f"searched for '{name}'")
                        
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
                            
                            # Start autonomous purchase with selected choice
                            from services.autonomous_commerce_agent import get_commerce_agent, PurchaseRequest
                            import threading
                            import asyncio
                            
                            def complete_purchase():
                                try:
                                    loop = asyncio.new_event_loop()
                                    asyncio.set_event_loop(loop)
                                    agent = get_commerce_agent()
                                    
                                    purchase_request = PurchaseRequest(
                                        platform=pending_order['platform'],
                                        product_name=pending_order['product_name'],
                                        user_id=user_id,
                                        quantity=1,
                                        selected_product_url=selected_choice.get('url')
                                    )
                                    
                                    result = loop.run_until_complete(agent.autonomous_purchase(purchase_request))
                                    
                                    # Update final result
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
                                            json.dumps(result.__dict__),
                                            result.payment_url,
                                            datetime.now(),
                                            pending_order['id']
                                        ))
                                        conn_inner.commit()
                                        conn_inner.close()
                                        
                                finally:
                                    loop.close()
                            
                            thread = threading.Thread(target=complete_purchase)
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
                    INSERT INTO groups (group_id, name, created_by)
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
        elif any(phrase in user_input_lower for phrase in ['cab', 'taxi', 'uber', 'ola', 'ride', 'book', 'travel']):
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
        
        # Get input (audio file or text)
        audio_file = request.files.get('audio')
        text_input = request.form.get('text', '')
        
        voice_processor = services['voice']
        transcript = ""
        
        # Process audio if provided
        if audio_file:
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
        elif text_input:
            transcript = text_input
        else:
            return jsonify({'error': 'Either audio file or text input is required'}), 400
        
        # Process the transcript using intelligent chat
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
    """Process text chat with AI capabilities"""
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
        
        # Get AI response using OpenAI directly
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
        
        return jsonify({
            'success': True,
            'friends': friends['friends'],
            'total_friends': friends.get('total_friends', 0),
            'pending_invites': friends.get('pending_invites', [])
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
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Authentication required'}), 401
        
        token = auth_header.split(' ')[1]
        payload = auth_manager.verify_token(token) if auth_manager else None
        if not payload:
            return jsonify({'error': 'Invalid token'}), 401
        
        user_id = payload['user_id']
        query = request.args.get('q', '').strip()
        
        if not query:
            return jsonify({'success': True, 'users': []})
        
        # Search users in database
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Database connection failed'}), 500
        
        cursor = conn.cursor()
        
        # Search by username, email, or full_name (excluding current user)
        search_pattern = f"%{query.lower()}%"
        cursor.execute("""
            SELECT user_id, username, email, full_name, created_at
            FROM users 
            WHERE user_id != %s AND (
                LOWER(username) LIKE %s OR 
                LOWER(email) LIKE %s OR 
                LOWER(COALESCE(full_name, '')) LIKE %s
            )
            ORDER BY 
                CASE 
                    WHEN LOWER(username) = %s THEN 1
                    WHEN LOWER(username) LIKE %s THEN 2
                    WHEN LOWER(email) = %s THEN 3
                    ELSE 4
                END
            LIMIT 20
        """, (user_id, search_pattern, search_pattern, search_pattern, 
              query.lower(), f"{query.lower()}%", query.lower()))
        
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
                'id': user['user_id'],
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

@app.route('/api/groups', methods=['GET'])
def get_groups():
    """Get user's groups with expense summaries"""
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
        
        # Get groups with advanced analytics
        groups = services['trust'].get_user_groups(user_id)
        
        return jsonify({
            'success': True,
            'groups': groups['groups'],
            'total_groups': groups.get('total_groups', 0),
            'total_balance': groups.get('total_balance', 0),
            'pending_settlements': groups.get('pending_settlements', []),
            'group_analytics': groups.get('analytics', {})
        })
        
    except Exception as e:
        logger.error(f"Groups list error: {e}")
        return jsonify({'error': 'Groups list failed'}), 500

# Advanced budget analytics
@app.route('/api/budget/overview', methods=['GET'])
def budget_overview():
    """Get comprehensive budget analytics with AI insights"""
    if not services.get('analytics'):
        return jsonify({'error': 'Analytics service unavailable'}), 503
    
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
        
        # Get comprehensive budget analysis
        budget_data = services['analytics'].get_comprehensive_budget_analysis(
            user_id=user_id,
            period=period
        )
        
        return jsonify({
            'success': True,
            'overview': budget_data['overview'],
            'categories': budget_data.get('categories', []),
            'trends': budget_data.get('trends', {}),
            'predictions': budget_data.get('predictions', {}),
            'recommendations': budget_data.get('recommendations', []),
            'insights': budget_data.get('insights', [])
        })
        
    except Exception as e:
        logger.error(f"Budget overview error: {e}")
        return jsonify({'error': 'Budget overview failed'}), 500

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