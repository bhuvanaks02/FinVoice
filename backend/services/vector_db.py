"""
Advanced Vector Database Service with RAG 2.0, Graph RAG, and Hybrid Search
Implements state-of-the-art retrieval techniques for FinVoice AI agents
"""

import os
import json
import numpy as np
import faiss
import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer
from typing import List, Dict, Any, Optional, Tuple, Union
import networkx as nx
from dataclasses import dataclass
import sqlite3
import pickle
import logging
from datetime import datetime, timedelta
import asyncio
import aiohttp
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import pandas as pd
from concurrent.futures import ThreadPoolExecutor
import threading
from collections import defaultdict
import hashlib
import re
from pathlib import Path

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class Document:
    """Enhanced document representation with metadata"""
    id: str
    content: str
    metadata: Dict[str, Any]
    embedding: Optional[np.ndarray] = None
    knowledge_graph_nodes: Optional[List[str]] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    source: Optional[str] = None
    category: Optional[str] = None
    trust_score: float = 1.0

@dataclass
class SearchResult:
    """Enhanced search result with confidence and explanations"""
    document: Document
    score: float
    rank: int
    retrieval_method: str
    explanation: str
    confidence: float
    graph_context: Optional[Dict[str, Any]] = None

class AdvancedEmbeddingEngine:
    """Multi-model embedding engine with domain-specific models"""
    
    def __init__(self):
        self.models = {}
        self.model_configs = {
            'general': 'all-MiniLM-L6-v2',
            'finance': 'sentence-transformers/all-mpnet-base-v2',
            'conversation': 'sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2',
            'code': 'microsoft/codebert-base',
            'multimodal': 'clip-ViT-B-32'
        }
        self.load_models()
    
    def load_models(self):
        """Load all embedding models"""
        for domain, model_name in self.model_configs.items():
            try:
                if domain == 'multimodal':
                    # Special handling for multimodal models
                    continue
                self.models[domain] = SentenceTransformer(model_name)
                logger.info(f"Loaded {domain} model: {model_name}")
            except Exception as e:
                logger.warning(f"Failed to load {domain} model: {e}")
                if domain not in self.models:
                    self.models[domain] = SentenceTransformer('all-MiniLM-L6-v2')
    
    def encode(self, texts: Union[str, List[str]], domain: str = 'general') -> np.ndarray:
        """Encode text using domain-specific model"""
        if domain not in self.models:
            domain = 'general'
        
        if isinstance(texts, str):
            texts = [texts]
        
        return self.models[domain].encode(texts, convert_to_numpy=True)
    
    def encode_batch(self, texts: List[str], domain: str = 'general', batch_size: int = 32) -> np.ndarray:
        """Encode texts in batches for efficiency"""
        embeddings = []
        for i in range(0, len(texts), batch_size):
            batch = texts[i:i + batch_size]
            batch_embeddings = self.encode(batch, domain)
            embeddings.extend(batch_embeddings)
        
        return np.array(embeddings)

