"""
Advanced Vector DB with RAG 2.0 for FinVoice
Neon Postgres + pgvector with hybrid search capabilities
"""

import os
import json
import logging
import asyncio
from typing import Dict, List, Any, Optional, Tuple
import numpy as np
from datetime import datetime
import psycopg2
from psycopg2.extras import RealDictCursor
import openai
from openai import OpenAI
from sentence_transformers import SentenceTransformer
import tiktoken
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.feature_extraction.text import TfidfVectorizer
import pickle
import redis

from models.database import get_db_manager

logger = logging.getLogger(__name__)

class AdvancedVectorRAG:
    """Advanced RAG 2.0 system with hybrid search"""
    
    def __init__(self, openai_key: str, neon_connection_string: str = None):
        self.openai_client = OpenAI(api_key=openai_key)
        self.db_manager = get_db_manager()
        
        # Neon Postgres connection
        self.neon_conn_string = neon_connection_string or os.getenv('NEON_DATABASE_URL')
        
        # Initialize embedding models
        self.sentence_transformer = SentenceTransformer('all-MiniLM-L6-v2')
        self.tfidf_vectorizer = TfidfVectorizer(max_features=5000, stop_words='english')
        
        # Redis for caching
        self.redis_client = redis.Redis(
            host=os.getenv('REDIS_HOST', 'localhost'),
            port=int(os.getenv('REDIS_PORT', 6379)),
            db=0,
            decode_responses=True
        )
        
        # Initialize database schema
        self._setup_vector_schema()
        
        # Tokenizer for chunk optimization
        self.tokenizer = tiktoken.get_encoding("cl100k_base")
        
        logger.info("Advanced Vector RAG 2.0 system initialized")
    
    def _setup_vector_schema(self):
        """Setup pgvector schema in Neon Postgres"""
        try:
            conn = psycopg2.connect(self.neon_conn_string)
            cursor = conn.cursor()
            
            # Enable pgvector extension
            cursor.execute("CREATE EXTENSION IF NOT EXISTS vector;")
            
            # Create vector tables
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS document_embeddings (
                    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                    document_id VARCHAR(255) NOT NULL,
                    content TEXT NOT NULL,
                    embedding vector(384),
                    metadata JSONB,
                    document_type VARCHAR(100),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            
            # Create indexes for fast similarity search
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_document_embeddings_vector 
                ON document_embeddings USING ivfflat (embedding vector_cosine_ops)
                WITH (lists = 100);
            """)
            
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_document_embeddings_type 
                ON document_embeddings(document_type);
            """)
            
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_document_embeddings_metadata 
                ON document_embeddings USING gin(metadata);
            """)
            
            # Create user context vectors table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS user_context_vectors (
                    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                    user_id UUID NOT NULL,
                    context_type VARCHAR(100) NOT NULL,
                    content TEXT NOT NULL,
                    embedding vector(384),
                    metadata JSONB,
                    relevance_score FLOAT DEFAULT 1.0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_user_context_vectors_user_id 
                ON user_context_vectors(user_id);
            """)
            
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_user_context_vectors_vector 
                ON user_context_vectors USING ivfflat (embedding vector_cosine_ops)
                WITH (lists = 100);
            """)
            
            # Create conversation memory table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS conversation_memory (
                    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                    user_id UUID NOT NULL,
                    conversation_id VARCHAR(255),
                    message_content TEXT NOT NULL,
                    response_content TEXT,
                    embedding vector(384),
                    context_data JSONB,
                    importance_score FLOAT DEFAULT 1.0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_conversation_memory_user_id 
                ON conversation_memory(user_id, created_at DESC);
            """)
            
            conn.commit()
            conn.close()
            
            logger.info("Vector database schema setup completed")
            
        except Exception as e:
            logger.error(f"Vector schema setup failed: {e}")
            raise
    
    async def embed_document(self, document_id: str, content: str, 
                           document_type: str, metadata: Dict[str, Any] = None) -> Dict[str, Any]:
        """Embed and store document with chunking"""
        try:
            # Chunk document intelligently
            chunks = self._intelligent_chunk(content)
            
            conn = psycopg2.connect(self.neon_conn_string)
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            embedded_chunks = []
            
            for i, chunk in enumerate(chunks):
                # Generate embeddings
                sentence_embedding = self.sentence_transformer.encode(chunk['content'])
                
                # Store in database
                chunk_id = f"{document_id}_chunk_{i}"
                chunk_metadata = {
                    **(metadata or {}),
                    'chunk_index': i,
                    'chunk_length': len(chunk['content']),
                    'token_count': len(self.tokenizer.encode(chunk['content']))
                }
                
                cursor.execute("""
                    INSERT INTO document_embeddings 
                    (document_id, content, embedding, metadata, document_type)
                    VALUES (%s, %s, %s, %s, %s)
                    RETURNING id
                """, (
                    chunk_id,
                    chunk['content'],
                    sentence_embedding.tolist(),
                    json.dumps(chunk_metadata),
                    document_type
                ))
                
                result = cursor.fetchone()
                embedded_chunks.append({
                    'chunk_id': chunk_id,
                    'db_id': result['id'],
                    'content_preview': chunk['content'][:100] + '...'
                })
            
            conn.commit()
            conn.close()
            
            # Cache document metadata
            self.redis_client.setex(
                f"doc_meta:{document_id}",
                3600,  # 1 hour
                json.dumps({
                    'chunks_count': len(chunks),
                    'document_type': document_type,
                    'created_at': datetime.now().isoformat()
                })
            )
            
            return {
                'success': True,
                'document_id': document_id,
                'chunks_created': len(embedded_chunks),
                'chunks': embedded_chunks
            }
            
        except Exception as e:
            logger.error(f"Document embedding failed: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def _intelligent_chunk(self, content: str, max_chunk_size: int = 512) -> List[Dict[str, Any]]:
        """Intelligent text chunking with overlap"""
        try:
            # Tokenize content
            tokens = self.tokenizer.encode(content)
            
            if len(tokens) <= max_chunk_size:
                return [{
                    'content': content,
                    'start_token': 0,
                    'end_token': len(tokens)
                }]
            
            chunks = []
            overlap_size = max_chunk_size // 4  # 25% overlap
            
            for i in range(0, len(tokens), max_chunk_size - overlap_size):
                chunk_tokens = tokens[i:i + max_chunk_size]
                chunk_text = self.tokenizer.decode(chunk_tokens)
                
                chunks.append({
                    'content': chunk_text.strip(),
                    'start_token': i,
                    'end_token': min(i + max_chunk_size, len(tokens))
                })
            
            return chunks
            
        except Exception as e:
            logger.error(f"Text chunking failed: {e}")
            return [{'content': content, 'start_token': 0, 'end_token': 0}]
    
    async def hybrid_search(self, query: str, user_id: str = None, 
                          search_types: List[str] = None, limit: int = 10) -> Dict[str, Any]:
        """Advanced hybrid search combining semantic and lexical search"""
        try:
            # Default search types
            if search_types is None:
                search_types = ['documents', 'user_context', 'conversation_memory']
            
            # Generate query embedding
            query_embedding = self.sentence_transformer.encode(query)
            
            results = {
                'query': query,
                'results': [],
                'search_metadata': {}
            }
            
            conn = psycopg2.connect(self.neon_conn_string)
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            # 1. Semantic search in documents
            if 'documents' in search_types:
                doc_results = await self._semantic_document_search(
                    cursor, query_embedding, limit // 2
                )
                results['results'].extend(doc_results)
            
            # 2. User context search
            if 'user_context' in search_types and user_id:
                context_results = await self._user_context_search(
                    cursor, query_embedding, user_id, limit // 3
                )
                results['results'].extend(context_results)
            
            # 3. Conversation memory search
            if 'conversation_memory' in search_types and user_id:
                memory_results = await self._conversation_memory_search(
                    cursor, query_embedding, user_id, limit // 3
                )
                results['results'].extend(memory_results)
            
            conn.close()
            
            # 4. Hybrid ranking with keyword matching
            results['results'] = self._hybrid_rerank(query, results['results'])
            
            # 5. Generate augmented context
            augmented_context = self._generate_augmented_context(
                query, results['results'][:5]
            )
            
            results['augmented_context'] = augmented_context
            results['search_metadata'] = {
                'total_results': len(results['results']),
                'search_types_used': search_types,
                'timestamp': datetime.now().isoformat()
            }
            
            return results
            
        except Exception as e:
            logger.error(f"Hybrid search failed: {e}")
            return {
                'query': query,
                'results': [],
                'error': str(e)
            }
    
    async def _semantic_document_search(self, cursor, query_embedding: np.ndarray, 
                                      limit: int) -> List[Dict[str, Any]]:
        """Semantic search in document embeddings"""
        try:
            cursor.execute("""
                SELECT 
                    document_id,
                    content,
                    metadata,
                    document_type,
                    1 - (embedding <=> %s) as similarity_score,
                    created_at
                FROM document_embeddings
                WHERE 1 - (embedding <=> %s) > 0.3
                ORDER BY embedding <=> %s
                LIMIT %s
            """, (query_embedding.tolist(), query_embedding.tolist(), query_embedding.tolist(), limit))
            
            results = []
            for row in cursor.fetchall():
                results.append({
                    'type': 'document',
                    'document_id': row['document_id'],
                    'content': row['content'],
                    'similarity_score': float(row['similarity_score']),
                    'metadata': row['metadata'],
                    'document_type': row['document_type'],
                    'source': 'semantic_search'
                })
            
            return results
            
        except Exception as e:
            logger.error(f"Semantic document search failed: {e}")
            return []
    
    async def _user_context_search(self, cursor, query_embedding: np.ndarray, 
                                 user_id: str, limit: int) -> List[Dict[str, Any]]:
        """Search user-specific context vectors"""
        try:
            cursor.execute("""
                SELECT 
                    context_type,
                    content,
                    metadata,
                    relevance_score,
                    1 - (embedding <=> %s) as similarity_score,
                    created_at
                FROM user_context_vectors
                WHERE user_id = %s AND 1 - (embedding <=> %s) > 0.25
                ORDER BY (1 - (embedding <=> %s)) * relevance_score DESC
                LIMIT %s
            """, (query_embedding.tolist(), user_id, query_embedding.tolist(), query_embedding.tolist(), limit))
            
            results = []
            for row in cursor.fetchall():
                results.append({
                    'type': 'user_context',
                    'context_type': row['context_type'],
                    'content': row['content'],
                    'similarity_score': float(row['similarity_score']),
                    'relevance_score': float(row['relevance_score']),
                    'metadata': row['metadata'],
                    'source': 'user_context'
                })
            
            return results
            
        except Exception as e:
            logger.error(f"User context search failed: {e}")
            return []
    
    async def _conversation_memory_search(self, cursor, query_embedding: np.ndarray, 
                                        user_id: str, limit: int) -> List[Dict[str, Any]]:
        """Search conversation memory"""
        try:
            cursor.execute("""
                SELECT 
                    message_content,
                    response_content,
                    context_data,
                    importance_score,
                    1 - (embedding <=> %s) as similarity_score,
                    created_at
                FROM conversation_memory
                WHERE user_id = %s AND 1 - (embedding <=> %s) > 0.2
                ORDER BY (1 - (embedding <=> %s)) * importance_score DESC
                LIMIT %s
            """, (query_embedding.tolist(), user_id, query_embedding.tolist(), query_embedding.tolist(), limit))
            
            results = []
            for row in cursor.fetchall():
                results.append({
                    'type': 'conversation_memory',
                    'message_content': row['message_content'],
                    'response_content': row['response_content'],
                    'similarity_score': float(row['similarity_score']),
                    'importance_score': float(row['importance_score']),
                    'context_data': row['context_data'],
                    'created_at': row['created_at'].isoformat(),
                    'source': 'conversation_memory'
                })
            
            return results
            
        except Exception as e:
            logger.error(f"Conversation memory search failed: {e}")
            return []
    
    def _hybrid_rerank(self, query: str, results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Rerank results using hybrid approach"""
        try:
            if not results:
                return results
            
            # Extract content for TF-IDF
            contents = []
            for result in results:
                content = result.get('content', '')
                if not content:
                    content = result.get('message_content', '') + ' ' + result.get('response_content', '')
                contents.append(content)
            
            # Add query to corpus for TF-IDF
            corpus = [query] + contents
            
            # Compute TF-IDF scores
            try:
                tfidf_matrix = self.tfidf_vectorizer.fit_transform(corpus)
                query_tfidf = tfidf_matrix[0:1]
                doc_tfidf = tfidf_matrix[1:]
                
                # Calculate TF-IDF similarities
                tfidf_similarities = cosine_similarity(query_tfidf, doc_tfidf)[0]
            except:
                # Fallback if TF-IDF fails
                tfidf_similarities = [0.0] * len(results)
            
            # Combine semantic and lexical scores
            for i, result in enumerate(results):
                semantic_score = result.get('similarity_score', 0)
                lexical_score = tfidf_similarities[i] if i < len(tfidf_similarities) else 0
                
                # Weighted combination (70% semantic, 30% lexical)
                hybrid_score = 0.7 * semantic_score + 0.3 * lexical_score
                
                # Apply relevance boost for user context
                if result.get('relevance_score'):
                    hybrid_score *= result['relevance_score']
                
                # Apply importance boost for conversation memory
                if result.get('importance_score'):
                    hybrid_score *= result['importance_score']
                
                result['hybrid_score'] = hybrid_score
            
            # Sort by hybrid score
            results.sort(key=lambda x: x.get('hybrid_score', 0), reverse=True)
            
            return results
            
        except Exception as e:
            logger.error(f"Hybrid reranking failed: {e}")
            return results
    
    def _generate_augmented_context(self, query: str, top_results: List[Dict[str, Any]]) -> str:
        """Generate augmented context for RAG"""
        try:
            context_parts = []
            
            context_parts.append(f"User Query: {query}\n")
            context_parts.append("Relevant Information:")
            
            for i, result in enumerate(top_results, 1):
                content = result.get('content', '')
                if not content:
                    content = result.get('message_content', '') + ' ' + result.get('response_content', '')
                
                source_type = result.get('type', 'unknown')
                score = result.get('hybrid_score', result.get('similarity_score', 0))
                
                context_parts.append(f"\n{i}. [{source_type.upper()}] (Score: {score:.3f})")
                context_parts.append(content[:300] + ('...' if len(content) > 300 else ''))
            
            return '\n'.join(context_parts)
            
        except Exception as e:
            logger.error(f"Context generation failed: {e}")
            return f"User Query: {query}\n\nNo relevant context found."
    
    async def store_user_context(self, user_id: str, context_type: str, 
                               content: str, metadata: Dict[str, Any] = None,
                               relevance_score: float = 1.0) -> Dict[str, Any]:
        """Store user-specific context"""
        try:
            # Generate embedding
            embedding = self.sentence_transformer.encode(content)
            
            conn = psycopg2.connect(self.neon_conn_string)
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            cursor.execute("""
                INSERT INTO user_context_vectors 
                (user_id, context_type, content, embedding, metadata, relevance_score)
                VALUES (%s, %s, %s, %s, %s, %s)
                RETURNING id
            """, (
                user_id,
                context_type,
                content,
                embedding.tolist(),
                json.dumps(metadata or {}),
                relevance_score
            ))
            
            result = cursor.fetchone()
            conn.commit()
            conn.close()
            
            return {
                'success': True,
                'context_id': result['id']
            }
            
        except Exception as e:
            logger.error(f"User context storage failed: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    async def store_conversation_memory(self, user_id: str, message: str, response: str,
                                      context_data: Dict[str, Any] = None,
                                      importance_score: float = 1.0) -> Dict[str, Any]:
        """Store conversation in memory with embedding"""
        try:
            # Combine message and response for embedding
            combined_content = f"User: {message}\nAssistant: {response}"
            embedding = self.sentence_transformer.encode(combined_content)
            
            conn = psycopg2.connect(self.neon_conn_string)
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            cursor.execute("""
                INSERT INTO conversation_memory
                (user_id, message_content, response_content, embedding, context_data, importance_score)
                VALUES (%s, %s, %s, %s, %s, %s)
                RETURNING id
            """, (
                user_id,
                message,
                response,
                embedding.tolist(),
                json.dumps(context_data or {}),
                importance_score
            ))
            
            result = cursor.fetchone()
            conn.commit()
            conn.close()
            
            return {
                'success': True,
                'memory_id': result['id']
            }
            
        except Exception as e:
            logger.error(f"Conversation memory storage failed: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    async def enhanced_rag_response(self, query: str, user_id: str = None,
                                  system_prompt: str = None) -> Dict[str, Any]:
        """Generate enhanced RAG response using OpenAI"""
        try:
            # Perform hybrid search
            search_results = await self.hybrid_search(
                query, user_id, limit=8
            )
            
            augmented_context = search_results['augmented_context']
            
            # Default system prompt
            if not system_prompt:
                system_prompt = """You are FinVoice, an AI-powered voice commerce assistant. 
                Use the provided context to give accurate, helpful responses about commerce, 
                finance, and group expenses. If the context doesn't contain relevant information, 
                say so clearly."""
            
            # Generate response using OpenAI
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"Context:\n{augmented_context}\n\nUser Question: {query}"}
            ]
            
            response = self.openai_client.chat.completions.create(
                model="gpt-4",
                messages=messages,
                max_tokens=500,
                temperature=0.3
            )
            
            ai_response = response.choices[0].message.content
            
            # Store conversation in memory
            if user_id:
                await self.store_conversation_memory(
                    user_id, query, ai_response, 
                    {'search_results_count': len(search_results['results'])}
                )
            
            return {
                'success': True,
                'response': ai_response,
                'context_used': augmented_context,
                'sources': search_results['results'][:3],  # Top 3 sources
                'search_metadata': search_results['search_metadata']
            }
            
        except Exception as e:
            logger.error(f"Enhanced RAG response failed: {e}")
            return {
                'success': False,
                'response': "I encountered an error processing your request.",
                'error': str(e)
            }

# Global RAG instance
advanced_rag: Optional[AdvancedVectorRAG] = None

def get_advanced_rag(openai_key: str, neon_connection_string: str = None) -> AdvancedVectorRAG:
    """Get global advanced RAG instance"""
    global advanced_rag
    if advanced_rag is None:
        advanced_rag = AdvancedVectorRAG(openai_key, neon_connection_string)
    return advanced_rag