"""
World-Class Conversational Agent for FinVoice
Advanced contextual understanding with 15-message continuity, multimodal capabilities,
and direct database operations for complete autonomy.
"""

import os
import json
import logging
import asyncio
import uuid
import hashlib
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple, Union
import numpy as np
import psycopg2
from psycopg2.extras import RealDictCursor
import openai
from openai import OpenAI
from sentence_transformers import SentenceTransformer
import chromadb
from chromadb.config import Settings
import redis
import tiktoken
from neo4j import GraphDatabase
import re
from .performance_optimizer import get_performance_optimizer, monitor_performance

logger = logging.getLogger(__name__)

class WorldClassAgent:
    """World-class conversational agent with full database autonomy"""
    
    def __init__(self, openai_key: str, postgres_url: str, 
                 neo4j_uri: str = None, neo4j_user: str = None, neo4j_password: str = None):
        self.openai_client = OpenAI(api_key=openai_key)
        self.postgres_url = postgres_url
        
        # Initialize embedding models
        self.text_encoder = SentenceTransformer('all-MiniLM-L6-v2')
        self.tokenizer = tiktoken.get_encoding("cl100k_base")
        
        # Neo4j for contextual relationships
        self.neo4j_uri = neo4j_uri or os.getenv('NEO4J_URI', 'neo4j://127.0.0.1:7687')
        self.neo4j_user = neo4j_user or os.getenv('NEO4J_USER', 'neo4j')
        self.neo4j_password = neo4j_password or os.getenv('NEO4J_PASSWORD', 'password')
        
        try:
            self.graph_driver = GraphDatabase.driver(
                self.neo4j_uri, 
                auth=(self.neo4j_user, self.neo4j_password)
            )
            self._setup_graph_schema()
            logger.info("Neo4j initialized for contextual relationships")
        except Exception as e:
            logger.warning(f"Neo4j not available: {e}")
            self.graph_driver = None
        
        # ChromaDB for vector storage
        try:
            self.chroma_client = chromadb.PersistentClient(
                path="./chroma_data",
                settings=Settings(allow_reset=True, anonymized_telemetry=False)
            )
            self.conversation_collection = self.chroma_client.get_or_create_collection(
                name="conversations",
                metadata={"hnsw:space": "cosine"}
            )
            self.context_collection = self.chroma_client.get_or_create_collection(
                name="context_knowledge",
                metadata={"hnsw:space": "cosine"}
            )
            logger.info("ChromaDB initialized for vector storage")
        except Exception as e:
            logger.error(f"ChromaDB initialization failed: {e}")
            self.chroma_client = None
        
        # Redis for fast caching
        try:
            self.redis_client = redis.Redis(
                host=os.getenv('REDIS_HOST', 'localhost'),
                port=int(os.getenv('REDIS_PORT', 6379)),
                db=0,
                decode_responses=True
            )
            self.redis_client.ping()
            logger.info("Redis cache initialized")
        except Exception as e:
            logger.warning(f"Redis not available: {e}")
            self.redis_client = None
        
        # Initialize database schemas
        self._setup_conversation_schema()
        
        # Initialize performance optimizer
        try:
            self.performance_optimizer = get_performance_optimizer(
                postgres_url,
                redis_host=os.getenv('REDIS_HOST', 'localhost'),
                redis_port=int(os.getenv('REDIS_PORT', 6379))
            )
            logger.info("Performance optimizer integrated")
        except Exception as e:
            logger.warning(f"Performance optimizer failed to initialize: {e}")
            self.performance_optimizer = None
        
        # Conversation state management
        self.active_conversations = {}  # user_id -> conversation_state
        self.action_confirmations = {}  # user_id -> pending_action
        
        # Database operation capabilities
        self.db_operations = DatabaseOperations(postgres_url)
        
        # Intent and action patterns
        self._setup_intent_patterns()
        
        logger.info("World-Class Agent initialized successfully")
    
    def _setup_graph_schema(self):
        """Setup Neo4j schema for contextual relationships"""
        if not self.graph_driver:
            return
            
        try:
            with self.graph_driver.session() as session:
                # User nodes and relationships
                session.run("""
                    CREATE CONSTRAINT user_id IF NOT EXISTS 
                    FOR (u:User) REQUIRE u.id IS UNIQUE
                """)
                
                session.run("""
                    CREATE CONSTRAINT conversation_id IF NOT EXISTS 
                    FOR (c:Conversation) REQUIRE c.id IS UNIQUE
                """)
                
                session.run("""
                    CREATE CONSTRAINT topic_name IF NOT EXISTS 
                    FOR (t:Topic) REQUIRE t.name IS UNIQUE
                """)
                
                session.run("""
                    CREATE CONSTRAINT entity_id IF NOT EXISTS 
                    FOR (e:Entity) REQUIRE e.id IS UNIQUE
                """)
                
                # Indexes for performance
                session.run("CREATE INDEX user_last_activity IF NOT EXISTS FOR (u:User) ON (u.last_activity)")
                session.run("CREATE INDEX conversation_timestamp IF NOT EXISTS FOR (c:Conversation) ON (c.timestamp)")
                
                logger.info("Neo4j schema setup completed")
                
        except Exception as e:
            logger.error(f"Neo4j schema setup failed: {e}")
    
    def _setup_conversation_schema(self):
        """Setup PostgreSQL schema for conversation memory"""
        try:
            conn = psycopg2.connect(self.postgres_url)
            cursor = conn.cursor()
            
            # Enable pgvector extension
            cursor.execute("CREATE EXTENSION IF NOT EXISTS vector;")
            
            # Enhanced conversation memory table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS conversation_memory_enhanced (
                    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                    user_id VARCHAR(255) NOT NULL,
                    conversation_id VARCHAR(255) NOT NULL,
                    message_number INTEGER NOT NULL,
                    user_message TEXT NOT NULL,
                    assistant_response TEXT NOT NULL,
                    context_data JSONB,
                    entities JSONB,
                    intent VARCHAR(100),
                    actions_performed JSONB,
                    embedding vector(384),
                    importance_score REAL DEFAULT 1.0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            
            # Conversation continuity table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS conversation_continuity (
                    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                    user_id VARCHAR(255) NOT NULL,
                    conversation_id VARCHAR(255) NOT NULL,
                    message_history JSONB NOT NULL,
                    context_summary TEXT,
                    user_preferences JSONB,
                    active_topics JSONB,
                    pending_actions JSONB,
                    last_interaction TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    message_count INTEGER DEFAULT 0
                );
            """)
            
            # Indexes for performance
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_conv_mem_user_time 
                ON conversation_memory_enhanced(user_id, created_at DESC);
            """)
            
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_conv_mem_embedding 
                ON conversation_memory_enhanced USING ivfflat (embedding vector_cosine_ops)
                WITH (lists = 100);
            """)
            
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_conv_continuity_user 
                ON conversation_continuity(user_id, last_interaction DESC);
            """)
            
            conn.commit()
            conn.close()
            
            logger.info("Conversation schema setup completed")
            
        except Exception as e:
            logger.error(f"Conversation schema setup failed: {e}")
    
    def _setup_intent_patterns(self):
        """Setup comprehensive intent recognition patterns"""
        self.intent_patterns = {
            'add_expense': [
                r'add expense.*?₹?(\d+(?:\.\d{2})?)',
                r'spent.*?₹?(\d+(?:\.\d{2})?)',
                r'expense.*?₹?(\d+(?:\.\d{2})?)',
                r'bought.*?for.*?₹?(\d+(?:\.\d{2})?)'
            ],
            'create_group': [
                r'create.*?group.*?(?:named?|called?)?\s*["\']?([^"\']+?)["\']?',
                r'make.*?group.*?["\']?([^"\']+?)["\']?',
                r'new group.*?["\']?([^"\']+?)["\']?'
            ],
            'add_friend': [
                r'add\s+([a-zA-Z0-9_]+)\s+my\s+friend\s+to.*?group',  # 'add kat25 my friend to the group' - EXACT MATCH
                r'add\s+([a-zA-Z0-9_]+)\s+.*?friend.*?group',  # 'add kat25 my friend to group' - HIGH PRIORITY
                r'add.*?friend\s+([a-zA-Z0-9_]+)',  # 'add friend kat25'
                r'add\s+([a-zA-Z0-9_]+)\s+.*?to.*?group',  # 'add kat25 to group'
                r'friend\s+([a-zA-Z0-9_]+)',  # 'friend kat25'
                r'my\s+friend\s+([a-zA-Z0-9_]+)',  # 'my friend kat25'
                r'add.*?([a-zA-Z0-9_]+)\s*(?:friend|to.*?group)',
                r'invite.*?["\']?([^"\']+?)["\']?.*?to.*?group',
                r'add.*?["\']?([^"\']+?)["\']?.*?to.*?group',
                r'yes.*?add.*?friend.*?["\']?([^"\']+?)["\']?',
                r'(?:yes|sure|ok).*?(?:add|friend).*?([a-zA-Z0-9_]+)',
                r'add\s+friends?\s+to\s+group'  # 'add friends to group'
            ],
            'split_expense': [
                r'split.*?₹?(\d+(?:\.\d{2})?)',
                r'divide.*?₹?(\d+(?:\.\d{2})?)',
                r'share.*?₹?(\d+(?:\.\d{2})?)'
            ],
            'check_balance': [
                r'balance|money|wallet',
                r'how much.*?owe',
                r'financial.*?status',
                r'settlement.*?status'
            ],
            'create_settlement': [
                r'settle.*?up.*?with.*?([^,.\n]+)',
                r'pay.*?back.*?([^,.\n]+)',
                r'settlement.*?with.*?([^,.\n]+)'
            ],
            'order_food': [
                r'order.*?(biryani|pizza|burger|food|meal)',
                r'hungry|want.*?eat|food delivery',
                r'(zomato|swiggy|ubereats|dunzo)'
            ],
            'book_cab': [
                r'book.*?cab|taxi|uber|ola',
                r'go.*?to.*?([^,.\n]+)',
                r'ride.*?to.*?([^,.\n]+)'
            ]
        }
    
    @monitor_performance
    async def process_conversation(self, user_id: str, message: str, 
                                 conversation_id: str = None) -> Dict[str, Any]:
        """Process conversation with full contextual understanding and optimizations"""
        try:
            # Generate conversation ID if not provided
            if not conversation_id:
                conversation_id = f"conv_{user_id}_{int(datetime.now().timestamp())}"
            
            # Use performance optimizer for fast context retrieval
            if self.performance_optimizer:
                # Get user context fast
                user_context = await self.performance_optimizer.get_user_context_fast(user_id)
                
                # Fast intent classification
                intent_result = await self.performance_optimizer.classify_intent_fast(message, user_context)
                intent = intent_result['intent']
                confidence = intent_result['confidence']
                
                # Extract entities based on intent
                entities = await self._extract_entities_for_intent(intent, message)
                
                # Fast contextual memory
                contextual_memory = await self.performance_optimizer.get_conversation_context_fast(
                    user_id, message, limit=15
                )
                
                # Get conversation continuity (may be cached)
                continuity = user_context.get('preferences', {})
                continuity.update({
                    'message_count': len(contextual_memory),
                    'active_topics': user_context.get('active_topics', []),
                    'user_preferences': user_context.get('preferences', {})
                })
                
            else:
                # Fallback to original method
                continuity = await self._get_conversation_continuity(user_id, conversation_id)
                intent, entities, confidence = await self._advanced_intent_detection(message, continuity)
                contextual_memory = await self._get_contextual_memory(user_id, message, limit=15)
            
            # Update message count
            message_number = continuity.get('message_count', 0) + 1
            
            # Generate enhanced context using multimodal understanding
            enhanced_context = await self._generate_enhanced_context(
                user_id, message, contextual_memory, continuity
            )
            
            # Re-check if this requires database operations after handling pending actions
            requires_db_action = self._requires_database_action(intent, entities)
            
            
            # Handle pending actions and conversation continuity
            pending_actions = continuity.get('pending_actions', [])
            should_clear_pending = False
            
            if pending_actions:
                # Check if user is providing info for pending action or starting new action
                for action in pending_actions:
                    if action.get('type') == 'awaiting_info':
                        # If new intent is different and confident, clear pending actions
                        if intent != action.get('intent') and confidence > 0.8:
                            should_clear_pending = True
                            break
                        # If same intent or low confidence, continue with pending action
                        elif intent == action.get('intent') or intent == 'general_chat':
                            # Use the current message as the missing info (handled in intent detection)
                            pass
                            
            # Clear pending actions if user started a new conversation flow
            if should_clear_pending:
                pending_actions = []
                # Update continuity to clear pending actions
                await self._update_conversation_continuity(
                    user_id, conversation_id, '', '', 0, intent, {}, None
                )
            
            
            # Process based on intent
            if requires_db_action:
                response_data = await self._handle_database_action(
                    user_id, intent, entities, message, enhanced_context
                )
            else:
                response_data = await self._generate_contextual_response(
                    user_id, message, enhanced_context, intent, entities
                )
            
            # Store conversation with embeddings
            await self._store_conversation_with_context(
                user_id, conversation_id, message_number, message, 
                response_data['response'], intent, entities, response_data.get('actions', [])
            )
            
            # Update conversation continuity
            await self._update_conversation_continuity(
                user_id, conversation_id, message, response_data['response'], 
                message_number, intent, entities, response_data.get('pending_action')
            )
            
            # Store in graph database for relationship understanding
            if self.graph_driver:
                await self._store_conversation_graph(
                    user_id, conversation_id, message, response_data['response'], entities
                )
            
            # Add conversation ID and metadata
            response_data.update({
                'conversation_id': conversation_id,
                'message_number': message_number,
                'intent': intent,
                'entities': entities,
                'intent_confidence': confidence,
                'context_used': len(contextual_memory)
            })
            
            return response_data
            
        except Exception as e:
            logger.error(f"Conversation processing failed: {e}")
            return {
                'success': False,
                'response': "I encountered an error processing your message. Please try again.",
                'error': str(e),
                'suggestions': ['Try rephrasing your message', 'Check your connection']
            }
    
    async def _get_conversation_continuity(self, user_id: str, conversation_id: str) -> Dict[str, Any]:
        """Get conversation continuity data"""
        try:
            conn = psycopg2.connect(self.postgres_url)
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            cursor.execute("""
                SELECT * FROM conversation_continuity
                WHERE user_id = %s AND conversation_id = %s
                ORDER BY last_interaction DESC
                LIMIT 1
            """, (user_id, conversation_id))
            
            result = cursor.fetchone()
            conn.close()
            
            if result:
                return {
                    'message_history': result['message_history'] or [],
                    'context_summary': result['context_summary'] or '',
                    'user_preferences': result['user_preferences'] or {},
                    'active_topics': result['active_topics'] or [],
                    'pending_actions': result['pending_actions'] or [],
                    'message_count': result['message_count'] or 0
                }
            else:
                return {
                    'message_history': [],
                    'context_summary': '',
                    'user_preferences': {},
                    'active_topics': [],
                    'pending_actions': [],
                    'message_count': 0
                }
                
        except Exception as e:
            logger.error(f"Failed to get conversation continuity: {e}")
            return {
                'message_history': [],
                'context_summary': '',
                'user_preferences': {},
                'active_topics': [],
                'pending_actions': [],
                'message_count': 0
            }
    
    async def _advanced_intent_detection(self, message: str, continuity: Dict[str, Any]) -> Tuple[str, Dict[str, Any], float]:
        """Advanced intent detection with context awareness"""
        try:
            message_lower = message.lower()
            
            # Check for continuing actions from previous messages
            pending_actions = continuity.get('pending_actions', [])
            if pending_actions:
                # Handle continuation of previous actions
                for pending in pending_actions:
                    if pending['type'] == 'awaiting_confirmation':
                        if any(word in message_lower for word in ['yes', 'confirm', 'proceed', 'ok', 'sure']):
                            return pending['intent'], pending['entities'], 1.0
                        elif any(word in message_lower for word in ['no', 'cancel', 'stop', 'nevermind']):
                            return 'cancel_action', {'cancelled_action': pending['intent']}, 1.0
                    elif pending['type'] == 'awaiting_info':
                        # First check if the user is starting a completely new intent
                        # by doing a quick pattern check for high-confidence matches
                        new_intent_detected = False
                        for intent, patterns in self.intent_patterns.items():
                            if intent != pending.get('intent'):  # Different intent
                                for pattern in patterns:
                                    match = re.search(pattern, message_lower)
                                    if match:
                                        confidence = 0.8 + (0.2 * len(match.groups()) / 3)
                                        if confidence > 0.85:  # High confidence = clear new intent
                                            new_intent_detected = True
                                            break
                                if new_intent_detected:
                                    break
                        
                        # If clear new intent detected, ignore pending action and continue with normal detection
                        if new_intent_detected:
                            pass  # Continue to normal pattern detection below
                        else:
                            # Continue with pending action - map the user's response to the correct field
                            updated_entities = dict(pending['entities'])
                            needed_field = pending.get('needed')
                            
                            if needed_field == 'amount':
                                # Extract amount from user's response
                                amount_match = re.search(r'₹?(\d+(?:\.\d{2})?)', message)
                                if amount_match:
                                    updated_entities['amount'] = float(amount_match.group(1))
                            elif needed_field == 'description':
                                # Clean the message and use as description
                                clean_desc = message.strip()
                                updated_entities['description'] = clean_desc
                            elif needed_field == 'category':
                                # Extract category from message or use as-is if valid
                                category = self._extract_expense_category(message) if 'expense' in pending['intent'] else message.strip().capitalize()
                                updated_entities['category'] = category
                            elif needed_field == 'group_name':
                                # Use message as group name
                                updated_entities['group_name'] = message.strip()
                            elif needed_field == 'group_selection':
                                # Try to find the group by name
                                available_groups = pending['entities'].get('available_groups', [])
                                selected_group = None
                                for group in available_groups:
                                    if group['name'].lower() in message.lower():
                                        selected_group = group
                                        break
                                if selected_group:
                                    updated_entities['selected_group'] = selected_group
                            else:
                                # Generic field mapping
                                updated_entities[needed_field] = message.strip()
                            
                            return pending['intent'], updated_entities, 0.9
            
            # Pattern-based intent detection
            best_intent = 'general_chat'
            best_entities = {}
            best_confidence = 0.0
            
            for intent, patterns in self.intent_patterns.items():
                for pattern in patterns:
                    match = re.search(pattern, message_lower)
                    if match:
                        confidence = 0.8 + (0.2 * len(match.groups()) / 3)  # Higher confidence with more entities
                        
                        if confidence > best_confidence:
                            best_confidence = confidence
                            best_intent = intent
                            
                            # Extract entities based on intent
                            if intent == 'add_expense':
                                best_entities = {
                                    'amount': float(match.group(1)) if match.groups() else None,
                                    'description': self._extract_expense_description(message),
                                    'category': self._extract_expense_category(message)
                                }
                            elif intent == 'create_group':
                                best_entities = {
                                    'group_name': match.group(1) if match.groups() else self._extract_group_name(message)
                                }
                            elif intent == 'add_friend':
                                best_entities = {
                                    'friend_name': match.group(1) if match.groups() else self._extract_friend_name(message),
                                    'group_context': self._extract_group_context(message)
                                }
                            elif intent == 'split_expense':
                                best_entities = {
                                    'amount': float(match.group(1)) if match.groups() else None,
                                    'members': self._extract_split_members(message),
                                    'description': self._extract_expense_description(message),
                                    'category': self._extract_expense_category(message),
                                    'split_type': self._extract_split_type(message)
                                }
                            elif intent == 'create_settlement':
                                best_entities = {
                                    'recipient': match.group(1) if match.groups() else None,
                                    'amount': self._extract_amount_from_message(message)
                                }
                            elif intent in ['book_cab', 'order_food']:
                                best_entities = {
                                    'destination': match.group(1) if match.groups() else None,
                                    'details': message
                                }
            
            # Special handling for contextual responses based on conversation history
            if any(word in message_lower for word in ['yes', 'sure', 'ok', 'yeah']) and continuity.get('message_history'):
                recent_messages = continuity.get('message_history', [])[-3:]  # Last 3 messages
                for msg in recent_messages:
                    if isinstance(msg, dict) and msg.get('role') == 'assistant':
                        assistant_msg = msg.get('content', '').lower()
                        if 'add friends to this group' in assistant_msg or 'add friends to group' in assistant_msg:
                            # User is responding to add friends suggestion
                            friend_match = re.search(r'friend\s+([a-zA-Z0-9_]+)|my\s+friend\s+([a-zA-Z0-9_]+)', message)
                            if friend_match:
                                friend_name = friend_match.group(1) or friend_match.group(2)
                                return 'add_friend', {'friend_name': friend_name}, 0.95
                            return 'add_friend', {'confirmation': 'yes'}, 0.9
                        elif 'split.*expense' in assistant_msg:
                            return 'split_expense', {'confirmation': 'yes'}, 0.9
                            
            # Use AI for complex intent detection if patterns fail
            if best_confidence < 0.5:
                ai_intent_result = await self._ai_intent_detection(message, continuity)
                if ai_intent_result['confidence'] > best_confidence:
                    return ai_intent_result['intent'], ai_intent_result['entities'], ai_intent_result['confidence']
            
            return best_intent, best_entities, best_confidence
            
        except Exception as e:
            logger.error(f"Intent detection failed: {e}")
            return 'general_chat', {}, 0.0
    
    async def _extract_entities_for_intent(self, intent: str, message: str) -> Dict[str, Any]:
        """Extract entities based on detected intent"""
        entities = {}
        
        if intent == 'add_expense':
            # Extract amount
            amount_match = re.search(r'₹?(\d+(?:\.\d{2})?)', message)
            if amount_match:
                entities['amount'] = float(amount_match.group(1))
            entities['description'] = self._extract_expense_description(message)
            
        elif intent == 'create_group':
            # Extract group name - look for various patterns
            group_name = None
            
            # Pattern 1: "create a group named/called X" or "create group X"
            patterns = [
                r'group\s+(?:named?|called?)\s+["\']?([^"\']+?)["\']?(?:\s|$)',
                r'create\s+(?:a\s+)?group\s+["\']?([^"\']+?)["\']?(?:\s|$)',
                r'new\s+group\s+["\']?([^"\']+?)["\']?(?:\s|$)',
                r'group\s+["\']([^"\']+)["\']',
                r'names?\s+["\']?([A-Z][^"\']*?)["\']?(?:\s|$)'  # Capitalized names
            ]
            
            for pattern in patterns:
                match = re.search(pattern, message, re.IGNORECASE)
                if match:
                    group_name = match.group(1).strip()
                    break
            
            # If no pattern match, look for the last capitalized word/phrase
            if not group_name:
                words = message.split()
                for i, word in enumerate(words):
                    if word.isupper() or (word[0].isupper() and len(word) > 2):
                        # Take this and following uppercase words
                        group_name = ' '.join(words[i:])
                        break
            
            entities['group_name'] = group_name
            
        elif intent == 'split_expense':
            amount_match = re.search(r'₹?(\d+(?:\.\d{2})?)', message)
            if amount_match:
                entities['amount'] = float(amount_match.group(1))
            entities['members'] = self._extract_split_members(message)
            entities['description'] = self._extract_expense_description(message)
            entities['category'] = self._extract_expense_category(message)
            entities['split_type'] = self._extract_split_type(message)
            
        elif intent == 'add_friend':
            entities['friend_name'] = self._extract_friend_name(message)
            entities['group_context'] = self._extract_group_context(message)
            
        elif intent == 'create_settlement':
            entities['recipient'] = self._extract_friend_name(message)
            entities['amount'] = self._extract_amount_from_message(message)
        
        return entities
    
    async def _ai_intent_detection(self, message: str, continuity: Dict[str, Any]) -> Dict[str, Any]:
        """AI-powered intent detection for complex cases"""
        try:
            context_summary = continuity.get('context_summary', '')
            active_topics = continuity.get('active_topics', [])
            
            system_prompt = f"""You are an intent classifier for a finance and expense management app.
            
            Context: {context_summary}
            Active topics: {', '.join(active_topics)}
            
            IMPORTANT: Be very careful to distinguish between:
            - Adding expenses (with currency amounts like ₹100, $50)
            - Adding friends (usernames like "kat25", "john123" that may contain numbers)
            
            If someone says "add kat25" or "add friend kat25", this is adding a FRIEND, not an expense!
            Numbers in usernames (kat25, john123) are NOT currency amounts.
            
            Classify the user's intent from these categories:
            - add_expense: Adding a new expense (needs clear currency amount)
            - create_group: Creating a new expense group  
            - add_friend: Adding a friend to a group (including usernames with numbers)
            - split_expense: Splitting an expense among group members
            - check_balance: Checking financial status
            - create_settlement: Creating a settlement request
            - order_food: Ordering food delivery
            - book_cab: Booking transportation
            - general_chat: General conversation
            
            Respond in JSON format:
            {{
                "intent": "intent_name",
                "entities": {{"key": "value"}},
                "confidence": 0.8,
                "reasoning": "explanation"
            }}"""
            
            response = self.openai_client.chat.completions.create(
                model="gpt-4",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": f"Message: {message}"}
                ],
                max_tokens=200,
                temperature=0.1
            )
            
            result_text = response.choices[0].message.content
            result = json.loads(result_text)
            
            return result
            
        except Exception as e:
            logger.error(f"AI intent detection failed: {e}")
            return {
                'intent': 'general_chat',
                'entities': {},
                'confidence': 0.0
            }
    
    async def _get_contextual_memory(self, user_id: str, message: str, limit: int = 15) -> List[Dict[str, Any]]:
        """Get contextual memory with semantic similarity"""
        try:
            # Generate embedding for current message
            message_embedding = self.text_encoder.encode(message)
            
            # Get from PostgreSQL with vector similarity
            conn = psycopg2.connect(self.postgres_url)
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            cursor.execute("""
                SELECT 
                    user_message, 
                    assistant_response, 
                    context_data, 
                    entities, 
                    intent,
                    created_at,
                    importance_score,
                    1 - (embedding <=> %s) as similarity_score
                FROM conversation_memory_enhanced
                WHERE user_id = %s
                    AND embedding IS NOT NULL
                ORDER BY 
                    similarity_score DESC,
                    created_at DESC
                LIMIT %s
            """, (message_embedding.tolist(), user_id, limit))
            
            results = cursor.fetchall()
            conn.close()
            
            # Also get from ChromaDB if available
            chroma_results = []
            if self.chroma_client:
                try:
                    chroma_results = self.conversation_collection.query(
                        query_embeddings=[message_embedding.tolist()],
                        n_results=min(limit, 10),
                        where={"user_id": user_id}
                    )
                except Exception as e:
                    logger.warning(f"ChromaDB query failed: {e}")
            
            # Combine and deduplicate results
            memory = []
            for result in results:
                memory.append({
                    'user_message': result['user_message'],
                    'assistant_response': result['assistant_response'],
                    'context_data': result['context_data'],
                    'entities': result['entities'],
                    'intent': result['intent'],
                    'created_at': result['created_at'].isoformat(),
                    'importance_score': result['importance_score'],
                    'similarity_score': result['similarity_score']
                })
            
            return memory[:limit]
            
        except Exception as e:
            logger.error(f"Failed to get contextual memory: {e}")
            return []
    
    async def _generate_enhanced_context(self, user_id: str, message: str, 
                                       memory: List[Dict[str, Any]], 
                                       continuity: Dict[str, Any]) -> str:
        """Generate enhanced context with user preferences and patterns"""
        try:
            context_parts = []
            
            # User's name and preferences
            user_prefs = continuity.get('user_preferences', {})
            if user_prefs.get('name'):
                context_parts.append(f"User's name: {user_prefs['name']}")
            
            # Extract patterns from memory
            food_preferences = set()
            frequent_contacts = set()
            spending_patterns = []
            
            for mem in memory[:8]:  # Use recent 8 messages for pattern extraction
                if mem['intent'] == 'order_food' and mem['entities']:
                    if mem['entities'].get('food_item'):
                        food_preferences.add(mem['entities']['food_item'])
                elif mem['intent'] in ['add_friend', 'split_expense'] and mem['entities']:
                    if mem['entities'].get('friend_name'):
                        frequent_contacts.add(mem['entities']['friend_name'])
                elif mem['intent'] == 'add_expense' and mem['entities']:
                    if mem['entities'].get('amount'):
                        spending_patterns.append(mem['entities']['amount'])
            
            # Add patterns to context
            if food_preferences:
                context_parts.append(f"Food preferences: {', '.join(list(food_preferences)[:3])}")
            if frequent_contacts:
                context_parts.append(f"Frequent contacts: {', '.join(list(frequent_contacts)[:3])}")
            if spending_patterns:
                avg_expense = sum(spending_patterns) / len(spending_patterns)
                context_parts.append(f"Average expense: ₹{avg_expense:.2f}")
            
            # Recent conversation context
            context_parts.append("\nRecent conversation context:")
            for i, mem in enumerate(memory[:5], 1):
                similarity = mem.get('similarity_score', 0)
                if similarity > 0.3:  # Only include relevant context
                    user_msg = mem['user_message'][:80] + ('...' if len(mem['user_message']) > 80 else '')
                    ai_msg = mem['assistant_response'][:80] + ('...' if len(mem['assistant_response']) > 80 else '')
                    context_parts.append(f"{i}. User: {user_msg}")
                    context_parts.append(f"   AI: {ai_msg}")
            
            # Pending actions
            pending_actions = continuity.get('pending_actions', [])
            if pending_actions:
                context_parts.append(f"\nPending actions: {[action['type'] for action in pending_actions]}")
            
            return '\n'.join(context_parts)
            
        except Exception as e:
            logger.error(f"Enhanced context generation failed: {e}")
            return f"Current message: {message}\nUser ID: {user_id}"
    
    def _requires_database_action(self, intent: str, entities: Dict[str, Any]) -> bool:
        """Check if intent requires database operations"""
        db_intents = [
            'add_expense', 'create_group', 'add_friend', 'split_expense',
            'create_settlement', 'check_balance'
        ]
        return intent in db_intents
    
    async def _handle_database_action(self, user_id: str, intent: str, entities: Dict[str, Any],
                                    message: str, context: str) -> Dict[str, Any]:
        """Handle database operations based on intent"""
        try:
            if intent == 'add_expense':
                return await self._handle_add_expense(user_id, entities, message)
            elif intent == 'create_group':
                return await self._handle_create_group(user_id, entities, message)
            elif intent == 'add_friend':
                return await self._handle_add_friend(user_id, entities, message)
            elif intent == 'split_expense':
                return await self._handle_split_expense(user_id, entities, message)
            elif intent == 'create_settlement':
                return await self._handle_create_settlement(user_id, entities, message)
            elif intent == 'check_balance':
                return await self._handle_check_balance(user_id)
            else:
                return await self._generate_contextual_response(user_id, message, context, intent, entities)
                
        except Exception as e:
            logger.error(f"Database action handling failed: {e}")
            return {
                'success': False,
                'response': "I encountered an error performing that action. Please try again.",
                'error': str(e),
                'suggestions': ['Try again', 'Check your request']
            }
    
    async def _handle_add_expense(self, user_id: str, entities: Dict[str, Any], message: str) -> Dict[str, Any]:
        """Handle adding expense to database with all required fields"""
        try:
            amount = entities.get('amount')
            description = entities.get('description')
            title = entities.get('title')
            category = entities.get('category', 'Other')
            
            # Handle missing information collection
            if not amount:
                return {
                    'success': False,
                    'response': "I need the expense amount. How much did you spend?",
                    'pending_action': {
                        'type': 'awaiting_info',
                        'intent': 'add_expense',
                        'entities': entities,
                        'needed': 'amount'
                    },
                    'suggestions': ['₹100', '₹500', '₹1000']
                }
            
            if not description:
                return {
                    'success': False,
                    'response': "What was this expense for? Please provide a description.",
                    'pending_action': {
                        'type': 'awaiting_info',
                        'intent': 'add_expense',
                        'entities': entities,
                        'needed': 'description'
                    },
                    'suggestions': ['Lunch', 'Transport', 'Shopping', 'Bills']
                }
            
            if not category or category == 'Other':
                return {
                    'success': False,
                    'response': "What category should I put this expense under?",
                    'pending_action': {
                        'type': 'awaiting_info',
                        'intent': 'add_expense',
                        'entities': entities,
                        'needed': 'category'
                    },
                    'suggestions': ['Food', 'Travel', 'Shopping', 'Entertainment', 'Bills', 'Other']
                }
            
            # Use description as title if title not provided
            expense_title = title or description
            
            # Add expense to database with all required fields
            result = await self.db_operations.add_expense(user_id, amount, description, category, expense_title)
            
            if result['success']:
                response = f"✅ Added expense: ₹{amount:.2f} for '{description}'"
                
                # Check if user has groups for potential splitting
                user_groups = await self.db_operations.get_user_groups(user_id)
                if user_groups:
                    response += "\n\n💡 Would you like to split this expense with any of your groups?"
                    suggestions = [f"Split with {group['name']}" for group in user_groups[:3]]
                    suggestions.append("No, keep it personal")
                else:
                    suggestions = ["Create a group", "Add another expense", "Check my balance"]
                
                return {
                    'success': True,
                    'response': response,
                    'actions': ['expense_added'],
                    'data': result['data'],
                    'suggestions': suggestions
                }
            else:
                return {
                    'success': False,
                    'response': f"Failed to add expense: {result['error']}",
                    'suggestions': ['Try again', 'Check the amount']
                }
                
        except Exception as e:
            logger.error(f"Add expense handling failed: {e}")
            return {
                'success': False,
                'response': "Failed to add expense. Please try again.",
                'error': str(e)
            }
    
    async def _handle_create_group(self, user_id: str, entities: Dict[str, Any], message: str) -> Dict[str, Any]:
        """Handle creating a new group"""
        try:
            group_name = entities.get('group_name')
            
            if not group_name:
                return {
                    'success': False,
                    'response': "What would you like to name your group?",
                    'pending_action': {
                        'type': 'awaiting_info',
                        'intent': 'create_group',
                        'entities': entities,
                        'needed': 'group_name'
                    },
                    'suggestions': ['College Friends', 'Office Team', 'Family', 'Roommates']
                }
            
            # Create group in database
            result = await self.db_operations.create_group(user_id, group_name)
            
            if result['success']:
                response = f"🎉 Created group '{group_name}' successfully!"
                response += "\n\n👥 Would you like to add friends to this group now?"
                
                return {
                    'success': True,
                    'response': response,
                    'actions': ['group_created'],
                    'data': result['data'],
                    'suggestions': ['Add friends to group', 'Create another group', 'Add an expense']
                }
            else:
                return {
                    'success': False,
                    'response': f"Failed to create group: {result['error']}",
                    'suggestions': ['Try a different name', 'Try again']
                }
                
        except Exception as e:
            logger.error(f"Create group handling failed: {e}")
            return {
                'success': False,
                'response': "Failed to create group. Please try again.",
                'error': str(e)
            }
    
    async def _handle_add_friend(self, user_id: str, entities: Dict[str, Any], message: str) -> Dict[str, Any]:
        """Handle adding friend to group"""
        try:
            friend_name = entities.get('friend_name')
            group_context = entities.get('group_context')
            
            if not friend_name:
                return {
                    'success': False,
                    'response': "What's your friend's username or email? (FIXED VERSION)",
                    'pending_action': {
                        'type': 'awaiting_info',
                        'intent': 'add_friend',
                        'entities': entities,
                        'needed': 'friend_name'
                    },
                    'suggestions': ['Enter username', 'Enter email address']
                }
            
            # Get user's groups if no specific group mentioned
            if not group_context:
                user_groups = await self.db_operations.get_user_groups(user_id)
                if not user_groups:
                    return {
                        'success': False,
                        'response': "You need to create a group first before adding friends.",
                        'suggestions': ['Create a group', 'Help me create a group']
                    }
                elif len(user_groups) == 1:
                    # Use the only group available
                    group_context = user_groups[0]['name']
                else:
                    # Check if user just created a group (most recent one) - use it as default
                    most_recent_group = user_groups[0]  # Already sorted by created_at DESC
                    group_context = most_recent_group['name']
                    # Still ask for confirmation but proceed with most recent
                    return {
                        'success': False,
                        'response': f"I'll add {friend_name} to your most recent group '{group_context}'. Is that correct?",
                        'pending_action': {
                            'type': 'awaiting_confirmation',
                            'intent': 'add_friend',
                            'entities': {**entities, 'group_context': group_context, 'available_groups': user_groups},
                            'needed': 'confirmation'
                        },
                        'suggestions': ['Yes, add to this group', 'No, choose different group'] + [f"Add to {group['name']}" for group in user_groups[:2]]
                    }
            
            # Add friend to group
            result = await self.db_operations.add_friend_to_group(user_id, friend_name, group_context)
            
            if result['success']:
                return {
                    'success': True,
                    'response': f"✅ Added {friend_name} to group '{group_context}'!",
                    'actions': ['friend_added'],
                    'data': result['data'],
                    'suggestions': ['Add another friend', 'Create an expense', 'Check group details']
                }
            else:
                return {
                    'success': False,
                    'response': f"Failed to add friend: {result['error']}",
                    'suggestions': ['Check the username', 'Try again', 'Invite them to join first']
                }
                
        except Exception as e:
            logger.error(f"Add friend handling failed: {e}")
            return {
                'success': False,
                'response': "Failed to add friend. Please try again.",
                'error': str(e)
            }
    
    async def _handle_split_expense(self, user_id: str, entities: Dict[str, Any], message: str) -> Dict[str, Any]:
        """Handle splitting expense among group members with all required fields"""
        try:
            amount = entities.get('amount')
            members = entities.get('members', [])
            description = entities.get('description')
            title = entities.get('title')
            category = entities.get('category', 'Other')
            split_type = entities.get('split_type', 'equal')
            
            # Collect missing information step by step
            if not amount:
                return {
                    'success': False,
                    'response': "What's the total amount to split?",
                    'pending_action': {
                        'type': 'awaiting_info',
                        'intent': 'split_expense',
                        'entities': entities,
                        'needed': 'amount'
                    },
                    'suggestions': ['₹500', '₹1000', '₹2000']
                }
            
            if not description:
                return {
                    'success': False,
                    'response': "What was this expense for? Please provide a description.",
                    'pending_action': {
                        'type': 'awaiting_info',
                        'intent': 'split_expense',
                        'entities': entities,
                        'needed': 'description'
                    },
                    'suggestions': ['Dinner', 'Movie tickets', 'Groceries', 'Transport']
                }
            
            if not category or category == 'Other':
                return {
                    'success': False,
                    'response': "What category should I put this expense under?",
                    'pending_action': {
                        'type': 'awaiting_info',
                        'intent': 'split_expense',
                        'entities': entities,
                        'needed': 'category'
                    },
                    'suggestions': ['Food', 'Travel', 'Shopping', 'Entertainment', 'Bills', 'Other']
                }
            
            # Use description as title if not provided
            expense_title = title or description
            
            # Get user's groups if no members specified
            if not members:
                user_groups = await self.db_operations.get_user_groups(user_id)
                if not user_groups:
                    return {
                        'success': False,
                        'response': "You need to create a group first to split expenses.",
                        'suggestions': ['Create a group', 'Add friends first']
                    }
                elif len(user_groups) == 1:
                    # Use the only group available
                    group = user_groups[0]
                    result = await self.db_operations.create_split_expense(
                        user_id, group['id'], amount, expense_title, description, category, split_type
                    )
                else:
                    return {
                        'success': False,
                        'response': f"Which group should I split ₹{amount} with?",
                        'pending_action': {
                            'type': 'awaiting_info',
                            'intent': 'split_expense',
                            'entities': {**entities, 'available_groups': user_groups},
                            'needed': 'group_selection'
                        },
                        'suggestions': [f"Split with {group['name']}" for group in user_groups[:3]]
                    }
            else:
                # Split with specific members (not yet fully implemented)
                result = await self.db_operations.create_split_expense_with_members(
                    user_id, members, amount, description
                )
            
            if result['success']:
                split_details = result['data']
                response = f"💰 Split ₹{amount} successfully!\n\n"
                response += f"Each person pays: ₹{split_details['per_person']:.2f}\n"
                response += f"Group: {split_details['group_name']}\n"
                response += f"Members: {', '.join(split_details['members'])}"
                
                return {
                    'success': True,
                    'response': response,
                    'actions': ['expense_split'],
                    'data': split_details,
                    'suggestions': ['Create settlement requests', 'Add another expense', 'Check balances']
                }
            else:
                return {
                    'success': False,
                    'response': f"Failed to split expense: {result['error']}",
                    'suggestions': ['Try again', 'Check group members']
                }
                
        except Exception as e:
            logger.error(f"Split expense handling failed: {e}")
            return {
                'success': False,
                'response': "Failed to split expense. Please try again.",
                'error': str(e)
            }
    
    async def _handle_create_settlement(self, user_id: str, entities: Dict[str, Any], message: str) -> Dict[str, Any]:
        """Handle creating settlement request"""
        try:
            recipient = entities.get('recipient')
            amount = entities.get('amount')
            
            if not recipient:
                return {
                    'success': False,
                    'response': "Who would you like to settle up with?",
                    'pending_action': {
                        'type': 'awaiting_info',
                        'intent': 'create_settlement',
                        'entities': entities,
                        'needed': 'recipient'
                    },
                    'suggestions': ['Enter friend\'s name']
                }
            
            if not amount:
                # Try to get recommended amount from balance
                balance_info = await self.db_operations.get_balance_with_person(user_id, recipient)
                if balance_info['success'] and balance_info['balance'] != 0:
                    recommended_amount = abs(balance_info['balance'])
                    return {
                        'success': False,
                        'response': f"How much would you like to settle with {recipient}?\n\nRecommended: ₹{recommended_amount:.2f} (based on your balance)",
                        'pending_action': {
                            'type': 'awaiting_info',
                            'intent': 'create_settlement',
                            'entities': {**entities, 'recommended_amount': recommended_amount},
                            'needed': 'amount'
                        },
                        'suggestions': [f"₹{recommended_amount:.2f}", 'Different amount']
                    }
                else:
                    return {
                        'success': False,
                        'response': f"How much would you like to settle with {recipient}?",
                        'pending_action': {
                            'type': 'awaiting_info',
                            'intent': 'create_settlement',
                            'entities': entities,
                            'needed': 'amount'
                        },
                        'suggestions': ['₹100', '₹500', '₹1000']
                    }
            
            # Create settlement request
            result = await self.db_operations.create_settlement_request(user_id, recipient, amount)
            
            if result['success']:
                return {
                    'success': True,
                    'response': f"✅ Settlement request sent to {recipient} for ₹{amount:.2f}!\n\nThey'll receive a notification to approve the settlement.",
                    'actions': ['settlement_created'],
                    'data': result['data'],
                    'suggestions': ['Check settlement status', 'Create another settlement', 'View all settlements']
                }
            else:
                return {
                    'success': False,
                    'response': f"Failed to create settlement: {result['error']}",
                    'suggestions': ['Check recipient name', 'Try again']
                }
                
        except Exception as e:
            logger.error(f"Create settlement handling failed: {e}")
            return {
                'success': False,
                'response': "Failed to create settlement. Please try again.",
                'error': str(e)
            }
    
    async def _handle_check_balance(self, user_id: str) -> Dict[str, Any]:
        """Handle balance check request"""
        try:
            balance_info = await self.db_operations.get_comprehensive_balance(user_id)
            
            if balance_info['success']:
                data = balance_info['data']
                
                response = "💰 **Your Financial Summary**\n\n"
                response += f"**Overall Balance:** ₹{data['total_balance']:.2f}\n"
                
                if data['group_balances']:
                    response += "\n**Group Balances:**\n"
                    for group in data['group_balances']:
                        status = "You owe" if group['balance'] < 0 else "You're owed"
                        response += f"• {group['name']}: {status} ₹{abs(group['balance']):.2f}\n"
                
                if data['pending_settlements']:
                    response += f"\n**Pending Settlements:** {len(data['pending_settlements'])}\n"
                    for settlement in data['pending_settlements'][:3]:
                        response += f"• ₹{settlement['amount']:.2f} with {settlement['recipient']}\n"
                
                if data['recent_expenses']:
                    response += f"\n**Recent Expenses:** ₹{sum(exp['amount'] for exp in data['recent_expenses'][:5]):.2f}\n"
                
                return {
                    'success': True,
                    'response': response,
                    'actions': ['balance_checked'],
                    'data': data,
                    'suggestions': ['View detailed breakdown', 'Create settlement', 'Add expense', 'Check group details']
                }
            else:
                return {
                    'success': False,
                    'response': f"Failed to get balance: {balance_info['error']}",
                    'suggestions': ['Try again', 'Check connection']
                }
                
        except Exception as e:
            logger.error(f"Check balance handling failed: {e}")
            return {
                'success': False,
                'response': "Failed to check balance. Please try again.",
                'error': str(e)
            }
    
    async def _generate_contextual_response(self, user_id: str, message: str, context: str, 
                                          intent: str, entities: Dict[str, Any]) -> Dict[str, Any]:
        """Generate contextual AI response"""
        try:
            system_prompt = f"""You are FinVoice, a world-class AI assistant for expense management and voice commerce.
            
            You have full access to:
            - User's expense and group data
            - Complete conversation history and context
            - Ability to perform database operations
            
            Context about this conversation:
            {context}
            
            User's detected intent: {intent}
            Extracted entities: {entities}
            
            Provide helpful, contextual responses. If the user needs to perform actions like adding expenses, 
            creating groups, or splitting bills, guide them naturally through the process.
            
            Be conversational, remember context, and provide specific suggestions based on their history."""
            
            response = self.openai_client.chat.completions.create(
                model="gpt-4",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": message}
                ],
                max_tokens=300,
                temperature=0.7
            )
            
            ai_response = response.choices[0].message.content
            
            # Generate contextual suggestions
            suggestions = self._generate_contextual_suggestions(intent, entities, context)
            
            return {
                'success': True,
                'response': ai_response,
                'suggestions': suggestions,
                'actions': ['ai_response_generated']
            }
            
        except Exception as e:
            logger.error(f"Contextual response generation failed: {e}")
            return {
                'success': True,
                'response': "Hello! I'm your FinVoice AI assistant. I can help you manage expenses, create groups, split bills, and much more. What would you like to do?",
                'suggestions': ['Add an expense', 'Create a group', 'Check my balance', 'Split a bill']
            }
    
    def _generate_contextual_suggestions(self, intent: str, entities: Dict[str, Any], context: str) -> List[str]:
        """Generate contextual suggestions based on intent and context"""
        base_suggestions = {
            'general_chat': ['Add an expense', 'Create a group', 'Check my balance', 'Split a bill'],
            'add_expense': ['Split this expense', 'Add another expense', 'Check my balance'],
            'create_group': ['Add friends to group', 'Create an expense', 'Create another group'],
            'add_friend': ['Add another friend', 'Create an expense for this group', 'Check group details'],
            'split_expense': ['Create settlement requests', 'Add another expense', 'Check balances'],
            'check_balance': ['Add an expense', 'Create settlement', 'View group details'],
            'create_settlement': ['Check settlement status', 'Create another settlement', 'View all balances']
        }
        
        suggestions = base_suggestions.get(intent, base_suggestions['general_chat'])
        
        # Add contextual suggestions based on conversation history
        if 'food' in context.lower():
            suggestions.append('Order food again')
        if 'group' in context.lower():
            suggestions.append('Manage groups')
        if 'settlement' in context.lower():
            suggestions.append('Check settlements')
        
        return suggestions[:4]  # Limit to 4 suggestions
    
    # Helper methods for entity extraction
    def _extract_expense_description(self, message: str) -> str:
        """Extract expense description from message"""
        # Remove common prefixes
        clean_message = re.sub(r'^(add expense|spent|expense|bought)', '', message.lower()).strip()
        # Remove amount mentions
        clean_message = re.sub(r'₹?\d+(?:\.\d{2})?', '', clean_message).strip()
        # Remove category mentions if found
        categories = ['food', 'travel', 'shopping', 'entertainment', 'bills', 'medical', 'education']
        for cat in categories:
            clean_message = re.sub(f'\b{cat}\b', '', clean_message, flags=re.IGNORECASE).strip()
        # Clean up
        clean_message = re.sub(r'\s+', ' ', clean_message).strip()
        
        return clean_message if clean_message else 'Expense'
        
    def _extract_expense_category(self, message: str) -> str:
        """Extract expense category from message"""
        message_lower = message.lower()
        
        # Category mapping
        category_keywords = {
            'food': ['lunch', 'dinner', 'breakfast', 'food', 'restaurant', 'cafe', 'snacks', 'meal'],
            'travel': ['cab', 'taxi', 'bus', 'train', 'flight', 'uber', 'ola', 'travel', 'transport'],
            'shopping': ['shopping', 'clothes', 'grocery', 'purchase', 'buy', 'bought'],
            'entertainment': ['movie', 'cinema', 'game', 'party', 'club', 'entertainment'],
            'bills': ['bill', 'electricity', 'water', 'phone', 'internet', 'rent', 'utility'],
            'medical': ['medical', 'doctor', 'medicine', 'hospital', 'pharmacy', 'health'],
            'education': ['book', 'course', 'tuition', 'education', 'school', 'college']
        }
        
        for category, keywords in category_keywords.items():
            if any(keyword in message_lower for keyword in keywords):
                return category.capitalize()
                
        return 'Other'
        
    def _extract_split_type(self, message: str) -> str:
        """Extract split type from message (equal or unequal)"""
        message_lower = message.lower()
        
        if any(word in message_lower for word in ['unequal', 'different', 'custom', 'varies']):
            return 'unequal'
        elif any(word in message_lower for word in ['equal', 'equally', 'same', 'split evenly']):
            return 'equal'
            
        return 'equal'  # Default to equal split
    
    def _extract_group_name(self, message: str) -> Optional[str]:
        """Extract group name from message"""
        patterns = [
            r'group.*?["\']([^"\']+)["\']',
            r'called\s+["\']?([^"\']+)["\']?',
            r'named?\s+["\']?([^"\']+)["\']?'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, message.lower())
            if match:
                return match.group(1).strip()
        
        return None
    
    def _extract_friend_name(self, message: str) -> Optional[str]:
        """Extract friend name from message"""
        patterns = [
            r'add.*?["\']([^"\']+)["\']',
            r'invite.*?["\']([^"\']+)["\']',
            r'friend.*?["\']([^"\']+)["\']'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, message.lower())
            if match:
                return match.group(1).strip()
        
        return None
    
    def _extract_group_context(self, message: str) -> Optional[str]:
        """Extract group context from message"""
        if 'group' in message.lower():
            # Try to extract group name
            match = re.search(r'to.*?group\s+["\']?([^"\']+)["\']?', message.lower())
            if match:
                return match.group(1).strip()
        
        return None
    
    def _extract_split_members(self, message: str) -> List[str]:
        """Extract members for splitting from message"""
        # Look for names after "with"
        match = re.search(r'with\s+(.+)', message.lower())
        if match:
            members_text = match.group(1)
            # Split by common separators
            members = re.split(r'[,\s+and\s+]', members_text)
            return [m.strip() for m in members if m.strip()]
        
        return []
    
    def _extract_amount_from_message(self, message: str) -> Optional[float]:
        """Extract amount from message"""
        match = re.search(r'₹?(\d+(?:\.\d{2})?)', message)
        if match:
            return float(match.group(1))
        
        return None
    
    async def _store_conversation_with_context(self, user_id: str, conversation_id: str, 
                                             message_number: int, user_message: str, 
                                             assistant_response: str, intent: str, 
                                             entities: Dict[str, Any], actions: List[str]):
        """Store conversation with enhanced context"""
        try:
            # Create embedding for the conversation
            conversation_text = f"User: {user_message} Assistant: {assistant_response}"
            embedding = self.text_encoder.encode(conversation_text)
            
            # Calculate importance score
            importance_score = self._calculate_importance_score(intent, entities, actions)
            
            # Store in PostgreSQL
            conn = psycopg2.connect(self.postgres_url)
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT INTO conversation_memory_enhanced
                (user_id, conversation_id, message_number, user_message, assistant_response,
                 context_data, entities, intent, actions_performed, embedding, importance_score)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                user_id, conversation_id, message_number, user_message, assistant_response,
                json.dumps({'actions': actions, 'timestamp': datetime.now().isoformat()}),
                json.dumps(entities), intent, json.dumps(actions),
                embedding.tolist(), importance_score
            ))
            
            conn.commit()
            conn.close()
            
            # Store in ChromaDB if available
            if self.chroma_client:
                try:
                    self.conversation_collection.add(
                        embeddings=[embedding.tolist()],
                        documents=[conversation_text],
                        metadatas=[{
                            'user_id': user_id,
                            'conversation_id': conversation_id,
                            'message_number': message_number,
                            'intent': intent,
                            'timestamp': datetime.now().isoformat()
                        }],
                        ids=[f"{conversation_id}_{message_number}"]
                    )
                except Exception as e:
                    logger.warning(f"ChromaDB storage failed: {e}")
            
        except Exception as e:
            logger.error(f"Conversation storage failed: {e}")
    
    def _calculate_importance_score(self, intent: str, entities: Dict[str, Any], actions: List[str]) -> float:
        """Calculate importance score for conversation"""
        base_scores = {
            'add_expense': 1.5,
            'create_group': 1.8,
            'add_friend': 1.3,
            'split_expense': 1.6,
            'create_settlement': 1.7,
            'check_balance': 1.0,
            'general_chat': 0.8
        }
        
        score = base_scores.get(intent, 1.0)
        
        # Boost score for actions performed
        if actions:
            score += len(actions) * 0.2
        
        # Boost score for entities extracted
        if entities:
            score += len(entities) * 0.1
        
        return min(score, 2.0)  # Cap at 2.0
    
    async def _update_conversation_continuity(self, user_id: str, conversation_id: str, 
                                            user_message: str, assistant_response: str,
                                            message_number: int, intent: str, entities: Dict[str, Any],
                                            pending_action: Dict[str, Any] = None):
        """Update conversation continuity for maintaining context"""
        try:
            conn = psycopg2.connect(self.postgres_url)
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            # Get existing continuity
            cursor.execute("""
                SELECT * FROM conversation_continuity
                WHERE user_id = %s AND conversation_id = %s
            """, (user_id, conversation_id))
            
            result = cursor.fetchone()
            
            message_entry = {
                'number': message_number,
                'user': user_message,
                'assistant': assistant_response,
                'intent': intent,
                'entities': entities,
                'timestamp': datetime.now().isoformat()
            }
            
            if result:
                # Update existing
                message_history = result['message_history'] or []
                message_history.append(message_entry)
                
                # Keep only last 15 messages
                message_history = message_history[-15:]
                
                # Update active topics
                active_topics = result['active_topics'] or []
                if intent not in ['general_chat', 'check_balance']:
                    if intent not in active_topics:
                        active_topics.append(intent)
                    active_topics = active_topics[-5:]  # Keep last 5 topics
                
                # Update user preferences
                user_preferences = result['user_preferences'] or {}
                if entities.get('friend_name'):
                    friends = user_preferences.get('frequent_friends', [])
                    if entities['friend_name'] not in friends:
                        friends.append(entities['friend_name'])
                    user_preferences['frequent_friends'] = friends[-10:]
                
                # Update pending actions
                pending_actions = result.get('pending_actions', []) or []
                if pending_action:
                    pending_actions = [pending_action]  # Replace with new pending action
                else:
                    pending_actions = []  # Clear pending actions if none
                
                cursor.execute("""
                    UPDATE conversation_continuity
                    SET message_history = %s, active_topics = %s, user_preferences = %s,
                        pending_actions = %s, last_interaction = %s, message_count = %s
                    WHERE user_id = %s AND conversation_id = %s
                """, (
                    json.dumps(message_history), json.dumps(active_topics),
                    json.dumps(user_preferences), json.dumps(pending_actions), 
                    datetime.now(), message_number, user_id, conversation_id
                ))
            else:
                # Create new
                cursor.execute("""
                    INSERT INTO conversation_continuity
                    (user_id, conversation_id, message_history, context_summary, 
                     user_preferences, active_topics, pending_actions, last_interaction, message_count)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                """, (
                    user_id, conversation_id, json.dumps([message_entry]),
                    f"Conversation started with {intent}", json.dumps({}),
                    json.dumps([intent] if intent != 'general_chat' else []),
                    json.dumps([pending_action] if pending_action else []),
                    datetime.now(), message_number
                ))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            logger.error(f"Conversation continuity update failed: {e}")
    
    async def _store_conversation_graph(self, user_id: str, conversation_id: str, 
                                      user_message: str, assistant_response: str, 
                                      entities: Dict[str, Any]):
        """Store conversation in Neo4j for relationship understanding"""
        if not self.graph_driver:
            return
            
        try:
            with self.graph_driver.session() as session:
                # Create or update user node
                session.run("""
                    MERGE (u:User {id: $user_id})
                    SET u.last_activity = datetime()
                """, user_id=user_id)
                
                # Create conversation node
                session.run("""
                    CREATE (c:Conversation {
                        id: $conversation_id,
                        user_message: $user_message,
                        assistant_response: $assistant_response,
                        timestamp: datetime()
                    })
                """, 
                conversation_id=f"{conversation_id}_{int(datetime.now().timestamp())}",
                user_message=user_message,
                assistant_response=assistant_response)
                
                # Link user to conversation
                session.run("""
                    MATCH (u:User {id: $user_id})
                    MATCH (c:Conversation {id: $conversation_id})
                    CREATE (u)-[:HAD_CONVERSATION]->(c)
                """, user_id=user_id, conversation_id=f"{conversation_id}_{int(datetime.now().timestamp())}")
                
                # Create entity relationships
                for entity_type, entity_value in entities.items():
                    if entity_value and isinstance(entity_value, str):
                        session.run("""
                            MERGE (e:Entity {name: $entity_name, type: $entity_type})
                            WITH e
                            MATCH (c:Conversation {id: $conversation_id})
                            CREATE (c)-[:MENTIONS]->(e)
                        """, 
                        entity_name=entity_value,
                        entity_type=entity_type,
                        conversation_id=f"{conversation_id}_{int(datetime.now().timestamp())}")
                
        except Exception as e:
            logger.error(f"Graph storage failed: {e}")