class KnowledgeGraphEngine:
    """Advanced knowledge graph for contextual understanding"""
    
    def __init__(self, db_path: str = "knowledge_graph.db"):
        self.graph = nx.DiGraph()
        self.db_path = db_path
        self.entity_embeddings = {}
        self.relation_types = {
            'belongs_to', 'part_of', 'related_to', 'caused_by',
            'enables', 'requires', 'similar_to', 'opposite_of',
            'temporal_before', 'temporal_after', 'spatial_near'
        }
        self.init_database()
    
    def init_database(self):
        """Initialize SQLite database for persistent graph storage"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('''
                CREATE TABLE IF NOT EXISTS entities (
                    id TEXT PRIMARY KEY,
                    type TEXT,
                    properties TEXT,
                    embedding BLOB,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            conn.execute('''
                CREATE TABLE IF NOT EXISTS relations (
                    source_id TEXT,
                    target_id TEXT,
                    relation_type TEXT,
                    properties TEXT,
                    weight REAL DEFAULT 1.0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY (source_id, target_id, relation_type)
                )
            ''')
    
    def add_entity(self, entity_id: str, entity_type: str, properties: Dict[str, Any], embedding: np.ndarray = None):
        """Add entity to knowledge graph"""
        self.graph.add_node(entity_id, type=entity_type, **properties)
        
        if embedding is not None:
            self.entity_embeddings[entity_id] = embedding
        
        # Persist to database
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                'INSERT OR REPLACE INTO entities (id, type, properties, embedding) VALUES (?, ?, ?, ?)',
                (entity_id, entity_type, json.dumps(properties), 
                 pickle.dumps(embedding) if embedding is not None else None)
            )
    
    def add_relation(self, source_id: str, target_id: str, relation_type: str, 
                    weight: float = 1.0, properties: Dict[str, Any] = None):
        """Add relation between entities"""
        if relation_type not in self.relation_types:
            self.relation_types.add(relation_type)
        
        self.graph.add_edge(source_id, target_id, 
                          relation=relation_type, weight=weight, **(properties or {}))
        
        # Persist to database
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                'INSERT OR REPLACE INTO relations (source_id, target_id, relation_type, properties, weight) VALUES (?, ?, ?, ?, ?)',
                (source_id, target_id, relation_type, json.dumps(properties or {}), weight)
            )
    
    def find_related_entities(self, entity_id: str, max_depth: int = 2, 
                            relation_filter: List[str] = None) -> List[Tuple[str, float, List[str]]]:
        """Find related entities with path information"""
        if entity_id not in self.graph:
            return []
        
        related = []
        
        # BFS to find related entities
        for target in self.graph.nodes():
            if target == entity_id:
                continue
            
            try:
                # Find shortest path
                path = nx.shortest_path(self.graph, entity_id, target)
                if len(path) <= max_depth + 1:
                    # Calculate path weight
                    weight = 1.0
                    path_relations = []
                    
                    for i in range(len(path) - 1):
                        edge_data = self.graph.get_edge_data(path[i], path[i + 1])
                        if edge_data:
                            weight *= edge_data.get('weight', 1.0)
                            path_relations.append(edge_data.get('relation', 'unknown'))
                    
                    # Apply relation filter
                    if relation_filter is None or any(rel in relation_filter for rel in path_relations):
                        related.append((target, weight, path_relations))
            
            except nx.NetworkXNoPath:
                continue
        
        # Sort by weight (descending)
        related.sort(key=lambda x: x[1], reverse=True)
        return related
    
    def get_subgraph_context(self, entity_ids: List[str], max_depth: int = 1) -> Dict[str, Any]:
        """Get subgraph context for given entities"""
        subgraph_nodes = set(entity_ids)
        
        # Add neighbors
        for entity_id in entity_ids:
            if entity_id in self.graph:
                neighbors = list(self.graph.neighbors(entity_id))
                subgraph_nodes.update(neighbors[:max_depth])
        
        subgraph = self.graph.subgraph(subgraph_nodes)
        
        return {
            'nodes': list(subgraph.nodes(data=True)),
            'edges': list(subgraph.edges(data=True)),
            'metrics': {
                'density': nx.density(subgraph),
                'num_nodes': len(subgraph.nodes()),
                'num_edges': len(subgraph.edges())
            }
        }

class HybridSearchEngine:
    """Hybrid search combining dense, sparse, and graph-based retrieval"""
    
    def __init__(self, embedding_engine: AdvancedEmbeddingEngine, 
                 knowledge_graph: KnowledgeGraphEngine):
        self.embedding_engine = embedding_engine
        self.knowledge_graph = knowledge_graph
        self.tfidf_vectorizer = TfidfVectorizer(
            max_features=10000,
            stop_words='english',
            ngram_range=(1, 3)
        )
        self.tfidf_matrix = None
        self.documents = {}
        self.faiss_index = None
        self.document_embeddings = {}
        
    def index_documents(self, documents: List[Document]):
        """Index documents for hybrid search"""
        logger.info(f"Indexing {len(documents)} documents...")
        
        # Store documents
        for doc in documents:
            self.documents[doc.id] = doc
        
        # Extract text content
        texts = [doc.content for doc in documents]
        doc_ids = [doc.id for doc in documents]
        
        # Build TF-IDF index
        self.tfidf_matrix = self.tfidf_vectorizer.fit_transform(texts)
        
        # Build dense vector index
        embeddings = self.embedding_engine.encode_batch(texts)
        
        # Create FAISS index
        dimension = embeddings.shape[1]
        self.faiss_index = faiss.IndexFlatIP(dimension)  # Inner product for cosine similarity
        
        # Normalize embeddings for cosine similarity
        faiss.normalize_L2(embeddings)
        self.faiss_index.add(embeddings)
        
        # Store embeddings
        for i, doc_id in enumerate(doc_ids):
            self.document_embeddings[doc_id] = embeddings[i]
            self.documents[doc_id].embedding = embeddings[i]
        
        logger.info("Document indexing completed")
    
    def dense_search(self, query: str, top_k: int = 10, domain: str = 'general') -> List[SearchResult]:
        """Dense vector search using semantic embeddings"""
        if self.faiss_index is None:
            return []
        
        # Encode query
        query_embedding = self.embedding_engine.encode(query, domain)
        query_embedding = query_embedding.reshape(1, -1)
        faiss.normalize_L2(query_embedding)
        
        # Search
        scores, indices = self.faiss_index.search(query_embedding, top_k)
        
        results = []
        doc_ids = list(self.documents.keys())
        
        for i, (score, idx) in enumerate(zip(scores[0], indices[0])):
            if idx < len(doc_ids):
                doc_id = doc_ids[idx]
                doc = self.documents[doc_id]
                
                results.append(SearchResult(
                    document=doc,
                    score=float(score),
                    rank=i + 1,
                    retrieval_method='dense_vector',
                    explanation=f'Semantic similarity match (score: {score:.3f})',
                    confidence=min(float(score), 1.0)
                ))
        
        return results
    
    def sparse_search(self, query: str, top_k: int = 10) -> List[SearchResult]:
        """Sparse search using TF-IDF"""
        if self.tfidf_matrix is None:
            return []
        
        # Encode query
        query_vector = self.tfidf_vectorizer.transform([query])
        
        # Calculate similarities
        similarities = cosine_similarity(query_vector, self.tfidf_matrix).flatten()
        
        # Get top results
        top_indices = np.argsort(similarities)[::-1][:top_k]
        
        results = []
        doc_ids = list(self.documents.keys())
        
        for i, idx in enumerate(top_indices):
            if similarities[idx] > 0:  # Only include positive similarities
                doc_id = doc_ids[idx]
                doc = self.documents[doc_id]
                
                results.append(SearchResult(
                    document=doc,
                    score=float(similarities[idx]),
                    rank=i + 1,
                    retrieval_method='sparse_tfidf',
                    explanation=f'Keyword-based match (TF-IDF score: {similarities[idx]:.3f})',
                    confidence=float(similarities[idx])
                ))
        
        return results
    
    def graph_search(self, query: str, top_k: int = 10) -> List[SearchResult]:
        """Graph-based search using knowledge graph"""
        # Extract entities from query (simplified NER)
        query_entities = self._extract_entities(query)
        
        if not query_entities:
            return []
        
        # Find related entities in graph
        related_docs = set()
        entity_context = {}
        
        for entity in query_entities:
            related = self.knowledge_graph.find_related_entities(entity, max_depth=2)
            for related_entity, weight, path in related:
                # Find documents containing this entity
                for doc_id, doc in self.documents.items():
                    if related_entity.lower() in doc.content.lower():
                        related_docs.add(doc_id)
                        if doc_id not in entity_context:
                            entity_context[doc_id] = []
                        entity_context[doc_id].append({
                            'entity': related_entity,
                            'weight': weight,
                            'path': path
                        })
        
        # Score and rank documents
        results = []
        for i, doc_id in enumerate(list(related_docs)[:top_k]):
            doc = self.documents[doc_id]
            context = entity_context.get(doc_id, [])
            
            # Calculate graph-based score
            score = sum(ctx['weight'] for ctx in context) / len(context) if context else 0.5
            
            results.append(SearchResult(
                document=doc,
                score=score,
                rank=i + 1,
                retrieval_method='knowledge_graph',
                explanation=f'Graph-based entity relationship match',
                confidence=min(score, 1.0),
                graph_context={'entities': context}
            ))
        
        results.sort(key=lambda x: x.score, reverse=True)
        return results
    
    def _extract_entities(self, text: str) -> List[str]:
        """Simple entity extraction (in production, use spaCy or similar)"""
        # Simple pattern-based entity extraction
        entities = []
        
        # Extract common financial entities
        patterns = {
            'amount': r'\$[\d,]+\.?\d*|₹[\d,]+\.?\d*|\d+\s*(?:rupees?|dollars?|cents?)',
            'date': r'\d{1,2}[-/]\d{1,2}[-/]\d{2,4}|\d{4}[-/]\d{1,2}[-/]\d{1,2}',
            'person': r'[A-Z][a-z]+\s+[A-Z][a-z]+',
            'category': r'(?:food|travel|entertainment|shopping|bills|medical|education)'
        }
        
        for entity_type, pattern in patterns.items():
            matches = re.findall(pattern, text, re.IGNORECASE)
            entities.extend([f"{entity_type}:{match.strip()}" for match in matches])
        
        return entities
    
    def hybrid_search(self, query: str, top_k: int = 10, weights: Dict[str, float] = None) -> List[SearchResult]:
        """Hybrid search combining multiple retrieval methods"""
        if weights is None:
            weights = {'dense': 0.5, 'sparse': 0.3, 'graph': 0.2}
        
        # Perform searches
        dense_results = self.dense_search(query, top_k * 2)
        sparse_results = self.sparse_search(query, top_k * 2)
        graph_results = self.graph_search(query, top_k * 2)
        
        # Combine results using Reciprocal Rank Fusion (RRF)
        doc_scores = defaultdict(float)
        doc_results = {}
        
        k = 60  # RRF parameter
        
        # Process dense results
        for result in dense_results:
            doc_id = result.document.id
            rrf_score = weights['dense'] / (k + result.rank)
            doc_scores[doc_id] += rrf_score
            doc_results[doc_id] = result
        
        # Process sparse results
        for result in sparse_results:
            doc_id = result.document.id
            rrf_score = weights['sparse'] / (k + result.rank)
            doc_scores[doc_id] += rrf_score
            if doc_id not in doc_results:
                doc_results[doc_id] = result
        
        # Process graph results
        for result in graph_results:
            doc_id = result.document.id
            rrf_score = weights['graph'] / (k + result.rank)
            doc_scores[doc_id] += rrf_score
            if doc_id not in doc_results:
                doc_results[doc_id] = result
        
        # Sort by combined score
        sorted_docs = sorted(doc_scores.items(), key=lambda x: x[1], reverse=True)
        
        # Create final results
        final_results = []
        for i, (doc_id, score) in enumerate(sorted_docs[:top_k]):
            result = doc_results[doc_id]
            result.score = score
            result.rank = i + 1
            result.retrieval_method = 'hybrid_rrrf'
            result.explanation = f'Hybrid RRF score: {score:.3f}'
            result.confidence = min(score * 2, 1.0)  # Scale confidence
            final_results.append(result)
        
        return final_results

class AdvancedVectorDB:
    """
    Advanced Vector Database with RAG 2.0, Graph RAG, and Hybrid Search
    """
    
    def __init__(self, persist_directory: str = "./chroma_db"):
        self.persist_directory = persist_directory
        self.embedding_engine = AdvancedEmbeddingEngine()
        self.knowledge_graph = KnowledgeGraphEngine()
        self.hybrid_search = HybridSearchEngine(self.embedding_engine, self.knowledge_graph)
        
        # Initialize ChromaDB for additional vector storage
        self.chroma_client = chromadb.PersistentClient(
            path=persist_directory,
            settings=Settings(
                anonymized_telemetry=False,
                allow_reset=True
            )
        )
        
        # Create collections for different domains
        self.collections = {}
        self._init_collections()
        
        # Cache for frequently accessed data
        self.cache = {}
        self.cache_expiry = {}
        self.cache_duration = timedelta(hours=1)
        
        logger.info("AdvancedVectorDB initialized successfully")
    
    def _init_collections(self):
        """Initialize ChromaDB collections for different domains"""
        domains = ['general', 'finance', 'conversation', 'user_preferences', 'transactions']
        
        for domain in domains:
            try:
                self.collections[domain] = self.chroma_client.get_or_create_collection(
                    name=f"finvoice_{domain}",
                    metadata={"domain": domain, "created_at": datetime.now().isoformat()}
                )
                logger.info(f"Initialized collection: {domain}")
            except Exception as e:
                logger.error(f"Failed to initialize collection {domain}: {e}")
    
    def add_document(self, document: Document, domain: str = 'general'):
        """Add document to vector database with automatic indexing"""
        try:
            # Generate embedding
            embedding = self.embedding_engine.encode(document.content, domain)
            document.embedding = embedding
            
            # Add to ChromaDB
            if domain in self.collections:
                self.collections[domain].add(
                    documents=[document.content],
                    metadatas=[document.metadata],
                    ids=[document.id],
                    embeddings=[embedding.tolist()]
                )
            
            # Extract and add entities to knowledge graph
            self._extract_and_add_entities(document)
            
            # Add to hybrid search index
            if domain == 'general':
                self.hybrid_search.index_documents([document])
            
            logger.info(f"Added document {document.id} to {domain} collection")
            
        except Exception as e:
            logger.error(f"Failed to add document {document.id}: {e}")
            raise
    
    def add_documents_batch(self, documents: List[Document], domain: str = 'general'):
        """Add multiple documents in batch for efficiency"""
        try:
            # Generate embeddings in batch
            contents = [doc.content for doc in documents]
            embeddings = self.embedding_engine.encode_batch(contents, domain)
            
            # Prepare data for ChromaDB
            ids = [doc.id for doc in documents]
            metadatas = [doc.metadata for doc in documents]
            
            # Add to ChromaDB
            if domain in self.collections:
                self.collections[domain].add(
                    documents=contents,
                    metadatas=metadatas,
                    ids=ids,
                    embeddings=embeddings.tolist()
                )
            
            # Process knowledge graph entities
            for i, doc in enumerate(documents):
                doc.embedding = embeddings[i]
                self._extract_and_add_entities(doc)
            
            # Add to hybrid search index
            if domain == 'general':
                self.hybrid_search.index_documents(documents)
            
            logger.info(f"Added {len(documents)} documents to {domain} collection")
            
        except Exception as e:
            logger.error(f"Failed to add documents batch: {e}")
            raise
    
    def _extract_and_add_entities(self, document: Document):
        """Extract entities from document and add to knowledge graph"""
        # Simple entity extraction (can be enhanced with NLP models)
        content = document.content.lower()
        
        # Financial entities
        if 'expense' in content or 'payment' in content:
            entity_id = f"expense_{document.id}"
            self.knowledge_graph.add_entity(
                entity_id, 'expense',
                {'amount': document.metadata.get('amount', 0),
                 'category': document.metadata.get('category', 'unknown')}
            )
        
        # User entities
        if 'user' in document.metadata:
            user_id = f"user_{document.metadata['user']}"
            self.knowledge_graph.add_entity(
                user_id, 'user',
                {'trust_level': document.metadata.get('trust_level', 0)}
            )
        
        # Category entities
        category = document.metadata.get('category')
        if category:
            category_id = f"category_{category}"
            self.knowledge_graph.add_entity(
                category_id, 'category',
                {'name': category}
            )
    
    def search(self, query: str, domain: str = 'general', 
               method: str = 'hybrid', top_k: int = 10, 
               filters: Dict[str, Any] = None) -> List[SearchResult]:
        """
        Advanced search with multiple retrieval methods
        
        Args:
            query: Search query
            domain: Domain to search in
            method: 'hybrid', 'dense', 'sparse', 'graph', or 'chromadb'
            top_k: Number of results to return
            filters: Additional filters to apply
        """
        cache_key = hashlib.md5(f"{query}_{domain}_{method}_{top_k}".encode()).hexdigest()
        
        # Check cache
        if cache_key in self.cache and datetime.now() < self.cache_expiry[cache_key]:
            logger.info(f"Returning cached results for query: {query[:50]}...")
            return self.cache[cache_key]
        
        try:
            if method == 'hybrid':
                results = self.hybrid_search.hybrid_search(query, top_k)
            elif method == 'dense':
                results = self.hybrid_search.dense_search(query, top_k, domain)
            elif method == 'sparse':
                results = self.hybrid_search.sparse_search(query, top_k)
            elif method == 'graph':
                results = self.hybrid_search.graph_search(query, top_k)
            elif method == 'chromadb':
                results = self._chromadb_search(query, domain, top_k, filters)
            else:
                raise ValueError(f"Unknown search method: {method}")
            
            # Apply filters
            if filters:
                results = self._apply_filters(results, filters)
            
            # Cache results
            self.cache[cache_key] = results
            self.cache_expiry[cache_key] = datetime.now() + self.cache_duration
            
            logger.info(f"Search completed: {len(results)} results for '{query[:50]}...'")
            return results
            
        except Exception as e:
            logger.error(f"Search failed for query '{query}': {e}")
            return []
    
    def _chromadb_search(self, query: str, domain: str, top_k: int, 
                        filters: Dict[str, Any] = None) -> List[SearchResult]:
        """Search using ChromaDB"""
        if domain not in self.collections:
            return []
        
        # Perform vector search
        query_embedding = self.embedding_engine.encode(query, domain)
        
        search_kwargs = {
            'query_embeddings': [query_embedding.tolist()],
            'n_results': top_k
        }
        
        if filters:
            search_kwargs['where'] = filters
        
        results = self.collections[domain].query(**search_kwargs)
        
        # Convert to SearchResult objects
        search_results = []
        
        if results['documents'] and results['documents'][0]:
            for i, (doc_content, metadata, distance) in enumerate(
                zip(results['documents'][0], results['metadatas'][0], results['distances'][0])
            ):
                doc = Document(
                    id=results['ids'][0][i],
                    content=doc_content,
                    metadata=metadata or {}
                )
                
                # Convert distance to similarity score
                score = 1.0 / (1.0 + distance)
                
                search_results.append(SearchResult(
                    document=doc,
                    score=score,
                    rank=i + 1,
                    retrieval_method='chromadb_vector',
                    explanation=f'Vector similarity search (distance: {distance:.3f})',
                    confidence=min(score, 1.0)
                ))
        
        return search_results
    
    def _apply_filters(self, results: List[SearchResult], filters: Dict[str, Any]) -> List[SearchResult]:
        """Apply additional filters to search results"""
        filtered_results = []
        
        for result in results:
            include = True
            
            for key, value in filters.items():
                if key in result.document.metadata:
                    if isinstance(value, list):
                        if result.document.metadata[key] not in value:
                            include = False
                            break
                    else:
                        if result.document.metadata[key] != value:
                            include = False
                            break
            
            if include:
                filtered_results.append(result)
        
        return filtered_results
    
    def get_similar_documents(self, document_id: str, domain: str = 'general', 
                             top_k: int = 5) -> List[SearchResult]:
        """Find similar documents to a given document"""
        try:
            # Get the document embedding
            doc_embedding = None
            if domain in self.collections:
                results = self.collections[domain].get(ids=[document_id], include=['embeddings'])
                if results['embeddings']:
                    doc_embedding = np.array(results['embeddings'][0])
            
            if doc_embedding is None:
                return []
            
            # Search for similar documents using the embedding
            similar_results = self.collections[domain].query(
                query_embeddings=[doc_embedding.tolist()],
                n_results=top_k + 1  # +1 to exclude the original document
            )
            
            search_results = []
            for i, (doc_id, content, metadata, distance) in enumerate(
                zip(similar_results['ids'][0], similar_results['documents'][0],
                    similar_results['metadatas'][0], similar_results['distances'][0])
            ):
                if doc_id != document_id:  # Exclude the original document
                    doc = Document(id=doc_id, content=content, metadata=metadata or {})
                    score = 1.0 / (1.0 + distance)
                    
                    search_results.append(SearchResult(
                        document=doc,
                        score=score,
                        rank=len(search_results) + 1,
                        retrieval_method='similarity_search',
                        explanation=f'Document similarity (distance: {distance:.3f})',
                        confidence=min(score, 1.0)
                    ))
            
            return search_results[:top_k]
            
        except Exception as e:
            logger.error(f"Failed to find similar documents for {document_id}: {e}")
            return []
    
    def get_document_by_id(self, document_id: str, domain: str = 'general') -> Optional[Document]:
        """Retrieve a document by its ID"""
        try:
            if domain in self.collections:
                results = self.collections[domain].get(
                    ids=[document_id],
                    include=['documents', 'metadatas', 'embeddings']
                )
                
                if results['documents']:
                    doc = Document(
                        id=document_id,
                        content=results['documents'][0],
                        metadata=results['metadatas'][0] or {},
                        embedding=np.array(results['embeddings'][0]) if results['embeddings'] else None
                    )
                    return doc
            
            return None
            
        except Exception as e:
            logger.error(f"Failed to retrieve document {document_id}: {e}")
            return None
    
    def update_document(self, document_id: str, content: str = None, 
                       metadata: Dict[str, Any] = None, domain: str = 'general'):
        """Update an existing document"""
        try:
            if domain not in self.collections:
                raise ValueError(f"Domain {domain} not found")
            
            update_data = {}
            
            if content is not None:
                # Generate new embedding
                embedding = self.embedding_engine.encode(content, domain)
                update_data['documents'] = [content]
                update_data['embeddings'] = [embedding.tolist()]
            
            if metadata is not None:
                update_data['metadatas'] = [metadata]
            
            if update_data:
                self.collections[domain].update(ids=[document_id], **update_data)
                logger.info(f"Updated document {document_id} in {domain}")
            
        except Exception as e:
            logger.error(f"Failed to update document {document_id}: {e}")
            raise
    
    def delete_document(self, document_id: str, domain: str = 'general'):
        """Delete a document from the database"""
        try:
            if domain in self.collections:
                self.collections[domain].delete(ids=[document_id])
                logger.info(f"Deleted document {document_id} from {domain}")
            
        except Exception as e:
            logger.error(f"Failed to delete document {document_id}: {e}")
            raise
    
    def get_collection_stats(self, domain: str = 'general') -> Dict[str, Any]:
        """Get statistics about a collection"""
        try:
            if domain not in self.collections:
                return {}
            
            collection = self.collections[domain]
            count = collection.count()
            
            return {
                'domain': domain,
                'document_count': count,
                'created_at': collection.metadata.get('created_at'),
                'last_updated': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Failed to get stats for {domain}: {e}")
            return {}
    
    def clear_cache(self):
        """Clear the search cache"""
        self.cache.clear()
        self.cache_expiry.clear()
        logger.info("Search cache cleared")
    
    def get_recommendations(self, user_id: str, context: Dict[str, Any], 
                          top_k: int = 10) -> List[SearchResult]:
        """Get personalized recommendations based on user context and history"""
        try:
            # Build recommendation query from context
            query_parts = []
            
            if 'recent_transactions' in context:
                categories = [t.get('category', '') for t in context['recent_transactions']]
                query_parts.append(f"transactions related to {', '.join(set(categories))}")
            
            if 'preferences' in context:
                prefs = context['preferences']
                query_parts.append(f"preferences for {', '.join(prefs)}")
            
            if 'current_goal' in context:
                query_parts.append(f"helping with {context['current_goal']}")
            
            recommendation_query = ' '.join(query_parts) if query_parts else 'general recommendations'
            
            # Search for relevant content
            results = self.search(
                query=recommendation_query,
                domain='general',
                method='hybrid',
                top_k=top_k * 2  # Get more results for filtering
            )
            
            # Apply user-specific filtering and ranking
            filtered_results = []
            for result in results:
                # Skip if user has already seen this content recently
                if self._user_has_seen_recently(user_id, result.document.id):
                    continue
                
                # Boost score based on user preferences
                preference_boost = self._calculate_preference_boost(
                    result.document, context.get('preferences', [])
                )
                result.score *= (1.0 + preference_boost)
                
                filtered_results.append(result)
            
            # Re-sort and limit results
            filtered_results.sort(key=lambda x: x.score, reverse=True)
            return filtered_results[:top_k]
            
        except Exception as e:
            logger.error(f"Failed to generate recommendations for user {user_id}: {e}")
            return []
    
    def _user_has_seen_recently(self, user_id: str, document_id: str) -> bool:
        """Check if user has seen this document recently (simplified implementation)"""
        # In a real implementation, this would check a user interaction database
        return False
    
    def _calculate_preference_boost(self, document: Document, preferences: List[str]) -> float:
        """Calculate boost score based on user preferences"""
        if not preferences:
            return 0.0
        
        content_lower = document.content.lower()
        category = document.metadata.get('category', '').lower()
        
        boost = 0.0
        for pref in preferences:
            pref_lower = pref.lower()
            if pref_lower in content_lower or pref_lower == category:
                boost += 0.1
        
        return min(boost, 0.5)  # Cap boost at 50%

# Factory function for easy initialization
def create_vector_db(persist_directory: str = "./chroma_db") -> AdvancedVectorDB:
    """Create and initialize the advanced vector database"""
    return AdvancedVectorDB(persist_directory)