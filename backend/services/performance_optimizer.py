"""
Performance Optimization Service for World-Class Agent
Implements caching, connection pooling, and response optimization
"""

import os
import json
import logging
import asyncio
import hashlib
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Union
import redis
import psycopg2
from psycopg2 import pool
import pickle
import time
from functools import wraps, lru_cache
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading

logger = logging.getLogger(__name__)

class PerformanceOptimizer:
    """Performance optimization service for fast responses"""
    
    def __init__(self, postgres_url: str, redis_host: str = 'localhost', redis_port: int = 6379):
        self.postgres_url = postgres_url
        
        # Redis for caching
        try:
            self.redis_client = redis.Redis(
                host=redis_host,
                port=redis_port,
                db=0,
                decode_responses=False,
                socket_connect_timeout=1,
                socket_timeout=1
            )
            self.redis_client.ping()
            logger.info("Redis cache initialized for performance optimization")
        except Exception as e:
            logger.warning(f"Redis not available: {e}")
            self.redis_client = None
        
        # Connection pooling for PostgreSQL
        try:
            self.connection_pool = psycopg2.pool.ThreadedConnectionPool(
                1, 20,  # min and max connections
                self.postgres_url,
                options="-c default_transaction_isolation=serializable"
            )
            logger.info("PostgreSQL connection pool initialized")
        except Exception as e:
            logger.error(f"Connection pool initialization failed: {e}")
            self.connection_pool = None
        
        # Thread pool for parallel operations
        self.thread_pool = ThreadPoolExecutor(max_workers=10)
        
        # In-memory caches
        self.user_context_cache = {}  # LRU cache for user contexts
        self.intent_cache = {}  # Cache for intent classification
        self.embedding_cache = {}  # Cache for embeddings
        
        # Cache configuration
        self.cache_ttl = {
            'user_context': 300,  # 5 minutes
            'intent_classification': 1800,  # 30 minutes
            'embeddings': 3600,  # 1 hour
            'conversation_context': 900,  # 15 minutes
            'database_queries': 60,  # 1 minute
        }
        
        # Performance metrics
        self.metrics = {
            'cache_hits': 0,
            'cache_misses': 0,
            'response_times': [],
            'database_query_times': [],
            'embedding_times': []
        }
        
        logger.info("Performance optimizer initialized")
    
    def cache_key(self, prefix: str, *args) -> str:
        """Generate cache key from arguments"""
        key_data = f"{prefix}:{':'.join(str(arg) for arg in args)}"
        return hashlib.md5(key_data.encode()).hexdigest()
    
    def get_from_cache(self, cache_type: str, key: str) -> Optional[Any]:
        """Get data from appropriate cache"""
        cache_key = f"{cache_type}:{key}"
        
        # Try Redis first
        if self.redis_client:
            try:
                data = self.redis_client.get(cache_key)
                if data:
                    self.metrics['cache_hits'] += 1
                    return pickle.loads(data)
            except Exception as e:
                logger.warning(f"Redis get failed: {e}")
        
        # Try in-memory cache
        memory_cache = getattr(self, f"{cache_type}_cache", {})
        if key in memory_cache:
            entry = memory_cache[key]
            if entry['expires'] > time.time():
                self.metrics['cache_hits'] += 1
                return entry['data']
            else:
                # Remove expired entry
                del memory_cache[key]
        
        self.metrics['cache_misses'] += 1
        return None
    
    def set_cache(self, cache_type: str, key: str, data: Any, ttl: Optional[int] = None) -> bool:
        """Set data in appropriate cache"""
        if ttl is None:
            ttl = self.cache_ttl.get(cache_type, 300)
        
        cache_key = f"{cache_type}:{key}"
        
        # Set in Redis
        if self.redis_client:
            try:
                self.redis_client.setex(cache_key, ttl, pickle.dumps(data))
            except Exception as e:
                logger.warning(f"Redis set failed: {e}")
        
        # Set in memory cache
        memory_cache = getattr(self, f"{cache_type}_cache", {})
        memory_cache[key] = {
            'data': data,
            'expires': time.time() + ttl
        }
        
        return True
    
    def get_connection(self):
        """Get database connection from pool"""
        if self.connection_pool:
            try:
                return self.connection_pool.getconn()
            except Exception as e:
                logger.error(f"Failed to get connection from pool: {e}")
        
        # Fallback to direct connection
        try:
            return psycopg2.connect(self.postgres_url)
        except Exception as e:
            logger.error(f"Direct connection failed: {e}")
            return None
    
    def return_connection(self, conn):
        """Return connection to pool"""
        if self.connection_pool:
            try:
                self.connection_pool.putconn(conn)
                return
            except Exception as e:
                logger.warning(f"Failed to return connection to pool: {e}")
        
        # Close direct connection
        if conn:
            try:
                conn.close()
            except Exception:
                pass
    
    async def get_user_context_fast(self, user_id: str) -> Dict[str, Any]:
        """Get user context with caching"""
        cache_key = self.cache_key('user_context', user_id)
        
        # Check cache first
        cached_context = self.get_from_cache('user_context', cache_key)
        if cached_context:
            return cached_context
        
        # Fetch from database
        context = await self._fetch_user_context_from_db(user_id)
        
        # Cache the result
        self.set_cache('user_context', cache_key, context)
        
        return context
    
    async def _fetch_user_context_from_db(self, user_id: str) -> Dict[str, Any]:
        """Fetch user context from database"""
        start_time = time.time()
        
        conn = self.get_connection()
        if not conn:
            return {}
        
        try:
            cursor = conn.cursor()
            
            # Get user preferences and recent activity in parallel
            queries = {
                'preferences': """
                    SELECT user_preferences, active_topics, context_summary
                    FROM conversation_continuity 
                    WHERE user_id = %s 
                    ORDER BY last_interaction DESC 
                    LIMIT 1
                """,
                'recent_conversations': """
                    SELECT user_message, intent, entities, created_at
                    FROM conversation_memory_enhanced 
                    WHERE user_id = %s 
                    ORDER BY created_at DESC 
                    LIMIT 5
                """,
                'groups': """
                    SELECT g.id, g.name, COUNT(gm.user_id) as member_count
                    FROM groups g
                    JOIN group_members gm ON g.id::text = gm.group_id::text
                    WHERE g.id::text IN (
                        SELECT group_id::text FROM group_members WHERE user_id = %s
                    )
                    GROUP BY g.id, g.name
                    LIMIT 5
                """
            }
            
            context = {}
            for key, query in queries.items():
                try:
                    cursor.execute(query, (user_id,))
                    results = cursor.fetchall()
                    context[key] = [dict(row) for row in results] if results else []
                except Exception as e:
                    logger.warning(f"Query {key} failed: {e}")
                    context[key] = []
            
            conn.commit()
            
            # Process and structure the context
            processed_context = self._process_user_context(context)
            
            query_time = time.time() - start_time
            self.metrics['database_query_times'].append(query_time)
            
            return processed_context
            
        except Exception as e:
            logger.error(f"Failed to fetch user context: {e}")
            return {}
        finally:
            self.return_connection(conn)
    
    def _process_user_context(self, raw_context: Dict[str, List]) -> Dict[str, Any]:
        """Process raw context into structured format"""
        context = {
            'preferences': {},
            'recent_intents': [],
            'active_groups': [],
            'conversation_summary': ''
        }
        
        # Process preferences
        if raw_context.get('preferences'):
            pref_data = raw_context['preferences'][0]
            context['preferences'] = pref_data.get('user_preferences', {}) or {}
            context['active_topics'] = pref_data.get('active_topics', []) or []
            context['conversation_summary'] = pref_data.get('context_summary', '') or ''
        
        # Process recent conversations
        for conv in raw_context.get('recent_conversations', []):
            if conv.get('intent'):
                context['recent_intents'].append(conv['intent'])
        
        # Process groups
        context['active_groups'] = [
            {'id': group['id'], 'name': group['name'], 'members': group['member_count']}
            for group in raw_context.get('groups', [])
        ]
        
        return context
    
    async def classify_intent_fast(self, message: str, user_context: Dict[str, Any]) -> Dict[str, Any]:
        """Fast intent classification with caching"""
        # Create cache key from message and relevant context
        context_key = hashlib.md5(str(user_context.get('recent_intents', [])).encode()).hexdigest()[:8]
        cache_key = self.cache_key('intent', message.lower(), context_key)
        
        # Check cache
        cached_intent = self.get_from_cache('intent_classification', cache_key)
        if cached_intent:
            return cached_intent
        
        # Classify intent (this would use the existing logic from world_class_agent)
        intent_result = await self._classify_intent_with_ai(message, user_context)
        
        # Cache result
        self.set_cache('intent_classification', cache_key, intent_result)
        
        return intent_result
    
    async def _classify_intent_with_ai(self, message: str, user_context: Dict[str, Any]) -> Dict[str, Any]:
        """AI-based intent classification (simplified for performance)"""
        # This is a simplified version - in production, you'd use the full AI classification
        # but with optimizations like smaller models or pre-computed embeddings
        
        message_lower = message.lower()
        
        # Fast pattern matching first
        patterns = {
            'add_expense': ['add', 'spent', 'expense', 'bought', '₹'],
            'create_group': ['create', 'group', 'new group', 'make group'],
            'split_expense': ['split', 'divide', 'share'],
            'check_balance': ['balance', 'money', 'owe', 'owed'],
            'add_friend': ['add friend', 'invite', 'add to group']
        }
        
        for intent, keywords in patterns.items():
            if any(keyword in message_lower for keyword in keywords):
                return {
                    'intent': intent,
                    'confidence': 0.8,
                    'method': 'pattern_match'
                }
        
        return {
            'intent': 'general_chat',
            'confidence': 0.6,
            'method': 'default'
        }
    
    async def get_conversation_context_fast(self, user_id: str, message: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Get conversation context with optimizations"""
        cache_key = self.cache_key('conversation_context', user_id, hashlib.md5(message.encode()).hexdigest()[:8])
        
        # Check cache
        cached_context = self.get_from_cache('conversation_context', cache_key)
        if cached_context:
            return cached_context
        
        # Fetch from database with optimized query
        context = await self._fetch_conversation_context_optimized(user_id, message, limit)
        
        # Cache result
        self.set_cache('conversation_context', cache_key, context)
        
        return context
    
    async def _fetch_conversation_context_optimized(self, user_id: str, message: str, limit: int) -> List[Dict[str, Any]]:
        """Optimized conversation context retrieval"""
        conn = self.get_connection()
        if not conn:
            return []
        
        try:
            cursor = conn.cursor()
            
            # Use simpler query for better performance
            cursor.execute("""
                SELECT 
                    user_message, 
                    assistant_response, 
                    intent,
                    created_at
                FROM conversation_memory_enhanced
                WHERE user_id = %s
                ORDER BY created_at DESC
                LIMIT %s
            """, (user_id, limit))
            
            results = cursor.fetchall()
            
            return [
                {
                    'user_message': row[0],
                    'assistant_response': row[1],
                    'intent': row[2],
                    'created_at': row[3].isoformat() if row[3] else None
                }
                for row in results
            ]
            
        except Exception as e:
            logger.error(f"Failed to fetch conversation context: {e}")
            return []
        finally:
            self.return_connection(conn)
    
    def batch_database_operations(self, operations: List[Dict[str, Any]]) -> List[Any]:
        """Execute multiple database operations in parallel"""
        if not operations:
            return []
        
        futures = []
        results = []
        
        with ThreadPoolExecutor(max_workers=5) as executor:
            for op in operations:
                future = executor.submit(self._execute_database_operation, op)
                futures.append(future)
            
            for future in as_completed(futures):
                try:
                    result = future.result(timeout=5)  # 5 second timeout
                    results.append(result)
                except Exception as e:
                    logger.error(f"Database operation failed: {e}")
                    results.append({'success': False, 'error': str(e)})
        
        return results
    
    def _execute_database_operation(self, operation: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a single database operation"""
        conn = self.get_connection()
        if not conn:
            return {'success': False, 'error': 'No database connection'}
        
        try:
            cursor = conn.cursor()
            
            if operation['type'] == 'insert':
                cursor.execute(operation['query'], operation.get('params', ()))
                conn.commit()
                return {'success': True, 'affected_rows': cursor.rowcount}
            
            elif operation['type'] == 'select':
                cursor.execute(operation['query'], operation.get('params', ()))
                results = cursor.fetchall()
                return {'success': True, 'data': [dict(row) for row in results]}
            
            elif operation['type'] == 'update':
                cursor.execute(operation['query'], operation.get('params', ()))
                conn.commit()
                return {'success': True, 'affected_rows': cursor.rowcount}
            
            else:
                return {'success': False, 'error': 'Unknown operation type'}
                
        except Exception as e:
            logger.error(f"Database operation failed: {e}")
            return {'success': False, 'error': str(e)}
        finally:
            self.return_connection(conn)
    
    def get_performance_metrics(self) -> Dict[str, Any]:
        """Get performance metrics"""
        cache_hit_rate = 0
        if self.metrics['cache_hits'] + self.metrics['cache_misses'] > 0:
            cache_hit_rate = self.metrics['cache_hits'] / (self.metrics['cache_hits'] + self.metrics['cache_misses'])
        
        avg_response_time = 0
        if self.metrics['response_times']:
            avg_response_time = sum(self.metrics['response_times']) / len(self.metrics['response_times'])
        
        avg_db_time = 0
        if self.metrics['database_query_times']:
            avg_db_time = sum(self.metrics['database_query_times']) / len(self.metrics['database_query_times'])
        
        return {
            'cache_hit_rate': cache_hit_rate,
            'total_cache_hits': self.metrics['cache_hits'],
            'total_cache_misses': self.metrics['cache_misses'],
            'average_response_time': avg_response_time,
            'average_database_time': avg_db_time,
            'redis_available': self.redis_client is not None,
            'connection_pool_available': self.connection_pool is not None
        }
    
    def clear_cache(self, cache_type: str = None):
        """Clear cache (for testing or maintenance)"""
        if cache_type:
            # Clear specific cache type
            memory_cache = getattr(self, f"{cache_type}_cache", {})
            memory_cache.clear()
            
            if self.redis_client:
                pattern = f"{cache_type}:*"
                try:
                    keys = self.redis_client.keys(pattern)
                    if keys:
                        self.redis_client.delete(*keys)
                except Exception as e:
                    logger.warning(f"Failed to clear Redis cache: {e}")
        else:
            # Clear all caches
            for cache_name in ['user_context_cache', 'intent_cache', 'embedding_cache']:
                cache = getattr(self, cache_name, {})
                cache.clear()
            
            if self.redis_client:
                try:
                    self.redis_client.flushdb()
                except Exception as e:
                    logger.warning(f"Failed to flush Redis: {e}")
    
    def close(self):
        """Close connections and clean up"""
        if self.connection_pool:
            self.connection_pool.closeall()
        
        if self.thread_pool:
            self.thread_pool.shutdown(wait=True)


# Decorator for performance monitoring
def monitor_performance(func):
    """Decorator to monitor function performance"""
    @wraps(func)
    async def wrapper(*args, **kwargs):
        start_time = time.time()
        
        try:
            result = await func(*args, **kwargs)
            return result
        finally:
            execution_time = time.time() - start_time
            if hasattr(args[0], 'performance_optimizer'):
                args[0].performance_optimizer.metrics['response_times'].append(execution_time)
            logger.debug(f"{func.__name__} took {execution_time:.3f}s")
    
    return wrapper


# Global performance optimizer instance
performance_optimizer: Optional[PerformanceOptimizer] = None

def get_performance_optimizer(postgres_url: str, redis_host: str = 'localhost', 
                            redis_port: int = 6379) -> PerformanceOptimizer:
    """Get global performance optimizer instance"""
    global performance_optimizer
    if performance_optimizer is None:
        performance_optimizer = PerformanceOptimizer(postgres_url, redis_host, redis_port)
    return performance_optimizer