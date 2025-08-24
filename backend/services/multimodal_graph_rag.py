"""
Advanced Multimodal Graph RAG System for FinVoice
Combines Neo4j graph storage + pgvector + multimodal understanding
"""

import os
import json
import logging
import asyncio
import base64
from typing import Dict, List, Any, Optional, Tuple, Union
import numpy as np
from datetime import datetime
import psycopg2
from psycopg2.extras import RealDictCursor
from neo4j import GraphDatabase
import openai
from openai import OpenAI
from sentence_transformers import SentenceTransformer
import tiktoken
from PIL import Image
import io
import requests
from sklearn.metrics.pairwise import cosine_similarity
import redis
import pickle
import uuid

from models.database import get_db_manager

logger = logging.getLogger(__name__)

class MultimodalGraphRAG:
    """Advanced RAG with graph storage and multimodal understanding"""
    
    def __init__(self, openai_key: str, neo4j_uri: str = None, neo4j_user: str = None, neo4j_password: str = None):
        self.openai_client = OpenAI(api_key=openai_key)
        self.db_manager = get_db_manager()
        
        # Neo4j connection
        self.neo4j_uri = neo4j_uri or os.getenv('NEO4J_URI', 'neo4j://127.0.0.1:7687')
        self.neo4j_user = neo4j_user or os.getenv('NEO4J_USER', 'neo4j')
        self.neo4j_password = neo4j_password or os.getenv('NEO4J_PASSWORD', 'password')
        
        try:
            self.graph_driver = GraphDatabase.driver(
                self.neo4j_uri, 
                auth=(self.neo4j_user, self.neo4j_password)
            )
            self._setup_graph_schema()
        except Exception as e:
            logger.warning(f"Neo4j not available, using fallback: {e}")
            self.graph_driver = None
        
        # Neon Postgres for vector storage
        self.neon_conn_string = os.getenv('NEON_DATABASE_URL')
        
        # Embedding models
        self.text_encoder = SentenceTransformer('all-MiniLM-L6-v2')
        self.multimodal_encoder = SentenceTransformer('clip-ViT-B-32')
        
        # Redis for caching
        self.redis_client = redis.Redis(
            host=os.getenv('REDIS_HOST', 'localhost'),
            port=int(os.getenv('REDIS_PORT', 6379)),
            db=0,
            decode_responses=False
        )
        
        # Tokenizer
        self.tokenizer = tiktoken.get_encoding("cl100k_base")
        
        # Initialize schemas
        self._setup_vector_schema()
        
        logger.info("Multimodal Graph RAG system initialized")
    
    def _setup_graph_schema(self):
        """Setup Neo4j graph schema"""
        if not self.graph_driver:
            return
            
        try:
            with self.graph_driver.session() as session:
                # Create node types
                session.run("""
                    CREATE CONSTRAINT user_id IF NOT EXISTS 
                    FOR (u:User) REQUIRE u.id IS UNIQUE
                """)
                
                session.run("""
                    CREATE CONSTRAINT document_id IF NOT EXISTS 
                    FOR (d:Document) REQUIRE d.id IS UNIQUE
                """)
                
                session.run("""
                    CREATE CONSTRAINT concept_id IF NOT EXISTS 
                    FOR (c:Concept) REQUIRE c.id IS UNIQUE
                """)
                
                session.run("""
                    CREATE CONSTRAINT transaction_id IF NOT EXISTS 
                    FOR (t:Transaction) REQUIRE t.id IS UNIQUE
                """)
                
                # Create indexes
                session.run("CREATE INDEX user_embedding IF NOT EXISTS FOR (u:User) ON (u.embedding)")
                session.run("CREATE INDEX document_embedding IF NOT EXISTS FOR (d:Document) ON (d.embedding)")
                session.run("CREATE INDEX concept_embedding IF NOT EXISTS FOR (c:Concept) ON (c.embedding)")
                
                logger.info("Neo4j graph schema setup completed")
                
        except Exception as e:
            logger.error(f"Graph schema setup failed: {e}")
    
    def _setup_vector_schema(self):
        """Setup pgvector schema in Neon Postgres"""
        try:
            conn = psycopg2.connect(self.neon_conn_string)
            cursor = conn.cursor()
            
            # Enable pgvector extension
            cursor.execute("CREATE EXTENSION IF NOT EXISTS vector;")
            
            # Multimodal embeddings table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS multimodal_embeddings (
                    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                    content_id VARCHAR(255) NOT NULL,
                    content_type VARCHAR(50) NOT NULL,
                    modality VARCHAR(20) NOT NULL,
                    content_data TEXT,
                    image_url TEXT,
                    audio_url TEXT,
                    text_embedding vector(384),
                    image_embedding vector(512),
                    multimodal_embedding vector(512),
                    metadata JSONB,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            
            # Create specialized indexes
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_multimodal_text_embedding 
                ON multimodal_embeddings USING ivfflat (text_embedding vector_cosine_ops)
                WITH (lists = 100);
            """)
            
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_multimodal_image_embedding 
                ON multimodal_embeddings USING ivfflat (image_embedding vector_cosine_ops)
                WITH (lists = 100);
            """)
            
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_multimodal_combined_embedding 
                ON multimodal_embeddings USING ivfflat (multimodal_embedding vector_cosine_ops)
                WITH (lists = 100);
            """)
            
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_multimodal_modality 
                ON multimodal_embeddings(modality, content_type);
            """)
            
            # Knowledge graph cache table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS knowledge_graph_cache (
                    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                    query_hash VARCHAR(64) NOT NULL UNIQUE,
                    graph_data JSONB NOT NULL,
                    embedding vector(384),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    expires_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP + INTERVAL '1 hour'
                );
            """)
            
            conn.commit()
            conn.close()
            
            logger.info("Multimodal vector schema setup completed")
            
        except Exception as e:
            logger.error(f"Vector schema setup failed: {e}")
    
    async def process_multimodal_input(self, user_id: str, content: Dict[str, Any]) -> Dict[str, Any]:
        """Process multimodal input (text, image, audio)"""
        try:
            content_id = str(uuid.uuid4())
            modalities = []
            embeddings = {}
            
            # Process text
            if content.get('text'):
                text_embedding = self.text_encoder.encode(content['text'])
                embeddings['text'] = text_embedding
                modalities.append('text')
                
                # Extract concepts from text
                concepts = await self._extract_concepts_from_text(content['text'])
                await self._store_concepts_in_graph(user_id, concepts, content_id)
            
            # Process image
            if content.get('image'):
                image_embedding = await self._process_image(content['image'])
                if image_embedding is not None:
                    embeddings['image'] = image_embedding
                    modalities.append('image')
                    
                    # Analyze image with GPT-4V
                    image_analysis = await self._analyze_image_with_gpt4v(content['image'])
                    if image_analysis:
                        # Store image concepts
                        await self._store_concepts_in_graph(user_id, image_analysis['concepts'], content_id)
            
            # Process audio (if provided)
            if content.get('audio'):
                # Transcribe audio first
                transcription = await self._transcribe_audio(content['audio'])
                if transcription:
                    audio_embedding = self.text_encoder.encode(transcription)
                    embeddings['audio'] = audio_embedding
                    modalities.append('audio')
                    content['transcription'] = transcription
            
            # Combine embeddings for multimodal representation
            if len(embeddings) > 1:
                combined_embedding = self._combine_embeddings(embeddings)
            else:
                combined_embedding = list(embeddings.values())[0] if embeddings else None
            
            # Store in vector database
            storage_result = await self._store_multimodal_embedding(
                content_id, content, modalities, embeddings, combined_embedding
            )
            
            # Update user's context graph
            if self.graph_driver:
                await self._update_user_context_graph(user_id, content_id, modalities, content)
            
            return {
                'success': True,
                'content_id': content_id,
                'modalities_processed': modalities,
                'embeddings_created': list(embeddings.keys()),
                'storage_result': storage_result
            }
            
        except Exception as e:
            logger.error(f"Multimodal processing failed: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    async def _process_image(self, image_data: Union[str, bytes]) -> Optional[np.ndarray]:
        """Process image and create embedding"""
        try:
            # Handle base64 encoded image
            if isinstance(image_data, str):
                if image_data.startswith('data:image'):
                    # Extract base64 part
                    image_data = image_data.split(',')[1]
                image_bytes = base64.b64decode(image_data)
            else:
                image_bytes = image_data
            
            # Open image
            image = Image.open(io.BytesIO(image_bytes))
            
            # Convert to RGB if necessary
            if image.mode != 'RGB':
                image = image.convert('RGB')
            
            # Create embedding using CLIP
            embedding = self.multimodal_encoder.encode([image])
            
            return embedding[0]
            
        except Exception as e:
            logger.error(f"Image processing failed: {e}")
            return None
    
    async def _transcribe_audio(self, audio_data: Union[str, bytes]) -> Optional[str]:
        """Transcribe audio using OpenAI Whisper"""
        try:
            # Handle base64 encoded audio
            if isinstance(audio_data, str):
                audio_bytes = base64.b64decode(audio_data)
            else:
                audio_bytes = audio_data
            
            # Save to temporary file
            import tempfile
            with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as temp_file:
                temp_file.write(audio_bytes)
                temp_file_path = temp_file.name
            
            try:
                # Use OpenAI Whisper
                with open(temp_file_path, 'rb') as audio_file:
                    transcript = self.openai_client.audio.transcriptions.create(
                        model="whisper-1",
                        file=audio_file,
                        response_format="text"
                    )
                
                return transcript.strip()
                
            finally:
                os.unlink(temp_file_path)
                
        except Exception as e:
            logger.error(f"Audio transcription failed: {e}")
            return None
    
    async def _analyze_image_with_gpt4v(self, image_data: Union[str, bytes]) -> Optional[Dict[str, Any]]:
        """Analyze image using GPT-4 Vision"""
        try:
            # Convert image to base64 if needed
            if isinstance(image_data, bytes):
                image_b64 = base64.b64encode(image_data).decode('utf-8')
            else:
                image_b64 = image_data
            
            response = self.openai_client.chat.completions.create(
                model="gpt-4-vision-preview",
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": """Analyze this image and extract:
                                1. Key concepts and entities
                                2. Financial/commerce related information
                                3. Context for voice commerce
                                4. Any text visible in the image
                                
                                Respond in JSON format with: {
                                    "concepts": ["concept1", "concept2"],
                                    "entities": ["entity1", "entity2"],
                                    "commerce_context": "description",
                                    "visible_text": "text found",
                                    "description": "overall description"
                                }"""
                            },
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/jpeg;base64,{image_b64}"
                                }
                            }
                        ]
                    }
                ],
                max_tokens=500
            )
            
            analysis_text = response.choices[0].message.content
            
            # Try to parse JSON response
            try:
                analysis = json.loads(analysis_text)
                return analysis
            except json.JSONDecodeError:
                # Fallback: extract basic info
                return {
                    "concepts": [],
                    "entities": [],
                    "commerce_context": analysis_text,
                    "visible_text": "",
                    "description": analysis_text
                }
                
        except Exception as e:
            logger.error(f"Image analysis with GPT-4V failed: {e}")
            return None
    
    async def _extract_concepts_from_text(self, text: str) -> List[Dict[str, Any]]:
        """Extract concepts from text using OpenAI"""
        try:
            response = self.openai_client.chat.completions.create(
                model="gpt-4",
                messages=[
                    {
                        "role": "system",
                        "content": """Extract key concepts, entities, and relationships from the text. 
                        Focus on commerce, finance, and user context. 
                        Respond in JSON format with:
                        {
                            "concepts": [{"name": "concept", "type": "type", "confidence": 0.9}],
                            "entities": [{"name": "entity", "type": "person|place|product|service", "confidence": 0.8}],
                            "relationships": [{"from": "entity1", "to": "entity2", "type": "relationship"}],
                            "intent": "detected_intent",
                            "context": "commerce_context"
                        }"""
                    },
                    {
                        "role": "user",
                        "content": f"Text: {text}"
                    }
                ],
                max_tokens=400,
                temperature=0.1
            )
            
            extraction_text = response.choices[0].message.content
            
            try:
                extraction = json.loads(extraction_text)
                return extraction
            except json.JSONDecodeError:
                return {"concepts": [], "entities": [], "relationships": []}
                
        except Exception as e:
            logger.error(f"Concept extraction failed: {e}")
            return {"concepts": [], "entities": [], "relationships": []}
    
    async def _store_concepts_in_graph(self, user_id: str, concepts: Dict[str, Any], content_id: str):
        """Store concepts in Neo4j graph"""
        if not self.graph_driver:
            return
            
        try:
            with self.graph_driver.session() as session:
                # Create/update user node
                session.run("""
                    MERGE (u:User {id: $user_id})
                    SET u.last_interaction = datetime()
                """, user_id=user_id)
                
                # Create content node
                session.run("""
                    CREATE (c:Content {id: $content_id, created_at: datetime()})
                """, content_id=content_id)
                
                # Link user to content
                session.run("""
                    MATCH (u:User {id: $user_id}), (c:Content {id: $content_id})
                    CREATE (u)-[:CREATED]->(c)
                """, user_id=user_id, content_id=content_id)
                
                # Store concepts
                for concept in concepts.get('concepts', []):
                    session.run("""
                        MERGE (con:Concept {name: $name, type: $type})
                        SET con.confidence = $confidence
                        WITH con
                        MATCH (c:Content {id: $content_id})
                        CREATE (c)-[:CONTAINS]->(con)
                    """, 
                    name=concept['name'], 
                    type=concept.get('type', 'general'),
                    confidence=concept.get('confidence', 1.0),
                    content_id=content_id)
                
                # Store entities
                for entity in concepts.get('entities', []):
                    session.run("""
                        MERGE (e:Entity {name: $name, type: $type})
                        SET e.confidence = $confidence
                        WITH e
                        MATCH (c:Content {id: $content_id})
                        CREATE (c)-[:MENTIONS]->(e)
                    """,
                    name=entity['name'],
                    type=entity.get('type', 'unknown'),
                    confidence=entity.get('confidence', 1.0),
                    content_id=content_id)
                
                # Store relationships
                for rel in concepts.get('relationships', []):
                    session.run("""
                        MATCH (e1:Entity {name: $from}), (e2:Entity {name: $to})
                        CREATE (e1)-[:RELATES {type: $rel_type, source: $content_id}]->(e2)
                    """,
                    from_entity=rel['from'],
                    to_entity=rel['to'],
                    rel_type=rel.get('type', 'related'),
                    content_id=content_id)
                
        except Exception as e:
            logger.error(f"Graph storage failed: {e}")
    
    def _combine_embeddings(self, embeddings: Dict[str, np.ndarray]) -> np.ndarray:
        """Combine multiple modality embeddings"""
        try:
            # Normalize embeddings to same dimension
            normalized_embeddings = []
            
            for modality, embedding in embeddings.items():
                # Ensure consistent dimension (512)
                if len(embedding) < 512:
                    # Pad with zeros
                    padded = np.zeros(512)
                    padded[:len(embedding)] = embedding
                    normalized_embeddings.append(padded)
                elif len(embedding) > 512:
                    # Truncate
                    normalized_embeddings.append(embedding[:512])
                else:
                    normalized_embeddings.append(embedding)
            
            # Weighted average (can be improved with learned weights)
            weights = {
                'text': 0.4,
                'image': 0.4,
                'audio': 0.2
            }
            
            combined = np.zeros(512)
            total_weight = 0
            
            for i, (modality, embedding) in enumerate(embeddings.items()):
                weight = weights.get(modality, 0.3)
                combined += weight * normalized_embeddings[i]
                total_weight += weight
            
            if total_weight > 0:
                combined /= total_weight
            
            return combined
            
        except Exception as e:
            logger.error(f"Embedding combination failed: {e}")
            return np.zeros(512)
    
    async def _store_multimodal_embedding(self, content_id: str, content: Dict[str, Any], 
                                        modalities: List[str], embeddings: Dict[str, np.ndarray], 
                                        combined_embedding: Optional[np.ndarray]) -> Dict[str, Any]:
        """Store multimodal embedding in database"""
        try:
            conn = psycopg2.connect(self.neon_conn_string)
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            # Prepare embeddings for storage
            text_emb = embeddings.get('text')
            image_emb = embeddings.get('image')
            
            cursor.execute("""
                INSERT INTO multimodal_embeddings 
                (content_id, content_type, modality, content_data, image_url, audio_url,
                 text_embedding, image_embedding, multimodal_embedding, metadata)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id
            """, (
                content_id,
                content.get('type', 'user_input'),
                ','.join(modalities),
                content.get('text', ''),
                content.get('image_url', ''),
                content.get('audio_url', ''),
                text_emb.tolist() if text_emb is not None else None,
                image_emb.tolist() if image_emb is not None else None,
                combined_embedding.tolist() if combined_embedding is not None else None,
                json.dumps({
                    'modalities': modalities,
                    'original_content': content,
                    'processed_at': datetime.now().isoformat()
                })
            ))
            
            result = cursor.fetchone()
            conn.commit()
            conn.close()
            
            return {
                'success': True,
                'db_id': result['id']
            }
            
        except Exception as e:
            logger.error(f"Multimodal embedding storage failed: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    async def _update_user_context_graph(self, user_id: str, content_id: str, 
                                       modalities: List[str], content: Dict[str, Any]):
        """Update user's context graph"""
        if not self.graph_driver:
            return
            
        try:
            with self.graph_driver.session() as session:
                # Update user's interaction patterns
                session.run("""
                    MATCH (u:User {id: $user_id})
                    SET u.total_interactions = COALESCE(u.total_interactions, 0) + 1,
                        u.last_modality = $modalities,
                        u.last_interaction = datetime()
                """, user_id=user_id, modalities=','.join(modalities))
                
                # Track modality preferences
                for modality in modalities:
                    session.run("""
                        MATCH (u:User {id: $user_id})
                        MERGE (u)-[r:USES_MODALITY {type: $modality}]->(:Modality {name: $modality})
                        SET r.count = COALESCE(r.count, 0) + 1,
                            r.last_used = datetime()
                    """, user_id=user_id, modality=modality)
                
        except Exception as e:
            logger.error(f"User context graph update failed: {e}")
    
    async def advanced_multimodal_search(self, query: Dict[str, Any], user_id: str = None, 
                                       limit: int = 10) -> Dict[str, Any]:
        """Advanced multimodal search with graph context"""
        try:
            search_results = {
                'query': query,
                'results': [],
                'graph_context': {},
                'multimodal_matches': []
            }
            
            # Process query inputs
            query_embeddings = {}
            if query.get('text'):
                query_embeddings['text'] = self.text_encoder.encode(query['text'])
            
            if query.get('image'):
                image_emb = await self._process_image(query['image'])
                if image_emb is not None:
                    query_embeddings['image'] = image_emb
            
            # Combine query embeddings
            if len(query_embeddings) > 1:
                combined_query_emb = self._combine_embeddings(query_embeddings)
            else:
                combined_query_emb = list(query_embeddings.values())[0] if query_embeddings else None
            
            if combined_query_emb is None:
                return search_results
            
            # Search in vector database
            conn = psycopg2.connect(self.neon_conn_string)
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            # Multimodal similarity search
            cursor.execute("""
                SELECT 
                    content_id,
                    content_type,
                    modality,
                    content_data,
                    metadata,
                    1 - (multimodal_embedding <=> %s) as similarity_score,
                    created_at
                FROM multimodal_embeddings
                WHERE multimodal_embedding IS NOT NULL
                    AND 1 - (multimodal_embedding <=> %s) > 0.3
                ORDER BY multimodal_embedding <=> %s
                LIMIT %s
            """, (combined_query_emb.tolist(), combined_query_emb.tolist(), combined_query_emb.tolist(), limit))
            
            vector_results = cursor.fetchall()
            conn.close()
            
            # Get graph context if user provided
            graph_context = {}
            if user_id and self.graph_driver:
                graph_context = await self._get_user_graph_context(user_id, query.get('text', ''))
            
            # Combine results
            for result in vector_results:
                enhanced_result = {
                    'content_id': result['content_id'],
                    'content_type': result['content_type'],
                    'modalities': result['modality'].split(','),
                    'content': result['content_data'],
                    'similarity_score': float(result['similarity_score']),
                    'metadata': result['metadata'],
                    'created_at': result['created_at'].isoformat(),
                    'source': 'multimodal_vector_search'
                }
                
                search_results['results'].append(enhanced_result)
            
            search_results['graph_context'] = graph_context
            
            # Generate enhanced context
            enhanced_context = await self._generate_multimodal_context(query, search_results['results'][:5])
            search_results['enhanced_context'] = enhanced_context
            
            return search_results
            
        except Exception as e:
            logger.error(f"Multimodal search failed: {e}")
            return {
                'query': query,
                'results': [],
                'error': str(e)
            }
    
    async def _get_user_graph_context(self, user_id: str, query_text: str) -> Dict[str, Any]:
        """Get user's conversation context from vector database"""
        try:
            # Get conversation context from PostgreSQL conversation_memory table
            database_url = os.getenv('DATABASE_URL') or self.neon_conn_string
            conn = psycopg2.connect(database_url)
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            # Generate embedding for the query to find similar conversations
            query_embedding = self.text_encoder.encode(query_text) if query_text else None
            
            if query_embedding is not None:
                # Vector similarity search for relevant past conversations
                # Cast the array to vector type for proper comparison
                cursor.execute("""
                    SELECT 
                        message_content,
                        response_content,
                        context_data,
                        importance_score,
                        created_at,
                        1 - (embedding <=> %s::vector) as similarity_score
                    FROM conversation_memory 
                    WHERE user_id = %s 
                        AND embedding IS NOT NULL
                        AND 1 - (embedding <=> %s::vector) > 0.3
                    ORDER BY 
                        created_at DESC,
                        similarity_score DESC
                    LIMIT 8
                """, (query_embedding.tolist(), user_id, query_embedding.tolist()))
            else:
                # Fallback: Get most recent conversations
                cursor.execute("""
                    SELECT 
                        message_content,
                        response_content,
                        context_data,
                        importance_score,
                        created_at,
                        0.5 as similarity_score
                    FROM conversation_memory 
                    WHERE user_id = %s 
                    ORDER BY created_at DESC
                    LIMIT 8
                """, (user_id,))
            
            conversations = cursor.fetchall()
            cursor.close()
            conn.close()
            
            # Process conversation context
            context_summary = []
            user_preferences = set()
            recent_topics = set()
            
            for conv in conversations:
                # Extract key information from message content
                try:
                    if isinstance(conv['message_content'], str):
                        message_data = json.loads(conv['message_content'])
                        if isinstance(message_data, dict) and 'text' in message_data:
                            message_text = message_data['text']
                        else:
                            message_text = conv['message_content']
                    else:
                        message_text = str(conv['message_content'])
                except:
                    message_text = str(conv['message_content'])
                
                response_text = conv['response_content'] or ''
                similarity = conv['similarity_score']
                
                # Extract topics and preferences
                message_lower = message_text.lower()
                response_lower = response_text.lower()
                
                # Extract user preferences and topics
                for text in [message_lower, response_lower]:
                    # Improved name extraction
                    if 'my name is' in text:
                        # Extract name after "my name is"
                        name_start = text.find('my name is') + len('my name is')
                        name_part = text[name_start:].strip()
                        words = name_part.split()
                        if words:
                            potential_name = words[0].strip('.,!?').title()
                            if potential_name.isalpha() and len(potential_name) > 1:
                                user_preferences.add(f"Name: {potential_name}")
                    elif 'i am' in text and not any(x in text for x in ['i am a', 'i am an', 'i am here', 'i am going']):
                        # Extract name after "i am" (but avoid "i am a", "i am an", etc.)
                        name_start = text.find('i am') + len('i am')
                        name_part = text[name_start:].strip()
                        words = name_part.split()
                        if words:
                            potential_name = words[0].strip('.,!?').title()
                            if potential_name.isalpha() and len(potential_name) > 1:
                                user_preferences.add(f"Name: {potential_name}")
                    elif 'call me' in text:
                        # Extract name after "call me"
                        name_start = text.find('call me') + len('call me')
                        name_part = text[name_start:].strip()
                        words = name_part.split()
                        if words:
                            potential_name = words[0].strip('.,!?').title()
                            if potential_name.isalpha() and len(potential_name) > 1:
                                user_preferences.add(f"Name: {potential_name}")
                    
                    # Extract food preferences
                    for food in ['biryani', 'pizza', 'burger', 'cake', 'coffee', 'tea']:
                        if food in text:
                            user_preferences.add(f"Likes: {food.title()}")
                    
                    # Extract topics
                    for topic in ['order', 'food', 'friend', 'money', 'budget', 'expense', 'split', 'group']:
                        if topic in text:
                            recent_topics.add(topic.title())
                
                # Add to context summary if relevant
                if similarity > 0.4 or len(context_summary) < 3:
                    context_summary.append({
                        'message': message_text[:100] + ('...' if len(message_text) > 100 else ''),
                        'response': response_text[:100] + ('...' if len(response_text) > 100 else ''),
                        'similarity': similarity,
                        'created_at': conv['created_at'].isoformat() if conv['created_at'] else None
                    })
            
            # Create comprehensive context
            context_text = ""
            if user_preferences:
                context_text += f"User preferences: {', '.join(list(user_preferences)[:5])}\n"
            if recent_topics:
                context_text += f"Recent topics: {', '.join(list(recent_topics)[:5])}\n"
            
            if context_summary:
                context_text += "\nRecent relevant conversations:\n"
                for i, conv in enumerate(context_summary[:3], 1):
                    context_text += f"{i}. User: {conv['message']}\n   AI: {conv['response']}\n"
            
            return {
                'summary': context_text.strip(),
                'user_preferences': list(user_preferences),
                'recent_topics': list(recent_topics),
                'conversation_count': len(conversations),
                'relevant_conversations': context_summary[:5]
            }
                
        except Exception as e:
            logger.error(f"Vector context retrieval failed: {e}")
            return {}
            
        # Fallback to graph context if available
        if self.graph_driver:
            try:
                with self.graph_driver.session() as session:
                    # Get user's recent concepts and entities
                    result = session.run("""
                        MATCH (u:User {id: $user_id})-[:CREATED]->(c:Content)-[:CONTAINS|MENTIONS]->(node)
                        WHERE c.created_at > datetime() - duration('P7D')
                        RETURN node.name as name, 
                               labels(node)[0] as type,
                               node.confidence as confidence,
                               count(*) as frequency
                        ORDER BY frequency DESC, confidence DESC
                        LIMIT 20
                    """, user_id=user_id)
                    
                    user_concepts = []
                    for record in result:
                        user_concepts.append({
                            'name': record['name'],
                            'type': record['type'],
                            'confidence': record['confidence'],
                            'frequency': record['frequency']
                        })
                    
                    return {
                        'user_concepts': user_concepts,
                        'related_context': [],
                        'total_interactions': len(user_concepts)
                    }
                    
            except Exception as e:
                logger.error(f"Graph context retrieval failed: {e}")
                return {}
    
    async def _generate_multimodal_context(self, query: Dict[str, Any], 
                                         results: List[Dict[str, Any]]) -> str:
        """Generate enhanced context for multimodal RAG"""
        try:
            context_parts = []
            
            # Add query information
            if query.get('text'):
                context_parts.append(f"Text Query: {query['text']}")
            if query.get('image'):
                context_parts.append("Image Query: [Image provided for analysis]")
            
            context_parts.append("\nRelevant Multimodal Context:")
            
            for i, result in enumerate(results, 1):
                modalities = result.get('modalities', [])
                content = result.get('content', '')
                score = result.get('similarity_score', 0)
                
                context_parts.append(f"\n{i}. [{'|'.join(modalities).upper()}] (Score: {score:.3f})")
                
                if content:
                    preview = content[:200] + ('...' if len(content) > 200 else '')
                    context_parts.append(preview)
                
                # Add metadata insights
                metadata = result.get('metadata', {})
                if isinstance(metadata, dict) and metadata.get('original_content'):
                    original = metadata['original_content']
                    if original.get('transcription'):
                        context_parts.append(f"Audio Transcription: {original['transcription'][:100]}...")
            
            return '\n'.join(context_parts)
            
        except Exception as e:
            logger.error(f"Multimodal context generation failed: {e}")
            return f"Query: {query.get('text', 'Multimodal query')}\n\nContext generation failed."
    
    async def enhanced_multimodal_response(self, query: Dict[str, Any], user_id: str = None,
                                         system_prompt: str = None) -> Dict[str, Any]:
        """Generate enhanced response using multimodal RAG"""
        try:
            # Perform multimodal search
            search_results = await self.advanced_multimodal_search(query, user_id, limit=8)
            
            enhanced_context = search_results['enhanced_context']
            graph_context = search_results.get('graph_context', {})
            
            # Default system prompt for multimodal understanding
            if not system_prompt:
                system_prompt = """You are FinVoice, an advanced AI assistant with multimodal understanding. 
                You can process text, images, and audio to help with voice commerce, finance, and group expenses.
                Use the provided multimodal context to give accurate, helpful responses. 
                If you see image context, describe what you understand from it.
                If there's audio transcription, incorporate that information naturally."""
            
            # Prepare context with graph information
            full_context = enhanced_context
            if graph_context.get('user_concepts'):
                full_context += f"\n\nUser's Recent Interests: {', '.join([c['name'] for c in graph_context['user_concepts'][:5]])}"
            
            # Generate response using OpenAI
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"Context:\n{full_context}\n\nUser Query: {query.get('text', 'Multimodal input provided')}"}
            ]
            
            response = self.openai_client.chat.completions.create(
                model="gpt-4",
                messages=messages,
                max_tokens=600,
                temperature=0.3
            )
            
            ai_response = response.choices[0].message.content
            
            # Store conversation with multimodal context
            if user_id:
                await self._store_multimodal_conversation(
                    user_id, query, ai_response, search_results
                )
            
            return {
                'success': True,
                'response': ai_response,
                'multimodal_context': enhanced_context,
                'graph_context': graph_context,
                'sources': search_results['results'][:3],
                'modalities_processed': list(query.keys())
            }
            
        except Exception as e:
            logger.error(f"Enhanced multimodal response failed: {e}")
            return {
                'success': False,
                'response': "I encountered an error processing your multimodal request.",
                'error': str(e)
            }
    
    async def _store_multimodal_conversation(self, user_id: str, query: Dict[str, Any], 
                                           response: str, search_results: Dict[str, Any]):
        """Store multimodal conversation for future context"""
        try:
            # Create conversation embedding
            conversation_text = f"Query: {query.get('text', '')} Response: {response}"
            conversation_embedding = self.text_encoder.encode(conversation_text)
            
            # Store in conversation memory with multimodal metadata
            conversation_data = {
                'query': query,
                'response': response,
                'actions_performed': search_results.get('actions', []),
                'suggestions_provided': search_results.get('suggestions', []),
                'modalities_used': list(query.keys()),
                'context_available': True
            }
            
            # Store in database (using existing conversation memory table)
            conn = psycopg2.connect(self.neon_conn_string)
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT INTO conversation_memory
                (user_id, message_content, response_content, embedding, context_data, importance_score)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (
                user_id,
                json.dumps(query),
                response,
                conversation_embedding.tolist(),
                json.dumps(conversation_data),
                1.5  # Higher importance for multimodal conversations
            ))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            logger.error(f"Multimodal conversation storage failed: {e}")
    
    def close(self):
        """Close connections"""
        if self.graph_driver:
            self.graph_driver.close()

# Global multimodal RAG instance
multimodal_rag: Optional[MultimodalGraphRAG] = None

def get_multimodal_rag(openai_key: str, neo4j_uri: str = None, 
                      neo4j_user: str = None, neo4j_password: str = None) -> MultimodalGraphRAG:
    """Get global multimodal RAG instance"""
    global multimodal_rag
    if multimodal_rag is None:
        multimodal_rag = MultimodalGraphRAG(openai_key, neo4j_uri, neo4j_user, neo4j_password)
    return multimodal_rag