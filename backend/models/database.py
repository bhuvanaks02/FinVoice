"""
Complete Database Models and Operations for FinVoice
Handles all database operations with PostgreSQL and Redis
"""

import os
import json
import uuid
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Tuple
from decimal import Decimal
import psycopg2
from psycopg2.extras import RealDictCursor, Json
import redis
from dataclasses import dataclass, asdict
from enum import Enum

logger = logging.getLogger(__name__)

class TransactionStatus(Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    FAILED = "failed"
    CANCELLED = "cancelled"

class ExpenseCategory(Enum):
    FOOD = "food"
    TRAVEL = "travel"
    SHOPPING = "shopping"
    ENTERTAINMENT = "entertainment"
    BILLS = "bills"
    MEDICAL = "medical"
    EDUCATION = "education"
    OTHER = "other"

@dataclass
class User:
    id: str
    username: str
    email: str
    full_name: Optional[str] = None
    phone_number: Optional[str] = None
    wallet_address: Optional[str] = None
    role: str = "user"
    is_verified: bool = False
    is_active: bool = True
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

@dataclass
class Expense:
    id: str
    user_id: str
    title: str
    description: Optional[str]
    amount: Decimal
    category: ExpenseCategory
    payment_method: Optional[str]
    merchant_name: Optional[str]
    location: Optional[str]
    receipt_url: Optional[str]
    transaction_hash: Optional[str]
    blockchain_status: TransactionStatus = TransactionStatus.PENDING
    tags: List[str] = None
    metadata: Dict[str, Any] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

@dataclass
class Settlement:
    id: str
    user_id: str
    expense_ids: List[str]
    total_amount: Decimal
    settl_tokens_earned: Decimal
    transaction_hash: Optional[str]
    block_number: Optional[int]
    gas_used: Optional[int]
    gas_price: Optional[int]
    status: TransactionStatus = TransactionStatus.PENDING
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

class DatabaseManager:
    """Complete database operations manager"""
    
    def __init__(self, database_url: str, redis_url: str):
        self.database_url = database_url
        self.redis_client = redis.from_url(redis_url)
        self._init_database()
        
    def _init_database(self):
        """Initialize all database tables and indexes"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # Enable required extensions
            cursor.execute("CREATE EXTENSION IF NOT EXISTS \"uuid-ossp\"")
            cursor.execute("CREATE EXTENSION IF NOT EXISTS \"pgcrypto\"")
            cursor.execute("CREATE EXTENSION IF NOT EXISTS \"vector\"")
            
            # Create complete users table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                    username VARCHAR(50) UNIQUE NOT NULL,
                    email VARCHAR(255) UNIQUE NOT NULL,
                    password_hash VARCHAR(255) NOT NULL,
                    full_name VARCHAR(255),
                    phone_number VARCHAR(20),
                    profile_picture_url TEXT,
                    wallet_address VARCHAR(42) UNIQUE,
                    role VARCHAR(20) DEFAULT 'user',
                    is_verified BOOLEAN DEFAULT FALSE,
                    is_active BOOLEAN DEFAULT TRUE,
                    totp_secret VARCHAR(32),
                    backup_codes TEXT[],
                    last_login TIMESTAMP,
                    failed_login_attempts INTEGER DEFAULT 0,
                    account_locked_until TIMESTAMP,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Create expenses table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS expenses (
                    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    title VARCHAR(255) NOT NULL,
                    description TEXT,
                    amount DECIMAL(12, 2) NOT NULL,
                    category VARCHAR(50) NOT NULL,
                    payment_method VARCHAR(50),
                    merchant_name VARCHAR(255),
                    location TEXT,
                    receipt_url TEXT,
                    transaction_hash VARCHAR(66),
                    blockchain_status VARCHAR(20) DEFAULT 'pending',
                    tags TEXT[],
                    metadata JSONB,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Create settlements table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS settlements (
                    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    expense_ids UUID[] NOT NULL,
                    total_amount DECIMAL(12, 2) NOT NULL,
                    settl_tokens_earned DECIMAL(18, 8) DEFAULT 0,
                    transaction_hash VARCHAR(66),
                    block_number BIGINT,
                    gas_used BIGINT,
                    gas_price BIGINT,
                    status VARCHAR(20) DEFAULT 'pending',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Create user_sessions table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS user_sessions (
                    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    session_token VARCHAR(255) UNIQUE NOT NULL,
                    refresh_token VARCHAR(255) UNIQUE,
                    expires_at TIMESTAMP NOT NULL,
                    device_info JSONB,
                    ip_address INET,
                    user_agent TEXT,
                    is_active BOOLEAN DEFAULT TRUE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Create document_embeddings table for vector search
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS document_embeddings (
                    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
                    document_type VARCHAR(50) NOT NULL,
                    content TEXT NOT NULL,
                    metadata JSONB,
                    embedding vector(1536),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Create knowledge_graph table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS knowledge_graph (
                    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
                    entity_type VARCHAR(50) NOT NULL,
                    entity_name VARCHAR(255) NOT NULL,
                    properties JSONB,
                    relationships JSONB,
                    confidence_score DECIMAL(3, 2) DEFAULT 0.5,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Create audit_logs table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS audit_logs (
                    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
                    action VARCHAR(100) NOT NULL,
                    resource_type VARCHAR(50),
                    resource_id VARCHAR(255),
                    details JSONB,
                    ip_address INET,
                    user_agent TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Create smart_contract_events table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS smart_contract_events (
                    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                    contract_address VARCHAR(42) NOT NULL,
                    event_name VARCHAR(100) NOT NULL,
                    transaction_hash VARCHAR(66) NOT NULL,
                    block_number BIGINT NOT NULL,
                    block_hash VARCHAR(66) NOT NULL,
                    log_index INTEGER NOT NULL,
                    event_data JSONB NOT NULL,
                    processed BOOLEAN DEFAULT FALSE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(transaction_hash, log_index)
                )
            """)
            
            # Create group expense tables
            self._create_group_tables(cursor)
            
            # Create commerce tables
            self._create_commerce_tables(cursor)
            
            # Create AA integration tables
            self._create_aa_tables(cursor)
            
            # Create comprehensive indexes
            self._create_indexes(cursor)
            
            # Create triggers for updated_at
            self._create_triggers(cursor)
            
            # Insert default data
            self._insert_default_data(cursor)
            
            conn.commit()
            conn.close()
            
            logger.info("Database initialized successfully with all tables and indexes")
            
        except Exception as e:
            logger.error(f"Database initialization failed: {e}")
            raise
    
    def _create_indexes(self, cursor):
        """Create all performance indexes"""
        indexes = [
            # Users indexes
            "CREATE INDEX IF NOT EXISTS idx_users_email ON users(email)",
            "CREATE INDEX IF NOT EXISTS idx_users_username ON users(username)",
            "CREATE INDEX IF NOT EXISTS idx_users_wallet_address ON users(wallet_address)",
            "CREATE INDEX IF NOT EXISTS idx_users_created_at ON users(created_at)",
            "CREATE INDEX IF NOT EXISTS idx_users_role ON users(role)",
            
            # Expenses indexes
            "CREATE INDEX IF NOT EXISTS idx_expenses_user_id ON expenses(user_id)",
            "CREATE INDEX IF NOT EXISTS idx_expenses_category ON expenses(category)",
            "CREATE INDEX IF NOT EXISTS idx_expenses_created_at ON expenses(created_at)",
            "CREATE INDEX IF NOT EXISTS idx_expenses_amount ON expenses(amount)",
            "CREATE INDEX IF NOT EXISTS idx_expenses_blockchain_status ON expenses(blockchain_status)",
            "CREATE INDEX IF NOT EXISTS idx_expenses_transaction_hash ON expenses(transaction_hash)",
            
            # Settlements indexes
            "CREATE INDEX IF NOT EXISTS idx_settlements_user_id ON settlements(user_id)",
            "CREATE INDEX IF NOT EXISTS idx_settlements_status ON settlements(status)",
            "CREATE INDEX IF NOT EXISTS idx_settlements_created_at ON settlements(created_at)",
            "CREATE INDEX IF NOT EXISTS idx_settlements_transaction_hash ON settlements(transaction_hash)",
            
            # Sessions indexes
            "CREATE INDEX IF NOT EXISTS idx_user_sessions_user_id ON user_sessions(user_id)",
            "CREATE INDEX IF NOT EXISTS idx_user_sessions_session_token ON user_sessions(session_token)",
            "CREATE INDEX IF NOT EXISTS idx_user_sessions_expires_at ON user_sessions(expires_at)",
            "CREATE INDEX IF NOT EXISTS idx_user_sessions_is_active ON user_sessions(is_active)",
            
            # Vector database indexes
            "CREATE INDEX IF NOT EXISTS idx_document_embeddings_user_id ON document_embeddings(user_id)",
            "CREATE INDEX IF NOT EXISTS idx_document_embeddings_document_type ON document_embeddings(document_type)",
            
            # Knowledge graph indexes
            "CREATE INDEX IF NOT EXISTS idx_knowledge_graph_user_id ON knowledge_graph(user_id)",
            "CREATE INDEX IF NOT EXISTS idx_knowledge_graph_entity_type ON knowledge_graph(entity_type)",
            
            # Audit logs indexes
            "CREATE INDEX IF NOT EXISTS idx_audit_logs_user_id ON audit_logs(user_id)",
            "CREATE INDEX IF NOT EXISTS idx_audit_logs_action ON audit_logs(action)",
            "CREATE INDEX IF NOT EXISTS idx_audit_logs_created_at ON audit_logs(created_at)",
            
            # Smart contract events indexes
            "CREATE INDEX IF NOT EXISTS idx_contract_events_address ON smart_contract_events(contract_address)",
            "CREATE INDEX IF NOT EXISTS idx_contract_events_block ON smart_contract_events(block_number)",
            "CREATE INDEX IF NOT EXISTS idx_contract_events_processed ON smart_contract_events(processed)",
        ]
        
        for index_sql in indexes:
            cursor.execute(index_sql)
        
        # Vector similarity index
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_document_embeddings_vector 
            ON document_embeddings USING ivfflat (embedding vector_cosine_ops)
            WITH (lists = 100)
        """)
    
    def _create_triggers(self, cursor):
        """Create update triggers"""
        cursor.execute("""
            CREATE OR REPLACE FUNCTION update_updated_at_column()
            RETURNS TRIGGER AS $$
            BEGIN
                NEW.updated_at = CURRENT_TIMESTAMP;
                RETURN NEW;
            END;
            $$ language 'plpgsql'
        """)
        
        # Create triggers for all tables with updated_at
        tables = ['users', 'expenses', 'settlements', 'user_sessions', 'knowledge_graph']
        for table in tables:
            cursor.execute(f"""
                DROP TRIGGER IF EXISTS update_{table}_updated_at ON {table};
                CREATE TRIGGER update_{table}_updated_at 
                BEFORE UPDATE ON {table}
                FOR EACH ROW EXECUTE FUNCTION update_updated_at_column()
            """)
    
    def _create_group_tables(self, cursor):
        """Create group expense management tables"""
        # Create expense groups table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS expense_groups (
                id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                name VARCHAR(100) NOT NULL,
                description TEXT,
                creator_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                max_expense_limit DECIMAL(12, 2) DEFAULT 10000,
                require_approval BOOLEAN DEFAULT FALSE,
                auto_settle_days INTEGER DEFAULT 7,
                active BOOLEAN DEFAULT TRUE,
                group_image_url TEXT,
                invite_code VARCHAR(10) UNIQUE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create group members table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS group_members (
                id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                group_id UUID NOT NULL REFERENCES expense_groups(id) ON DELETE CASCADE,
                user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                role VARCHAR(20) DEFAULT 'member',
                status VARCHAR(20) DEFAULT 'active',
                joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                left_at TIMESTAMP,
                UNIQUE(group_id, user_id)
            )
        """)
        
        # Create group expenses table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS group_expenses (
                id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                group_id UUID NOT NULL REFERENCES expense_groups(id) ON DELETE CASCADE,
                created_by UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                title VARCHAR(200) NOT NULL,
                description TEXT,
                amount DECIMAL(12, 2) NOT NULL,
                category VARCHAR(50),
                receipt_url TEXT,
                split_type VARCHAR(20) DEFAULT 'equal',
                status VARCHAR(20) DEFAULT 'pending',
                settled_at TIMESTAMP,
                setl_tokens_earned DECIMAL(18, 8) DEFAULT 0,
                external_payment_id VARCHAR(100),
                expense_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create expense splits table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS expense_splits (
                id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                expense_id UUID NOT NULL REFERENCES group_expenses(id) ON DELETE CASCADE,
                user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                amount_owed DECIMAL(12, 2) NOT NULL,
                amount_paid DECIMAL(12, 2) DEFAULT 0,
                settled BOOLEAN DEFAULT FALSE,
                settled_at TIMESTAMP,
                payment_method VARCHAR(50),
                payment_reference VARCHAR(100),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create user balances table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS user_balances (
                id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                balance DECIMAL(12, 2) DEFAULT 0,
                setl_tokens DECIMAL(18, 8) DEFAULT 0,
                staked_setl DECIMAL(18, 8) DEFAULT 0,
                trust_level VARCHAR(20) DEFAULT 'bronze',
                trust_score DECIMAL(5, 2) DEFAULT 0,
                max_group_expense DECIMAL(12, 2) DEFAULT 1000,
                total_spent DECIMAL(12, 2) DEFAULT 0,
                total_settled DECIMAL(12, 2) DEFAULT 0,
                penalty_count INTEGER DEFAULT 0,
                reward_count INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user_id)
            )
        """)
        
        # Create payment transactions table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS payment_transactions (
                id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                expense_id UUID REFERENCES group_expenses(id) ON DELETE SET NULL,
                transaction_type VARCHAR(50) NOT NULL,
                amount DECIMAL(12, 2) NOT NULL,
                description TEXT NOT NULL,
                razorpay_order_id VARCHAR(100),
                razorpay_payment_id VARCHAR(100),
                razorpay_signature TEXT,
                status VARCHAR(20) DEFAULT 'pending',
                setl_tokens_rewarded DECIMAL(18, 8) DEFAULT 0,
                metadata JSONB,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                completed_at TIMESTAMP
            )
        """)
    
    def _create_commerce_tables(self, cursor):
        """Create commerce and user preferences tables"""
        # Create user app preferences table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS user_app_preferences (
                id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                service_type VARCHAR(50) NOT NULL,
                preferred_apps TEXT[] NOT NULL DEFAULT '{}',
                fallback_apps TEXT[] DEFAULT '{}',
                auto_select_primary BOOLEAN DEFAULT TRUE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user_id, service_type)
            )
        """)
        
        # Create commerce orders table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS commerce_orders (
                id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                service_type VARCHAR(50) NOT NULL,
                service_provider VARCHAR(50) NOT NULL,
                order_details JSONB NOT NULL,
                amount DECIMAL(12, 2) NOT NULL,
                currency VARCHAR(3) DEFAULT 'INR',
                status VARCHAR(50) DEFAULT 'pending',
                external_order_id VARCHAR(255),
                payment_method VARCHAR(50),
                payment_id VARCHAR(255),
                deep_link_url TEXT,
                tracking_url TEXT,
                delivery_address JSONB,
                estimated_delivery TIMESTAMP,
                actual_delivery TIMESTAMP,
                setl_tokens_earned DECIMAL(18, 8) DEFAULT 0,
                group_expense_id UUID REFERENCES group_expenses(id),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create order tracking table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS order_tracking (
                id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                order_id UUID NOT NULL REFERENCES commerce_orders(id) ON DELETE CASCADE,
                status VARCHAR(100) NOT NULL,
                description TEXT,
                location TEXT,
                estimated_time TIMESTAMP,
                tracking_data JSONB,
                scraped_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create user preferences table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS user_commerce_preferences (
                id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                preference_type VARCHAR(50) NOT NULL,
                preference_data JSONB NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user_id, preference_type)
            )
        """)
        
        # Create conversation context table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS conversation_context (
                id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                session_id VARCHAR(100) NOT NULL,
                context_type VARCHAR(50) NOT NULL,
                context_data JSONB NOT NULL,
                expires_at TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create group invitations table for OTP system
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS group_invitations (
                id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                invitation_id VARCHAR(100) UNIQUE NOT NULL,
                group_id UUID NOT NULL REFERENCES expense_groups(id) ON DELETE CASCADE,
                inviter_user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                invitee_username VARCHAR(50) NOT NULL,
                invitee_contact VARCHAR(100) NOT NULL,
                otp_code VARCHAR(10) NOT NULL,
                expires_at TIMESTAMP NOT NULL,
                status VARCHAR(20) DEFAULT 'pending',
                failed_attempts INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create credential collection state table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS user_credential_state (
                id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                platform VARCHAR(50) NOT NULL,
                state JSONB NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user_id, platform)
            )
        """)
        
        # Create platform sessions table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS platform_sessions (
                id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                platform VARCHAR(50) NOT NULL,
                session_data JSONB NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user_id, platform)
            )
        """)
        
        # Create voice preferences table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS user_voice_preferences (
                id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                preferences JSONB NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user_id)
            )
        """)
        
        # Create conversation memory table for advanced RAG
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS conversation_memory (
                id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                message_content TEXT NOT NULL,
                response_content TEXT NOT NULL,
                embedding vector(384),
                context_data JSONB,
                importance_score DECIMAL(3,2) DEFAULT 1.0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create PoS (Proof of Settlement) tables
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS user_pos_reputation (
                id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE UNIQUE,
                average_score DECIMAL(5,2) NOT NULL DEFAULT 0.0,
                settlement_count INTEGER DEFAULT 0,
                pos_tier VARCHAR(20) DEFAULT 'Bronze',
                tier_multiplier DECIMAL(3,1) DEFAULT 1.0,
                total_setl_earned DECIMAL(18,8) DEFAULT 0.0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS settlement_proofs (
                id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                settlement_id VARCHAR(100) UNIQUE NOT NULL,
                user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                proof_hash VARCHAR(64) NOT NULL,
                proof_data JSONB NOT NULL,
                pos_score DECIMAL(5,2) NOT NULL,
                setl_reward DECIMAL(18,8) NOT NULL,
                blockchain_tx VARCHAR(66),
                verified BOOLEAN DEFAULT FALSE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS pos_score_breakdowns (
                id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                settlement_id VARCHAR(100),
                components JSONB NOT NULL,
                total_score DECIMAL(5,2) NOT NULL,
                calculated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS notifications (
                id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                type VARCHAR(50) NOT NULL,
                title VARCHAR(200),
                message TEXT,
                data JSONB,
                read BOOLEAN DEFAULT FALSE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create spending analytics tables
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS user_budgets (
                id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                category VARCHAR(50) NOT NULL,
                amount DECIMAL(15,2) NOT NULL,
                period VARCHAR(20) DEFAULT 'monthly',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user_id, category)
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS financial_goals (
                id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                category VARCHAR(50) NOT NULL,
                target_amount DECIMAL(15,2) NOT NULL,
                current_amount DECIMAL(15,2) DEFAULT 0.0,
                deadline DATE,
                active BOOLEAN DEFAULT TRUE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS pending_setl_rewards (
                id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE UNIQUE,
                reward_data JSONB NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create security tables
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS security_sessions (
                id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                session_id VARCHAR(64) UNIQUE NOT NULL,
                user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                platform VARCHAR(50) NOT NULL,
                encrypted_credentials TEXT NOT NULL,
                session_key TEXT NOT NULL,
                expires_at TIMESTAMP NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_accessed TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                access_count INTEGER DEFAULT 0,
                device_fingerprint VARCHAR(64),
                ip_address INET,
                status VARCHAR(20) DEFAULT 'active',
                revoked_at TIMESTAMP,
                revoke_reason VARCHAR(100)
            )
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_security_sessions_user_platform 
            ON security_sessions(user_id, platform, status);
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS security_events (
                id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                event_id VARCHAR(32) UNIQUE NOT NULL,
                user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                event_type VARCHAR(50) NOT NULL,
                severity VARCHAR(20) NOT NULL,
                details JSONB NOT NULL,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                ip_address INET,
                user_agent TEXT
            )
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_security_events_user_timestamp 
            ON security_events(user_id, timestamp DESC);
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_security_events_severity 
            ON security_events(severity, timestamp DESC);
        """)
    
    def _create_aa_tables(self, cursor):
        """Create Account Aggregator integration tables"""
        # Create AA consent management table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS aa_consents (
                id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                consent_id VARCHAR(255) UNIQUE NOT NULL,
                consent_status VARCHAR(50) NOT NULL DEFAULT 'PENDING',
                consent_start DATE NOT NULL,
                consent_expiry DATE NOT NULL,
                data_frequency VARCHAR(50) DEFAULT 'DAILY',
                accounts_requested TEXT[] DEFAULT '{}',
                purpose TEXT,
                consent_data JSONB,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create AA linked accounts table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS aa_linked_accounts (
                id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                account_id VARCHAR(255) NOT NULL,
                account_type VARCHAR(50) DEFAULT 'SAVINGS',
                bank_name VARCHAR(255) NOT NULL,
                account_number_masked VARCHAR(50),
                aa_consent_id VARCHAR(255) REFERENCES aa_consents(consent_id),
                is_active BOOLEAN DEFAULT TRUE,
                balance DECIMAL(15, 2) DEFAULT 0,
                last_synced TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user_id, account_id)
            )
        """)
        
        # Create AA transactions table for raw transaction data
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS aa_transactions (
                id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                account_id VARCHAR(255) NOT NULL,
                transaction_id VARCHAR(255) NOT NULL,
                transaction_date TIMESTAMP NOT NULL,
                amount DECIMAL(15, 2) NOT NULL,
                transaction_type VARCHAR(20) NOT NULL,
                description TEXT,
                reference_number VARCHAR(255),
                balance_after DECIMAL(15, 2),
                raw_data JSONB,
                is_processed BOOLEAN DEFAULT FALSE,
                processed_at TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(transaction_id, account_id)
            )
        """)
        
        # Create AA sync status table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS aa_sync_status (
                id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                account_id VARCHAR(255) NOT NULL,
                last_sync_date TIMESTAMP NOT NULL,
                sync_status VARCHAR(50) NOT NULL DEFAULT 'SUCCESS',
                transactions_fetched INTEGER DEFAULT 0,
                error_message TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Add indexes for AA tables
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_aa_consents_user_id ON aa_consents(user_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_aa_consents_status ON aa_consents(consent_status)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_aa_linked_accounts_user_id ON aa_linked_accounts(user_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_aa_linked_accounts_active ON aa_linked_accounts(is_active)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_aa_transactions_user_id ON aa_transactions(user_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_aa_transactions_date ON aa_transactions(transaction_date)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_aa_transactions_processed ON aa_transactions(is_processed)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_aa_sync_status_user_id ON aa_sync_status(user_id)")
    
    def _insert_default_data(self, cursor):
        """Insert default system data"""
        # Insert default admin user if not exists
        cursor.execute("""
            INSERT INTO users (username, email, password_hash, full_name, role, is_verified, is_active)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (email) DO NOTHING
            RETURNING id
        """, (
            'admin',
            'admin@finvoice.com',
            '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/VUPVKaGfvbGzRAJA6',  # admin123
            'System Administrator',
            'admin',
            True,
            True
        ))
        
        admin_result = cursor.fetchone()
        if admin_result:
            admin_id = admin_result[0]
            # Create admin balance record
            cursor.execute("""
                INSERT INTO user_balances (user_id, balance, setl_tokens, trust_level, trust_score, max_group_expense)
                VALUES (%s, %s, %s, %s, %s, %s)
                ON CONFLICT (user_id) DO NOTHING
            """, (admin_id, 100000, 10000, 'diamond', 100, 100000))
    
    def get_connection(self):
        """Get database connection"""
        return psycopg2.connect(self.database_url, cursor_factory=RealDictCursor)
    
    # User operations
    def create_user(self, user_data: Dict[str, Any]) -> User:
        """Create new user"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT INTO users (username, email, password_hash, full_name, phone_number, wallet_address, role)
                VALUES (%(username)s, %(email)s, %(password_hash)s, %(full_name)s, %(phone_number)s, %(wallet_address)s, %(role)s)
                RETURNING *
            """, user_data)
            
            user_record = cursor.fetchone()
            conn.commit()
            conn.close()
            
            return User(**user_record)
            
        except Exception as e:
            logger.error(f"Failed to create user: {e}")
            raise
    
    def get_user_by_id(self, user_id: str) -> Optional[User]:
        """Get user by ID"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("SELECT * FROM users WHERE id = %s", (user_id,))
            user_record = cursor.fetchone()
            conn.close()
            
            return User(**user_record) if user_record else None
            
        except Exception as e:
            logger.error(f"Failed to get user: {e}")
            return None
    
    def get_user_by_email(self, email: str) -> Optional[User]:
        """Get user by email"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("SELECT * FROM users WHERE email = %s", (email,))
            user_record = cursor.fetchone()
            conn.close()
            
            return User(**user_record) if user_record else None
            
        except Exception as e:
            logger.error(f"Failed to get user by email: {e}")
            return None
    
    def update_user(self, user_id: str, updates: Dict[str, Any]) -> bool:
        """Update user data"""
        try:
            if not updates:
                return True
            
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # Build dynamic update query
            set_clause = ", ".join([f"{key} = %({key})s" for key in updates.keys()])
            updates['user_id'] = user_id
            
            cursor.execute(f"UPDATE users SET {set_clause} WHERE id = %(user_id)s", updates)
            success = cursor.rowcount > 0
            
            conn.commit()
            conn.close()
            
            return success
            
        except Exception as e:
            logger.error(f"Failed to update user: {e}")
            return False
    
    # Expense operations
    def create_expense(self, expense_data: Dict[str, Any]) -> Expense:
        """Create new expense"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT INTO expenses (user_id, title, description, amount, category, payment_method, 
                                    merchant_name, location, receipt_url, tags, metadata)
                VALUES (%(user_id)s, %(title)s, %(description)s, %(amount)s, %(category)s, 
                       %(payment_method)s, %(merchant_name)s, %(location)s, %(receipt_url)s, 
                       %(tags)s, %(metadata)s)
                RETURNING *
            """, expense_data)
            
            expense_record = cursor.fetchone()
            conn.commit()
            conn.close()
            
            return Expense(**expense_record)
            
        except Exception as e:
            logger.error(f"Failed to create expense: {e}")
            raise
    
    def get_user_expenses(self, user_id: str, limit: int = 50, offset: int = 0) -> List[Expense]:
        """Get user expenses with pagination"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT * FROM expenses 
                WHERE user_id = %s 
                ORDER BY created_at DESC 
                LIMIT %s OFFSET %s
            """, (user_id, limit, offset))
            
            expense_records = cursor.fetchall()
            conn.close()
            
            return [Expense(**record) for record in expense_records]
            
        except Exception as e:
            logger.error(f"Failed to get user expenses: {e}")
            return []
    
    def update_expense_blockchain_status(self, expense_id: str, transaction_hash: str, status: str) -> bool:
        """Update expense blockchain status"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                UPDATE expenses 
                SET transaction_hash = %s, blockchain_status = %s 
                WHERE id = %s
            """, (transaction_hash, status, expense_id))
            
            success = cursor.rowcount > 0
            conn.commit()
            conn.close()
            
            return success
            
        except Exception as e:
            logger.error(f"Failed to update expense status: {e}")
            return False
    
    # Settlement operations
    def create_settlement(self, settlement_data: Dict[str, Any]) -> Settlement:
        """Create new settlement"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT INTO settlements (user_id, expense_ids, total_amount, settl_tokens_earned)
                VALUES (%(user_id)s, %(expense_ids)s, %(total_amount)s, %(settl_tokens_earned)s)
                RETURNING *
            """, settlement_data)
            
            settlement_record = cursor.fetchone()
            conn.commit()
            conn.close()
            
            return Settlement(**settlement_record)
            
        except Exception as e:
            logger.error(f"Failed to create settlement: {e}")
            raise
    
    def update_settlement_blockchain_data(self, settlement_id: str, blockchain_data: Dict[str, Any]) -> bool:
        """Update settlement with blockchain data"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                UPDATE settlements 
                SET transaction_hash = %(transaction_hash)s, 
                    block_number = %(block_number)s,
                    gas_used = %(gas_used)s,
                    gas_price = %(gas_price)s,
                    status = %(status)s
                WHERE id = %(settlement_id)s
            """, {**blockchain_data, 'settlement_id': settlement_id})
            
            success = cursor.rowcount > 0
            conn.commit()
            conn.close()
            
            return success
            
        except Exception as e:
            logger.error(f"Failed to update settlement: {e}")
            return False
    
    # Analytics operations
    def get_user_analytics(self, user_id: str, days: int = 30) -> Dict[str, Any]:
        """Get user analytics for past N days"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            since_date = datetime.utcnow() - timedelta(days=days)
            
            # Total expenses
            cursor.execute("""
                SELECT COUNT(*) as count, COALESCE(SUM(amount), 0) as total
                FROM expenses 
                WHERE user_id = %s AND created_at >= %s
            """, (user_id, since_date))
            expenses_stats = cursor.fetchone()
            
            # Category breakdown
            cursor.execute("""
                SELECT category, COUNT(*) as count, SUM(amount) as total
                FROM expenses 
                WHERE user_id = %s AND created_at >= %s
                GROUP BY category
                ORDER BY total DESC
            """, (user_id, since_date))
            category_stats = cursor.fetchall()
            
            # Settlements
            cursor.execute("""
                SELECT COUNT(*) as count, COALESCE(SUM(settl_tokens_earned), 0) as total_tokens
                FROM settlements 
                WHERE user_id = %s AND created_at >= %s
            """, (user_id, since_date))
            settlement_stats = cursor.fetchone()
            
            conn.close()
            
            return {
                'period_days': days,
                'expenses': {
                    'count': expenses_stats['count'],
                    'total_amount': float(expenses_stats['total']),
                    'by_category': [dict(row) for row in category_stats]
                },
                'settlements': {
                    'count': settlement_stats['count'],
                    'total_tokens': float(settlement_stats['total_tokens'])
                }
            }
            
        except Exception as e:
            logger.error(f"Failed to get user analytics: {e}")
            return {}
    
    # Group operations
    def create_group(self, group_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create new expense group"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # Generate unique invite code
            invite_code = self._generate_invite_code()
            
            cursor.execute("""
                INSERT INTO expense_groups (name, description, creator_id, max_expense_limit, 
                                          require_approval, invite_code)
                VALUES (%(name)s, %(description)s, %(creator_id)s, %(max_expense_limit)s, 
                       %(require_approval)s, %(invite_code)s)
                RETURNING *
            """, {
                **group_data,
                'invite_code': invite_code
            })
            
            group = cursor.fetchone()
            group_id = group['id']
            
            # Add creator as admin member
            cursor.execute("""
                INSERT INTO group_members (group_id, user_id, role, status)
                VALUES (%s, %s, %s, %s)
            """, (group_id, group_data['creator_id'], 'admin', 'active'))
            
            conn.commit()
            conn.close()
            
            return dict(group)
            
        except Exception as e:
            logger.error(f"Failed to create group: {e}")
            raise
    
    def add_group_member(self, group_id: str, user_id: str, role: str = 'member') -> bool:
        """Add user to expense group"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT INTO group_members (group_id, user_id, role, status)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (group_id, user_id) 
                DO UPDATE SET status = 'active', joined_at = CURRENT_TIMESTAMP
            """, (group_id, user_id, role, 'active'))
            
            success = cursor.rowcount > 0
            conn.commit()
            conn.close()
            
            return success
            
        except Exception as e:
            logger.error(f"Failed to add group member: {e}")
            return False
    
    def get_user_groups(self, user_id: str) -> List[Dict[str, Any]]:
        """Get all groups user belongs to"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT g.*, gm.role, gm.joined_at, 
                       u.full_name as creator_name,
                       COUNT(DISTINCT gm2.user_id) as member_count,
                       COALESCE(SUM(ge.amount), 0) as total_expenses
                FROM expense_groups g
                JOIN group_members gm ON g.id = gm.group_id
                JOIN users u ON g.creator_id = u.id
                LEFT JOIN group_members gm2 ON g.id = gm2.group_id AND gm2.status = 'active'
                LEFT JOIN group_expenses ge ON g.id = ge.group_id
                WHERE gm.user_id = %s AND gm.status = 'active' AND g.active = TRUE
                GROUP BY g.id, gm.role, gm.joined_at, u.full_name
                ORDER BY g.created_at DESC
            """, (user_id,))
            
            groups = cursor.fetchall()
            conn.close()
            
            return [dict(group) for group in groups]
            
        except Exception as e:
            logger.error(f"Failed to get user groups: {e}")
            return []
    
    def create_group_expense(self, expense_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create new group expense"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT INTO group_expenses (group_id, created_by, title, description, amount, 
                                          category, split_type, external_payment_id)
                VALUES (%(group_id)s, %(created_by)s, %(title)s, %(description)s, %(amount)s,
                       %(category)s, %(split_type)s, %(external_payment_id)s)
                RETURNING *
            """, expense_data)
            
            expense = cursor.fetchone()
            conn.commit()
            conn.close()
            
            return dict(expense)
            
        except Exception as e:
            logger.error(f"Failed to create group expense: {e}")
            raise
    
    def split_expense(self, expense_id: str, splits: List[Dict[str, Any]]) -> bool:
        """Create expense splits for group members"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            for split in splits:
                cursor.execute("""
                    INSERT INTO expense_splits (expense_id, user_id, amount_owed)
                    VALUES (%(expense_id)s, %(user_id)s, %(amount_owed)s)
                """, {
                    'expense_id': expense_id,
                    'user_id': split['user_id'],
                    'amount_owed': split['amount']
                })
            
            conn.commit()
            conn.close()
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to create expense splits: {e}")
            return False
    
    def settle_expense_split(self, split_id: str, payment_data: Dict[str, Any]) -> bool:
        """Mark expense split as settled"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                UPDATE expense_splits 
                SET amount_paid = %(amount_paid)s,
                    settled = TRUE,
                    settled_at = CURRENT_TIMESTAMP,
                    payment_method = %(payment_method)s,
                    payment_reference = %(payment_reference)s
                WHERE id = %(split_id)s
            """, {
                **payment_data,
                'split_id': split_id
            })
            
            success = cursor.rowcount > 0
            conn.commit()
            conn.close()
            
            return success
            
        except Exception as e:
            logger.error(f"Failed to settle expense split: {e}")
            return False
    
    # ===============================
    # OTP Group Management Methods
    # ===============================
    
    def search_users_by_username(self, search_query: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Search users by username with fuzzy matching"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            cursor.execute("""
                SELECT id, username, first_name, last_name, email, phone, 
                       verified_phone, verified_email
                FROM users
                WHERE LOWER(username) LIKE LOWER(%s) 
                   OR LOWER(first_name) LIKE LOWER(%s)
                   OR LOWER(last_name) LIKE LOWER(%s)
                ORDER BY 
                    CASE 
                        WHEN LOWER(username) = LOWER(%s) THEN 1
                        WHEN LOWER(username) LIKE LOWER(%s) THEN 2
                        ELSE 3
                    END,
                    username
                LIMIT %s
            """, (f'%{search_query}%', f'%{search_query}%', f'%{search_query}%', 
                  search_query, f'{search_query}%', limit))
            
            users = cursor.fetchall()
            conn.close()
            
            return [dict(user) for user in users]
            
        except Exception as e:
            logger.error(f"Failed to search users: {e}")
            return []
    
    def get_mutual_connections_count(self, user_id1: str, user_id2: str) -> int:
        """Get count of mutual connections between two users"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # Count mutual group memberships
            cursor.execute("""
                SELECT COUNT(DISTINCT g.id)
                FROM expense_groups g
                JOIN group_members gm1 ON g.id = gm1.group_id AND gm1.user_id = %s
                JOIN group_members gm2 ON g.id = gm2.group_id AND gm2.user_id = %s
            """, (user_id1, user_id2))
            
            count = cursor.fetchone()[0] or 0
            conn.close()
            
            return count
            
        except Exception as e:
            logger.error(f"Failed to get mutual connections: {e}")
            return 0
    
    def is_user_in_group(self, user_id: str, group_id: str) -> bool:
        """Check if user is already in group"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT 1 FROM group_members 
                WHERE user_id = %s AND group_id = %s
            """, (user_id, group_id))
            
            result = cursor.fetchone() is not None
            conn.close()
            
            return result
            
        except Exception as e:
            logger.error(f"Failed to check group membership: {e}")
            return False
    
    def get_pending_group_invitation(self, group_id: str, invitee_user_id: str) -> Optional[Dict[str, Any]]:
        """Get pending group invitation"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            # First get user by invitee_user_id to find username
            cursor.execute("SELECT username FROM users WHERE id = %s", (invitee_user_id,))
            user = cursor.fetchone()
            if not user:
                conn.close()
                return None
            
            cursor.execute("""
                SELECT * FROM group_invitations 
                WHERE group_id = %s AND invitee_username = %s AND status = 'pending'
                ORDER BY created_at DESC
                LIMIT 1
            """, (group_id, user['username']))
            
            invitation = cursor.fetchone()
            conn.close()
            
            return dict(invitation) if invitation else None
            
        except Exception as e:
            logger.error(f"Failed to get pending invitation: {e}")
            return None
    
    def get_user_contact_info(self, user_id: str) -> Dict[str, Any]:
        """Get user contact information"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            cursor.execute("""
                SELECT email, phone, verified_email, verified_phone
                FROM users 
                WHERE id = %s
            """, (user_id,))
            
            contact = cursor.fetchone()
            conn.close()
            
            return dict(contact) if contact else {}
            
        except Exception as e:
            logger.error(f"Failed to get user contact info: {e}")
            return {}
    
    def get_user_display_name(self, user_id: str) -> str:
        """Get user display name"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT COALESCE(first_name || ' ' || last_name, username)
                FROM users 
                WHERE id = %s
            """, (user_id,))
            
            result = cursor.fetchone()
            conn.close()
            
            return result[0] if result else 'Unknown User'
            
        except Exception as e:
            logger.error(f"Failed to get user display name: {e}")
            return 'Unknown User'
    
    def get_group_name(self, group_id: str) -> str:
        """Get group name"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("SELECT name FROM expense_groups WHERE id = %s", (group_id,))
            result = cursor.fetchone()
            conn.close()
            
            return result[0] if result else 'Unknown Group'
            
        except Exception as e:
            logger.error(f"Failed to get group name: {e}")
            return 'Unknown Group'
    
    def store_group_invitation(self, invitation_data: Dict[str, Any]) -> bool:
        """Store group invitation in database"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT INTO group_invitations (
                    invitation_id, group_id, inviter_user_id, invitee_username,
                    invitee_contact, otp_code, expires_at, status, created_at
                ) VALUES (%(invitation_id)s, %(group_id)s, %(inviter_user_id)s, 
                         %(invitee_username)s, %(invitee_contact)s, %(otp_code)s,
                         %(expires_at)s, %(status)s, %(created_at)s)
            """, invitation_data)
            
            conn.commit()
            conn.close()
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to store group invitation: {e}")
            return False
    
    def cancel_group_invitation(self, invitation_id: str) -> bool:
        """Cancel group invitation"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                UPDATE group_invitations 
                SET status = 'cancelled', updated_at = CURRENT_TIMESTAMP
                WHERE invitation_id = %s
            """, (invitation_id,))
            
            success = cursor.rowcount > 0
            conn.commit()
            conn.close()
            
            return success
            
        except Exception as e:
            logger.error(f"Failed to cancel group invitation: {e}")
            return False
    
    def create_notification(self, user_id: str, notification_data: Dict[str, Any]) -> bool:
        """Create notification for user"""
        try:
            # For now, store in database (could be extended to push notifications)
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT INTO notifications (user_id, type, title, message, data, created_at)
                VALUES (%s, %s, %s, %s, %s, CURRENT_TIMESTAMP)
            """, (
                user_id,
                notification_data.get('type', 'info'),
                notification_data.get('title', 'Notification'),
                notification_data.get('message', ''),
                json.dumps(notification_data)
            ))
            
            conn.commit()
            conn.close()
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to create notification: {e}")
            # Don't fail the main operation if notification fails
            return False
    
    def get_group_invitation(self, invitation_id: str) -> Optional[Dict[str, Any]]:
        """Get group invitation by ID"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            cursor.execute("""
                SELECT * FROM group_invitations 
                WHERE invitation_id = %s
            """, (invitation_id,))
            
            invitation = cursor.fetchone()
            conn.close()
            
            return dict(invitation) if invitation else None
            
        except Exception as e:
            logger.error(f"Failed to get group invitation: {e}")
            return None
    
    def update_group_invitation_status(self, invitation_id: str, status: str) -> bool:
        """Update group invitation status"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                UPDATE group_invitations 
                SET status = %s, updated_at = CURRENT_TIMESTAMP
                WHERE invitation_id = %s
            """, (status, invitation_id))
            
            success = cursor.rowcount > 0
            conn.commit()
            conn.close()
            
            return success
            
        except Exception as e:
            logger.error(f"Failed to update invitation status: {e}")
            return False
    
    def increment_invitation_failed_attempts(self, invitation_id: str) -> int:
        """Increment failed attempts for invitation and return new count"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                UPDATE group_invitations 
                SET failed_attempts = failed_attempts + 1, updated_at = CURRENT_TIMESTAMP
                WHERE invitation_id = %s
                RETURNING failed_attempts
            """, (invitation_id,))
            
            result = cursor.fetchone()
            conn.commit()
            conn.close()
            
            return result[0] if result else 0
            
        except Exception as e:
            logger.error(f"Failed to increment failed attempts: {e}")
            return 0
    
    def get_user_by_username(self, username: str) -> Optional[Dict[str, Any]]:
        """Get user by username"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            cursor.execute("SELECT * FROM users WHERE username = %s", (username,))
            user = cursor.fetchone()
            conn.close()
            
            return dict(user) if user else None
            
        except Exception as e:
            logger.error(f"Failed to get user by username: {e}")
            return None
    
    def add_user_to_group(self, group_id: str, user_id: str, invited_by: str = None) -> bool:
        """Add user to group"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT INTO group_members (group_id, user_id, role, joined_at)
                VALUES (%s, %s, 'member', CURRENT_TIMESTAMP)
            """, (group_id, user_id))
            
            # Log the invitation if provided
            if invited_by:
                cursor.execute("""
                    INSERT INTO group_member_history (group_id, user_id, action, performed_by, created_at)
                    VALUES (%s, %s, 'invited', %s, CURRENT_TIMESTAMP)
                """, (group_id, user_id, invited_by))
            
            conn.commit()
            conn.close()
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to add user to group: {e}")
            return False
    
    def get_group_members(self, group_id: str) -> List[Dict[str, Any]]:
        """Get group members"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            cursor.execute("""
                SELECT gm.*, u.username, u.first_name, u.last_name, u.email
                FROM group_members gm
                JOIN users u ON gm.user_id = u.id
                WHERE gm.group_id = %s
                ORDER BY gm.joined_at
            """, (group_id,))
            
            members = cursor.fetchall()
            conn.close()
            
            return [dict(member) for member in members]
            
        except Exception as e:
            logger.error(f"Failed to get group members: {e}")
            return []
    
    def get_user_pending_invitations(self, user_id: str) -> List[Dict[str, Any]]:
        """Get pending invitations for user"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            # First get user's username
            cursor.execute("SELECT username FROM users WHERE id = %s", (user_id,))
            user = cursor.fetchone()
            if not user:
                conn.close()
                return []
            
            cursor.execute("""
                SELECT * FROM group_invitations 
                WHERE invitee_username = %s AND status = 'pending' AND expires_at > CURRENT_TIMESTAMP
                ORDER BY created_at DESC
            """, (user['username'],))
            
            invitations = cursor.fetchall()
            conn.close()
            
            return [dict(inv) for inv in invitations]
            
        except Exception as e:
            logger.error(f"Failed to get pending invitations: {e}")
            return []
    
    # ===============================
    # Voice & Credential Management Methods  
    # ===============================
    
    def get_user_credential_state(self, user_id: str, platform: str) -> Optional[Dict[str, Any]]:
        """Get user credential collection state"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            cursor.execute("""
                SELECT state FROM user_credential_state 
                WHERE user_id = %s AND platform = %s
            """, (user_id, platform))
            
            result = cursor.fetchone()
            conn.close()
            
            return result['state'] if result else None
            
        except Exception as e:
            logger.error(f"Failed to get credential state: {e}")
            return None
    
    def set_user_credential_state(self, user_id: str, platform: str, state: Dict[str, Any]) -> bool:
        """Set user credential collection state"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT INTO user_credential_state (user_id, platform, state)
                VALUES (%s, %s, %s)
                ON CONFLICT (user_id, platform)
                DO UPDATE SET state = %s, updated_at = CURRENT_TIMESTAMP
            """, (user_id, platform, json.dumps(state), json.dumps(state)))
            
            conn.commit()
            conn.close()
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to set credential state: {e}")
            return False
    
    def clear_user_credential_state(self, user_id: str, platform: str) -> bool:
        """Clear user credential collection state"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                DELETE FROM user_credential_state 
                WHERE user_id = %s AND platform = %s
            """, (user_id, platform))
            
            conn.commit()
            conn.close()
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to clear credential state: {e}")
            return False
    
    def store_platform_session(self, user_id: str, platform: str, session_data: Dict[str, Any]) -> bool:
        """Store platform session info"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT INTO platform_sessions (user_id, platform, session_data)
                VALUES (%s, %s, %s)
                ON CONFLICT (user_id, platform)
                DO UPDATE SET session_data = %s, updated_at = CURRENT_TIMESTAMP
            """, (user_id, platform, json.dumps(session_data), json.dumps(session_data)))
            
            conn.commit()
            conn.close()
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to store platform session: {e}")
            return False
    
    def get_platform_session(self, user_id: str, platform: str) -> Optional[Dict[str, Any]]:
        """Get platform session info"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            cursor.execute("""
                SELECT session_data FROM platform_sessions 
                WHERE user_id = %s AND platform = %s
            """, (user_id, platform))
            
            result = cursor.fetchone()
            conn.close()
            
            return result['session_data'] if result else None
            
        except Exception as e:
            logger.error(f"Failed to get platform session: {e}")
            return None
    
    def clear_platform_session(self, user_id: str, platform: str) -> bool:
        """Clear platform session info"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                DELETE FROM platform_sessions 
                WHERE user_id = %s AND platform = %s
            """, (user_id, platform))
            
            conn.commit()
            conn.close()
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to clear platform session: {e}")
            return False
    
    def set_user_voice_preferences(self, user_id: str, preferences: Dict[str, Any]) -> bool:
        """Set user voice preferences"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT INTO user_voice_preferences (user_id, preferences)
                VALUES (%s, %s)
                ON CONFLICT (user_id)
                DO UPDATE SET preferences = %s, updated_at = CURRENT_TIMESTAMP
            """, (user_id, json.dumps(preferences), json.dumps(preferences)))
            
            conn.commit()
            conn.close()
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to set voice preferences: {e}")
            return False
    
    def get_user_voice_preferences(self, user_id: str) -> Optional[Dict[str, Any]]:
        """Get user voice preferences"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            cursor.execute("""
                SELECT preferences FROM user_voice_preferences 
                WHERE user_id = %s
            """, (user_id,))
            
            result = cursor.fetchone()
            conn.close()
            
            return result['preferences'] if result else None
            
        except Exception as e:
            logger.error(f"Failed to get voice preferences: {e}")
            return None
    
    # ===============================
    # Proof of Settlement (PoS) Database Methods
    # ===============================
    
    def get_user_pos_reputation(self, user_id: str) -> Optional[Dict[str, Any]]:
        """Get user's PoS reputation data"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            cursor.execute("""
                SELECT * FROM user_pos_reputation 
                WHERE user_id = %s
            """, (user_id,))
            
            reputation = cursor.fetchone()
            conn.close()
            
            return dict(reputation) if reputation else None
            
        except Exception as e:
            logger.error(f"Failed to get PoS reputation: {e}")
            return None
    
    def update_user_pos_reputation(self, user_id: str, reputation_data: Dict[str, Any]) -> bool:
        """Update user's PoS reputation"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT INTO user_pos_reputation (
                    user_id, average_score, settlement_count, pos_tier, 
                    tier_multiplier, total_setl_earned
                ) VALUES (%(user_id)s, %(average_score)s, %(settlement_count)s, 
                         %(pos_tier)s, %(tier_multiplier)s, %(total_setl_earned)s)
                ON CONFLICT (user_id)
                DO UPDATE SET 
                    average_score = %(average_score)s,
                    settlement_count = %(settlement_count)s,
                    pos_tier = %(pos_tier)s,
                    tier_multiplier = %(tier_multiplier)s,
                    total_setl_earned = user_pos_reputation.total_setl_earned + %(total_setl_earned)s,
                    updated_at = CURRENT_TIMESTAMP
            """, reputation_data)
            
            conn.commit()
            conn.close()
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to update PoS reputation: {e}")
            return False
    
    def store_settlement_proof(self, proof_record: Dict[str, Any]) -> bool:
        """Store settlement proof record"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT INTO settlement_proofs (
                    settlement_id, user_id, proof_hash, proof_data, 
                    pos_score, setl_reward, blockchain_tx, verified
                ) VALUES (%(settlement_id)s, %(user_id)s, %(proof_hash)s, %(proof_data)s,
                         %(pos_score)s, %(setl_reward)s, %(blockchain_tx)s, %(verified)s)
            """, {
                **proof_record,
                'proof_data': json.dumps(proof_record['proof_data']),
                'blockchain_tx': proof_record.get('blockchain_tx'),
                'verified': proof_record.get('verified', False)
            })
            
            conn.commit()
            conn.close()
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to store settlement proof: {e}")
            return False
    
    def store_pos_score_breakdown(self, user_id: str, breakdown_data: Dict[str, Any]) -> bool:
        """Store PoS score breakdown for transparency"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT INTO pos_score_breakdowns (
                    user_id, settlement_id, components, total_score, calculated_at
                ) VALUES (%s, %s, %s, %s, %s)
            """, (
                user_id,
                breakdown_data.get('settlement_id'),
                json.dumps(breakdown_data['components']),
                breakdown_data['total_score'],
                breakdown_data['calculated_at']
            ))
            
            conn.commit()
            conn.close()
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to store PoS score breakdown: {e}")
            return False
    
    def get_recent_pos_scores(self, user_id: str, limit: int = 10) -> List[float]:
        """Get user's recent PoS scores"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT total_score FROM pos_score_breakdowns 
                WHERE user_id = %s 
                ORDER BY calculated_at DESC 
                LIMIT %s
            """, (user_id, limit))
            
            scores = [row[0] for row in cursor.fetchall()]
            conn.close()
            
            return scores
            
        except Exception as e:
            logger.error(f"Failed to get recent PoS scores: {e}")
            return []
    
    def get_user_wallet_address(self, user_id: str) -> Optional[str]:
        """Get user's wallet address"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("SELECT wallet_address FROM users WHERE id = %s", (user_id,))
            result = cursor.fetchone()
            conn.close()
            
            return result[0] if result else None
            
        except Exception as e:
            logger.error(f"Failed to get user wallet address: {e}")
            return None
    
    def store_pending_setl_reward(self, user_id: str, reward_data: Dict[str, Any]) -> bool:
        """Store pending SETL reward for when user connects wallet"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT INTO pending_setl_rewards (user_id, reward_data, created_at)
                VALUES (%s, %s, CURRENT_TIMESTAMP)
                ON CONFLICT (user_id) 
                DO UPDATE SET 
                    reward_data = jsonb_build_object(
                        'total_amount', COALESCE((pending_setl_rewards.reward_data->>'total_amount')::decimal, 0) + (%s->>'amount')::decimal,
                        'rewards', pending_setl_rewards.reward_data->'rewards' || jsonb_build_array(%s)
                    ),
                    updated_at = CURRENT_TIMESTAMP
            """, (user_id, json.dumps(reward_data), json.dumps(reward_data), json.dumps(reward_data)))
            
            conn.commit()
            conn.close()
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to store pending SETL reward: {e}")
            return False
    
    # ===============================
    # Spending Analytics Database Methods
    # ===============================
    
    def get_user_transactions(self, user_id: str, start_date: datetime, end_date: datetime) -> List[Dict[str, Any]]:
        """Get user transactions for analytics"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            # Get transactions from commerce_orders, expenses, and expense_splits
            cursor.execute("""
                SELECT 
                    co.amount,
                    co.description,
                    co.merchant,
                    co.created_at,
                    'commerce' as transaction_type
                FROM commerce_orders co
                WHERE co.user_id = %s 
                    AND co.created_at BETWEEN %s AND %s
                    AND co.status = 'completed'
                
                UNION ALL
                
                SELECT 
                    e.amount,
                    e.description,
                    e.category as merchant,
                    e.created_at,
                    'expense' as transaction_type
                FROM expenses e
                WHERE e.user_id = %s 
                    AND e.created_at BETWEEN %s AND %s
                
                UNION ALL
                
                SELECT 
                    es.amount_owed as amount,
                    ge.description,
                    ge.category as merchant,
                    es.created_at,
                    'group_expense' as transaction_type
                FROM expense_splits es
                JOIN group_expenses ge ON es.expense_id = ge.id
                WHERE es.user_id = %s 
                    AND es.created_at BETWEEN %s AND %s
                    AND es.settled = true
                
                ORDER BY created_at DESC
            """, (user_id, start_date, end_date, user_id, start_date, end_date, user_id, start_date, end_date))
            
            transactions = cursor.fetchall()
            conn.close()
            
            return [dict(t) for t in transactions]
            
        except Exception as e:
            logger.error(f"Failed to get user transactions: {e}")
            return []
    
    def get_user_budgets(self, user_id: str) -> List[Dict[str, Any]]:
        """Get user budgets"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            cursor.execute("""
                SELECT category, amount, period, created_at
                FROM user_budgets 
                WHERE user_id = %s 
                ORDER BY created_at DESC
            """, (user_id,))
            
            budgets = cursor.fetchall()
            conn.close()
            
            return [dict(b) for b in budgets]
            
        except Exception as e:
            logger.error(f"Failed to get user budgets: {e}")
            return []
    
    def get_user_financial_goals(self, user_id: str) -> List[Dict[str, Any]]:
        """Get user financial goals"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            cursor.execute("""
                SELECT id, category, target_amount, current_amount, deadline, created_at
                FROM financial_goals 
                WHERE user_id = %s AND active = true
                ORDER BY deadline ASC
            """, (user_id,))
            
            goals = cursor.fetchall()
            conn.close()
            
            return [dict(g) for g in goals]
            
        except Exception as e:
            logger.error(f"Failed to get user financial goals: {e}")
            return []
    
    def set_user_budget(self, user_id: str, category: str, amount: float) -> bool:
        """Set or update user budget"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT INTO user_budgets (user_id, category, amount, period)
                VALUES (%s, %s, %s, 'monthly')
                ON CONFLICT (user_id, category)
                DO UPDATE SET 
                    amount = %s,
                    updated_at = CURRENT_TIMESTAMP
            """, (user_id, category, amount, amount))
            
            conn.commit()
            conn.close()
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to set user budget: {e}")
            return False
    
    # ===============================
    # Security Database Methods
    # ===============================
    
    def store_security_session(self, session_data: Dict[str, Any]) -> bool:
        """Store security session in database"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT INTO security_sessions (
                    session_id, user_id, platform, encrypted_credentials, session_key,
                    expires_at, created_at, last_accessed, access_count, device_fingerprint,
                    ip_address, status
                ) VALUES (%(session_id)s, %(user_id)s, %(platform)s, %(encrypted_credentials)s,
                         %(session_key)s, %(expires_at)s, %(created_at)s, %(last_accessed)s,
                         %(access_count)s, %(device_fingerprint)s, %(ip_address)s, %(status)s)
                ON CONFLICT (session_id) 
                DO UPDATE SET 
                    last_accessed = %(last_accessed)s,
                    access_count = %(access_count)s,
                    status = %(status)s
            """, session_data)
            
            conn.commit()
            conn.close()
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to store security session: {e}")
            return False
    
    def revoke_security_session(self, session_id: str, reason: str) -> bool:
        """Revoke security session"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                UPDATE security_sessions 
                SET status = 'revoked', revoked_at = CURRENT_TIMESTAMP, revoke_reason = %s
                WHERE session_id = %s
            """, (reason, session_id))
            
            success = cursor.rowcount > 0
            conn.commit()
            conn.close()
            
            return success
            
        except Exception as e:
            logger.error(f"Failed to revoke security session: {e}")
            return False
    
    def get_active_security_sessions(self, user_id: str, platform: str = None) -> List[Dict[str, Any]]:
        """Get active security sessions for user"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            if platform:
                cursor.execute("""
                    SELECT session_id, platform, created_at, last_accessed, 
                           device_fingerprint, ip_address, access_count, status
                    FROM security_sessions 
                    WHERE user_id = %s AND platform = %s AND status = 'active'
                        AND expires_at > CURRENT_TIMESTAMP
                    ORDER BY last_accessed DESC
                """, (user_id, platform))
            else:
                cursor.execute("""
                    SELECT session_id, platform, created_at, last_accessed, 
                           device_fingerprint, ip_address, access_count, status
                    FROM security_sessions 
                    WHERE user_id = %s AND status = 'active'
                        AND expires_at > CURRENT_TIMESTAMP
                    ORDER BY last_accessed DESC
                """, (user_id,))
            
            sessions = cursor.fetchall()
            conn.close()
            
            return [dict(session) for session in sessions]
            
        except Exception as e:
            logger.error(f"Failed to get active security sessions: {e}")
            return []
    
    def get_expired_security_sessions(self, user_id: str) -> List[Dict[str, Any]]:
        """Get expired security sessions for cleanup"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            cursor.execute("""
                SELECT session_id, platform, expires_at
                FROM security_sessions 
                WHERE user_id = %s AND status = 'active'
                    AND expires_at <= CURRENT_TIMESTAMP
            """, (user_id,))
            
            sessions = cursor.fetchall()
            conn.close()
            
            return [dict(session) for session in sessions]
            
        except Exception as e:
            logger.error(f"Failed to get expired security sessions: {e}")
            return []
    
    def store_security_event(self, event_data: Dict[str, Any]) -> bool:
        """Store security event"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT INTO security_events (
                    event_id, user_id, event_type, severity, details,
                    timestamp, ip_address, user_agent
                ) VALUES (%(event_id)s, %(user_id)s, %(event_type)s, %(severity)s,
                         %(details)s, %(timestamp)s, %(ip_address)s, %(user_agent)s)
            """, {
                **event_data,
                'details': json.dumps(event_data['details']),
                'timestamp': event_data['timestamp']
            })
            
            conn.commit()
            conn.close()
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to store security event: {e}")
            return False
    
    def get_recent_security_events(self, user_id: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent security events for user"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            cursor.execute("""
                SELECT event_type, severity, details, timestamp, ip_address
                FROM security_events 
                WHERE user_id = %s 
                ORDER BY timestamp DESC 
                LIMIT %s
            """, (user_id, limit))
            
            events = cursor.fetchall()
            conn.close()
            
            result = []
            for event in events:
                event_dict = dict(event)
                if isinstance(event_dict['details'], str):
                    event_dict['details'] = json.loads(event_dict['details'])
                result.append(event_dict)
            
            return result
            
        except Exception as e:
            logger.error(f"Failed to get recent security events: {e}")
            return []
    
    def get_user_balance(self, user_id: str) -> Dict[str, Any]:
        """Get user balance and SETL tokens"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # Get or create user balance record
            cursor.execute("""
                INSERT INTO user_balances (user_id, balance, setl_tokens)
                VALUES (%s, 5000, 100)
                ON CONFLICT (user_id) DO NOTHING
            """, (user_id,))
            
            cursor.execute("""
                SELECT * FROM user_balances WHERE user_id = %s
            """, (user_id,))
            
            balance_record = cursor.fetchone()
            
            # Get monthly spending by category
            cursor.execute("""
                SELECT 
                    COALESCE(SUM(CASE WHEN category = 'food' THEN amount END), 0) as food,
                    COALESCE(SUM(CASE WHEN category = 'transport' THEN amount END), 0) as transport,
                    COALESCE(SUM(CASE WHEN category = 'shopping' THEN amount END), 0) as shopping
                FROM group_expenses ge
                JOIN expense_splits es ON ge.id = es.expense_id
                WHERE es.user_id = %s 
                  AND ge.expense_date >= DATE_TRUNC('month', CURRENT_DATE)
                  AND es.settled = TRUE
            """, (user_id,))
            
            monthly_spending = cursor.fetchone()
            
            conn.close()
            
            return {
                'balance': float(balance_record['balance']),
                'setl_balance': float(balance_record['setl_tokens']),
                'trust_level': balance_record['trust_level'],
                'trust_score': float(balance_record['trust_score']),
                'max_group_expense': float(balance_record['max_group_expense']),
                'monthly_spending': {
                    'food': float(monthly_spending['food']) if monthly_spending['food'] else 0,
                    'transport': float(monthly_spending['transport']) if monthly_spending['transport'] else 0,
                    'shopping': float(monthly_spending['shopping']) if monthly_spending['shopping'] else 0
                },
                'remaining_budgets': {
                    'food': max(0, 3000 - (float(monthly_spending['food']) if monthly_spending['food'] else 0)),
                    'transport': max(0, 2000 - (float(monthly_spending['transport']) if monthly_spending['transport'] else 0)),
                    'shopping': max(0, 2500 - (float(monthly_spending['shopping']) if monthly_spending['shopping'] else 0))
                }
            }
            
        except Exception as e:
            logger.error(f"Failed to get user balance: {e}")
            return {
                'balance': 5000.0,
                'setl_balance': 100.0,
                'monthly_spending': {'food': 0, 'transport': 0, 'shopping': 0},
                'remaining_budgets': {'food': 3000, 'transport': 2000, 'shopping': 2500}
            }
    
    def update_user_balance(self, user_id: str, balance_change: float, setl_change: float = 0) -> bool:
        """Update user balance and SETL tokens"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                UPDATE user_balances 
                SET balance = balance + %s,
                    setl_tokens = setl_tokens + %s
                WHERE user_id = %s
            """, (balance_change, setl_change, user_id))
            
            success = cursor.rowcount > 0
            conn.commit()
            conn.close()
            
            return success
            
        except Exception as e:
            logger.error(f"Failed to update user balance: {e}")
            return False
    
    def _generate_invite_code(self) -> str:
        """Generate unique group invite code"""
        import random
        import string
        return ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
    
    # Cache operations
    def cache_set(self, key: str, value: Any, expire: int = 3600):
        """Set cache with expiration"""
        try:
            self.redis_client.setex(key, expire, json.dumps(value, default=str))
        except Exception as e:
            logger.error(f"Cache set failed: {e}")
    
    def cache_get(self, key: str) -> Any:
        """Get from cache"""
        try:
            data = self.redis_client.get(key)
            return json.loads(data) if data else None
        except Exception as e:
            logger.error(f"Cache get failed: {e}")
            return None
    
    def cache_delete(self, key: str):
        """Delete from cache"""
        try:
            self.redis_client.delete(key)
        except Exception as e:
            logger.error(f"Cache delete failed: {e}")
    
    # Audit logging
    def log_user_action(self, user_id: str, action: str, resource_type: str = None, 
                       resource_id: str = None, details: Dict[str, Any] = None,
                       ip_address: str = None, user_agent: str = None):
        """Log user action for audit"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT INTO audit_logs (user_id, action, resource_type, resource_id, details, ip_address, user_agent)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (user_id, action, resource_type, resource_id, Json(details or {}), ip_address, user_agent))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            logger.error(f"Failed to log user action: {e}")


    # Commerce and user preferences methods
    def get_user_app_preferences(self, user_id: str) -> Dict[str, List[str]]:
        """Get user's app preferences for all service types"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT service_type, preferred_apps, fallback_apps
                FROM user_app_preferences 
                WHERE user_id = %s
            """, (user_id,))
            
            preferences = {}
            for row in cursor.fetchall():
                preferences[row['service_type']] = {
                    'preferred': row['preferred_apps'] or [],
                    'fallback': row['fallback_apps'] or []
                }
            
            conn.close()
            return preferences
            
        except Exception as e:
            logger.error(f"Failed to get user app preferences: {e}")
            return {}
    
    def set_user_app_preferences(self, user_id: str, service_type: str, 
                                preferred_apps: List[str], fallback_apps: List[str] = None) -> bool:
        """Set user's app preferences for a service type"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT INTO user_app_preferences (user_id, service_type, preferred_apps, fallback_apps)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (user_id, service_type)
                DO UPDATE SET 
                    preferred_apps = EXCLUDED.preferred_apps,
                    fallback_apps = EXCLUDED.fallback_apps,
                    updated_at = CURRENT_TIMESTAMP
            """, (user_id, service_type, preferred_apps, fallback_apps or []))
            
            conn.commit()
            conn.close()
            return True
            
        except Exception as e:
            logger.error(f"Failed to set user app preferences: {e}")
            return False
    
    def create_commerce_order(self, order_data: Dict[str, Any]) -> Optional[str]:
        """Create a new commerce order"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT INTO commerce_orders (
                    user_id, service_type, service_provider, order_details, amount,
                    currency, status, external_order_id, payment_method, deep_link_url,
                    delivery_address, estimated_delivery, group_expense_id
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id
            """, (
                order_data['user_id'],
                order_data['service_type'],
                order_data['service_provider'],
                Json(order_data['order_details']),
                order_data['amount'],
                order_data.get('currency', 'INR'),
                order_data.get('status', 'pending'),
                order_data.get('external_order_id'),
                order_data.get('payment_method'),
                order_data.get('deep_link_url'),
                Json(order_data.get('delivery_address', {})),
                order_data.get('estimated_delivery'),
                order_data.get('group_expense_id')
            ))
            
            order_id = cursor.fetchone()['id']
            conn.commit()
            conn.close()
            
            return str(order_id)
            
        except Exception as e:
            logger.error(f"Failed to create commerce order: {e}")
            return None
    
    def get_user_orders(self, user_id: str, limit: int = 20) -> List[Dict[str, Any]]:
        """Get user's recent orders"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT co.*, 
                       COALESCE(ge.title, co.order_details->>'title') as display_title,
                       ge.group_id
                FROM commerce_orders co
                LEFT JOIN group_expenses ge ON co.group_expense_id = ge.id
                WHERE co.user_id = %s
                ORDER BY co.created_at DESC
                LIMIT %s
            """, (user_id, limit))
            
            orders = []
            for row in cursor.fetchall():
                orders.append(dict(row))
            
            conn.close()
            return orders
            
        except Exception as e:
            logger.error(f"Failed to get user orders: {e}")
            return []
    
    def update_order_status(self, order_id: str, status: str, 
                           tracking_data: Dict[str, Any] = None) -> bool:
        """Update order status and tracking information"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # Update order status
            cursor.execute("""
                UPDATE commerce_orders 
                SET status = %s, updated_at = CURRENT_TIMESTAMP
                WHERE id = %s
            """, (status, order_id))
            
            # Add tracking record
            if tracking_data:
                cursor.execute("""
                    INSERT INTO order_tracking (order_id, status, description, location, tracking_data)
                    VALUES (%s, %s, %s, %s, %s)
                """, (
                    order_id,
                    status,
                    tracking_data.get('description'),
                    tracking_data.get('location'),
                    Json(tracking_data)
                ))
            
            conn.commit()
            conn.close()
            return True
            
        except Exception as e:
            logger.error(f"Failed to update order status: {e}")
            return False
    
    def get_order_tracking(self, order_id: str) -> List[Dict[str, Any]]:
        """Get order tracking history"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT * FROM order_tracking 
                WHERE order_id = %s
                ORDER BY scraped_at DESC
            """, (order_id,))
            
            tracking = []
            for row in cursor.fetchall():
                tracking.append(dict(row))
            
            conn.close()
            return tracking
            
        except Exception as e:
            logger.error(f"Failed to get order tracking: {e}")
            return []

# Global database manager instance
db_manager: Optional[DatabaseManager] = None

def initialize_database(database_url: str, redis_url: str) -> DatabaseManager:
    """Initialize global database manager"""
    global db_manager
    db_manager = DatabaseManager(database_url, redis_url)
    return db_manager

def get_db_manager() -> DatabaseManager:
    """Get global database manager"""
    if db_manager is None:
        raise RuntimeError("Database manager not initialized")
    return db_manager