class DatabaseOperations:
    """Database operations for the world-class agent"""
    
    def __init__(self, postgres_url: str):
        self.postgres_url = postgres_url
    
    async def add_expense(self, user_id: str, amount: float, description: str, 
                        category: str = 'Other', title: str = None) -> Dict[str, Any]:
        """Add expense to database with all required fields"""
        try:
            conn = psycopg2.connect(self.postgres_url)
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            # Use description as title if title not provided
            expense_title = title or description or 'Expense'
            expense_description = description or 'No description provided'
            expense_category = category or 'Other'
            
            # Insert expense with all required fields
            cursor.execute("""
                INSERT INTO expenses (user_id, title, description, amount, category, created_at)
                VALUES (%s, %s, %s, %s, %s, %s)
                RETURNING id, title, description, amount, category, created_at
            """, (user_id, expense_title, expense_description, amount, expense_category, datetime.now()))
            
            result = cursor.fetchone()
            conn.commit()
            conn.close()
            
            return {
                'success': True,
                'data': {
                    'expense_id': result['id'],
                    'title': result['title'],
                    'description': result['description'],
                    'amount': result['amount'],
                    'category': result['category'],
                    'created_at': result['created_at'].isoformat()
                }
            }
            
        except Exception as e:
            logger.error(f"Add expense failed: {e}")
            return {'success': False, 'error': str(e)}
    
    async def create_group(self, user_id: str, group_name: str, description: str = None) -> Dict[str, Any]:
        """Create a new group using expense_groups table"""
        try:
            conn = psycopg2.connect(self.postgres_url)
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            # Insert group into expense_groups table
            cursor.execute("""
                INSERT INTO expense_groups (name, description, creator_id, created_at)
                VALUES (%s, %s, %s, %s)
                RETURNING id, name, description, created_at
            """, (group_name, description or f'Group created by user', user_id, datetime.now()))
            
            group_result = cursor.fetchone()
            
            # Add creator as member
            cursor.execute("""
                INSERT INTO group_members (group_id, user_id, role, joined_at)
                VALUES (%s, %s, %s, %s)
            """, (group_result['id'], user_id, 'admin', datetime.now()))
            
            conn.commit()
            conn.close()
            
            return {
                'success': True,
                'data': {
                    'group_id': group_result['id'],
                    'name': group_result['name'],
                    'description': group_result['description'],
                    'created_at': group_result['created_at'].isoformat(),
                    'role': 'admin'
                }
            }
            
        except Exception as e:
            logger.error(f"Create group failed: {e}")
            return {'success': False, 'error': str(e)}
    
    async def get_user_groups(self, user_id: str) -> List[Dict[str, Any]]:
        """Get user's groups"""
        try:
            conn = psycopg2.connect(self.postgres_url)
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            cursor.execute("""
                SELECT g.id, g.name, g.description, gm.role,
                       COUNT(gm2.user_id) as member_count
                FROM expense_groups g
                JOIN group_members gm ON g.id = gm.group_id
                LEFT JOIN group_members gm2 ON g.id = gm2.group_id
                WHERE gm.user_id = %s AND g.active = TRUE
                GROUP BY g.id, g.name, g.description, gm.role
                ORDER BY g.created_at DESC
            """, (user_id,))
            
            results = cursor.fetchall()
            conn.close()
            
            return [dict(result) for result in results]
            
        except Exception as e:
            logger.error(f"Get user groups failed: {e}")
            return []
    
    async def add_friend_to_group(self, user_id: str, friend_identifier: str, group_name: str) -> Dict[str, Any]:
        """Add friend to group"""
        try:
            conn = psycopg2.connect(self.postgres_url)
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            # Find friend by username or email
            cursor.execute("""
                SELECT user_id FROM users 
                WHERE username = %s OR email = %s
            """, (friend_identifier, friend_identifier))
            
            friend = cursor.fetchone()
            if not friend:
                return {'success': False, 'error': 'Friend not found'}
            
            friend_id = friend['user_id']
            
            # Find group by name that user is admin of
            cursor.execute("""
                SELECT g.id FROM expense_groups g
                JOIN group_members gm ON g.id = gm.group_id
                WHERE g.name = %s AND gm.user_id = %s AND gm.role = 'admin' AND g.active = TRUE
            """, (group_name, user_id))
            
            group = cursor.fetchone()
            if not group:
                return {'success': False, 'error': 'Group not found or no admin access'}
            
            # Add friend to group
            cursor.execute("""
                INSERT INTO group_members (group_id, user_id, role, joined_at)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (group_id, user_id) DO NOTHING
            """, (group['id'], friend_id, 'member', datetime.now()))
            
            conn.commit()
            conn.close()
            
            return {
                'success': True,
                'data': {
                    'group_name': group_name,
                    'friend_added': friend_identifier
                }
            }
            
        except Exception as e:
            logger.error(f"Add friend to group failed: {e}")
            return {'success': False, 'error': str(e)}
    
    async def create_split_expense(self, user_id: str, group_id: str, amount: float, 
                                 title: str, description: str, category: str = 'Other',
                                 split_type: str = 'equal') -> Dict[str, Any]:
        """Create split expense using correct schema with all required fields"""
        try:
            conn = psycopg2.connect(self.postgres_url)
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            # Get group members from correct table
            cursor.execute("""
                SELECT u.id as user_id, u.username, u.full_name, g.name as group_name
                FROM group_members gm
                JOIN users u ON gm.user_id = u.id
                JOIN expense_groups g ON gm.group_id = g.id
                WHERE gm.group_id = %s AND gm.status = 'active' AND g.active = TRUE
            """, (group_id,))
            
            members = cursor.fetchall()
            if not members:
                return {'success': False, 'error': 'No active group members found'}
            
            member_count = len(members)
            per_person = amount / member_count
            
            # Create group expense with all required fields
            cursor.execute("""
                INSERT INTO group_expenses (group_id, created_by, title, description, 
                                          amount, category, created_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                RETURNING id
            """, (group_id, user_id, title, description, amount, category, datetime.now()))
            
            expense_id = cursor.fetchone()['id']
            
            # Create individual splits
            for member in members:
                cursor.execute("""
                    INSERT INTO expense_splits (expense_id, user_id, amount, status, split_type)
                    VALUES (%s, %s, %s, %s, %s)
                """, (expense_id, member['user_id'], per_person, 'pending', split_type))
            
            conn.commit()
            conn.close()
            
            return {
                'success': True,
                'data': {
                    'expense_id': expense_id,
                    'group_name': members[0]['group_name'],
                    'title': title,
                    'description': description,
                    'category': category,
                    'per_person': per_person,
                    'split_type': split_type,
                    'members': [m['username'] or m['full_name'] for m in members],
                    'total_amount': amount,
                    'member_count': member_count
                }
            }
            
        except Exception as e:
            logger.error(f"Create split expense failed: {e}")
            return {'success': False, 'error': str(e)}
    
    async def create_split_expense_with_members(self, user_id: str, members: List[str], amount: float, description: str) -> Dict[str, Any]:
        """Create split expense with specific members"""
        # This would require more complex logic to handle splitting with specific people
        # For now, redirect to group-based splitting
        return {'success': False, 'error': 'Direct member splitting not yet implemented. Please use groups.'}
    
    async def create_settlement_request(self, user_id: str, recipient_identifier: str, amount: float) -> Dict[str, Any]:
        """Create settlement request"""
        try:
            conn = psycopg2.connect(self.postgres_url)
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            # Find recipient
            cursor.execute("""
                SELECT user_id, username FROM users 
                WHERE username = %s OR email = %s
            """, (recipient_identifier, recipient_identifier))
            
            recipient = cursor.fetchone()
            if not recipient:
                return {'success': False, 'error': 'Recipient not found'}
            
            # Create settlement request
            cursor.execute("""
                INSERT INTO settlement_requests (from_user_id, to_user_id, amount, status, created_at)
                VALUES (%s, %s, %s, %s, %s)
                RETURNING id, amount, created_at
            """, (user_id, recipient['user_id'], amount, 'pending', datetime.now()))
            
            result = cursor.fetchone()
            conn.commit()
            conn.close()
            
            return {
                'success': True,
                'data': {
                    'settlement_id': result['id'],
                    'recipient': recipient['username'],
                    'amount': result['amount'],
                    'status': 'pending',
                    'created_at': result['created_at'].isoformat()
                }
            }
            
        except Exception as e:
            logger.error(f"Create settlement request failed: {e}")
            return {'success': False, 'error': str(e)}
    
    async def get_balance_with_person(self, user_id: str, person_identifier: str) -> Dict[str, Any]:
        """Get balance with specific person"""
        try:
            conn = psycopg2.connect(self.postgres_url)
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            # Find person
            cursor.execute("""
                SELECT user_id FROM users 
                WHERE username = %s OR email = %s
            """, (person_identifier, person_identifier))
            
            person = cursor.fetchone()
            if not person:
                return {'success': False, 'error': 'Person not found'}
            
            # Calculate balance (simplified)
            cursor.execute("""
                SELECT COALESCE(SUM(amount), 0) as balance
                FROM settlement_requests
                WHERE (from_user_id = %s AND to_user_id = %s)
                   OR (from_user_id = %s AND to_user_id = %s)
            """, (user_id, person['user_id'], person['user_id'], user_id))
            
            result = cursor.fetchone()
            conn.close()
            
            return {
                'success': True,
                'balance': result['balance'] or 0
            }
            
        except Exception as e:
            logger.error(f"Get balance with person failed: {e}")
            return {'success': False, 'error': str(e)}
    
    async def get_comprehensive_balance(self, user_id: str) -> Dict[str, Any]:
        """Get comprehensive balance information"""
        try:
            conn = psycopg2.connect(self.postgres_url)
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            # Get group balances
            cursor.execute("""
                SELECT g.name, COALESCE(SUM(es.amount), 0) as balance
                FROM groups g
                JOIN group_members gm ON g.id = gm.group_id
                LEFT JOIN expenses e ON g.id = e.group_id
                LEFT JOIN expense_splits es ON e.id = es.expense_id AND es.user_id = %s
                WHERE gm.user_id = %s
                GROUP BY g.id, g.name
            """, (user_id, user_id))
            
            group_balances = cursor.fetchall()
            
            # Get pending settlements
            cursor.execute("""
                SELECT sr.amount, u.username as recipient, sr.status
                FROM settlement_requests sr
                JOIN users u ON sr.to_user_id = u.user_id
                WHERE sr.from_user_id = %s AND sr.status = 'pending'
                ORDER BY sr.created_at DESC
                LIMIT 10
            """, (user_id,))
            
            settlements = cursor.fetchall()
            
            # Get recent expenses
            cursor.execute("""
                SELECT amount, description, created_at
                FROM expenses
                WHERE user_id = %s
                ORDER BY created_at DESC
                LIMIT 10
            """, (user_id,))
            
            expenses = cursor.fetchall()
            
            conn.close()
            
            # Calculate total balance
            total_balance = sum(g['balance'] for g in group_balances)
            
            return {
                'success': True,
                'data': {
                    'total_balance': total_balance,
                    'group_balances': [dict(g) for g in group_balances],
                    'pending_settlements': [dict(s) for s in settlements],
                    'recent_expenses': [dict(e) for e in expenses]
                }
            }
            
        except Exception as e:
            logger.error(f"Get comprehensive balance failed: {e}")
            return {'success': False, 'error': str(e)}


# Global agent instance
world_class_agent: Optional[WorldClassAgent] = None

def get_world_class_agent(openai_key: str, postgres_url: str, 
                         neo4j_uri: str = None, neo4j_user: str = None, 
                         neo4j_password: str = None) -> WorldClassAgent:
    """Get global world-class agent instance"""
    global world_class_agent
    if world_class_agent is None:
        world_class_agent = WorldClassAgent(
            openai_key, postgres_url, neo4j_uri, neo4j_user, neo4j_password
        )
    return world_class_agent