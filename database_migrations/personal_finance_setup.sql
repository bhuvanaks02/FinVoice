-- Personal Finance Dashboard Database Setup
-- Account Aggregator + Hybrid Expense Tracking

-- Personal expenses table (core expense tracking)
CREATE TABLE IF NOT EXISTS personal_expenses (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) NOT NULL,
    amount DECIMAL(12,2) NOT NULL,
    category VARCHAR(50) NOT NULL,
    custom_category TEXT, -- For "Other" category custom descriptions
    description TEXT NOT NULL,
    expense_date DATE NOT NULL DEFAULT CURRENT_DATE,
    source VARCHAR(20) NOT NULL, -- 'MANUAL', 'AI_BOOKING', 'GROUP_SHARE', 'BANK_SYNC'
    source_reference_id UUID, -- Links to booking/group expense/transaction
    transaction_id VARCHAR(100), -- Bank transaction ID from AA
    account_id UUID, -- Which bank account (from AA)
    merchant_name VARCHAR(100),
    location TEXT,
    payment_method VARCHAR(50), -- 'UPI', 'CARD', 'NET_BANKING', 'CASH', 'WALLET'
    is_recurring BOOLEAN DEFAULT FALSE,
    recurring_pattern VARCHAR(20), -- 'MONTHLY', 'WEEKLY', 'YEARLY'
    tags TEXT[], -- User-defined tags for expenses
    notes TEXT,
    receipt_url TEXT, -- Store receipt images
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Account Aggregator linked accounts
CREATE TABLE IF NOT EXISTS aa_linked_accounts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) NOT NULL,
    account_id VARCHAR(100) NOT NULL, -- From AA provider
    account_type VARCHAR(50) NOT NULL, -- 'SAVINGS', 'CURRENT', 'CREDIT_CARD', 'WALLET'
    bank_name VARCHAR(100) NOT NULL,
    account_number_masked VARCHAR(20), -- Masked account number
    account_name VARCHAR(100),
    balance DECIMAL(12,2),
    currency VARCHAR(3) DEFAULT 'INR',
    is_active BOOLEAN DEFAULT TRUE,
    last_synced TIMESTAMP,
    aa_consent_id VARCHAR(100), -- AA consent reference
    aa_session_id VARCHAR(100),
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Raw bank transactions from AA (before processing)
CREATE TABLE IF NOT EXISTS aa_transactions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) NOT NULL,
    account_id UUID REFERENCES aa_linked_accounts(id) NOT NULL,
    transaction_id VARCHAR(100) NOT NULL,
    transaction_date TIMESTAMP NOT NULL,
    amount DECIMAL(12,2) NOT NULL,
    transaction_type VARCHAR(10) NOT NULL, -- 'DEBIT', 'CREDIT'
    description TEXT,
    merchant_name VARCHAR(100),
    merchant_category VARCHAR(50),
    reference_number VARCHAR(100),
    balance_after DECIMAL(12,2),
    currency VARCHAR(3) DEFAULT 'INR',
    raw_data JSONB, -- Store complete AA response
    is_processed BOOLEAN DEFAULT FALSE, -- Whether converted to personal_expense
    processed_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT NOW()
);

-- AA consent management
CREATE TABLE IF NOT EXISTS aa_consents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) NOT NULL,
    consent_id VARCHAR(100) NOT NULL UNIQUE,
    consent_status VARCHAR(20) NOT NULL, -- 'PENDING', 'ACTIVE', 'EXPIRED', 'REVOKED'
    consent_start DATE NOT NULL,
    consent_expiry DATE NOT NULL,
    data_frequency VARCHAR(20) NOT NULL, -- 'MONTHLY', 'DAILY', 'REAL_TIME'
    accounts_requested TEXT[], -- Array of account types requested
    purpose TEXT,
    aa_provider VARCHAR(50) DEFAULT 'SETU',
    consent_data JSONB, -- Store full consent details
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Budget tracking (enhanced from existing)
CREATE TABLE IF NOT EXISTS personal_budgets (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) NOT NULL,
    category VARCHAR(50) NOT NULL,
    budget_amount DECIMAL(10,2) NOT NULL,
    spent_amount DECIMAL(10,2) DEFAULT 0,
    budget_period VARCHAR(10) DEFAULT 'MONTHLY', -- 'WEEKLY', 'MONTHLY', 'YEARLY'
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    alert_threshold DECIMAL(3,2) DEFAULT 0.80, -- Alert at 80% of budget
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Spending insights and patterns
CREATE TABLE IF NOT EXISTS spending_insights (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) NOT NULL,
    insight_type VARCHAR(30) NOT NULL, -- 'MONTHLY_PATTERN', 'CATEGORY_TREND', 'UNUSUAL_SPENDING'
    category VARCHAR(50),
    period_start DATE,
    period_end DATE,
    insight_data JSONB, -- Store insight calculations
    message TEXT, -- Human-readable insight
    severity VARCHAR(10) DEFAULT 'INFO', -- 'INFO', 'WARNING', 'ALERT'
    is_read BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT NOW()
);

-- Add indexes for performance
CREATE INDEX IF NOT EXISTS idx_personal_expenses_user_date ON personal_expenses(user_id, expense_date DESC);
CREATE INDEX IF NOT EXISTS idx_personal_expenses_category ON personal_expenses(user_id, category);
CREATE INDEX IF NOT EXISTS idx_personal_expenses_source ON personal_expenses(user_id, source);
CREATE INDEX IF NOT EXISTS idx_aa_transactions_user_account ON aa_transactions(user_id, account_id, transaction_date DESC);
CREATE INDEX IF NOT EXISTS idx_aa_transactions_processed ON aa_transactions(is_processed, user_id);
CREATE INDEX IF NOT EXISTS idx_personal_budgets_user_period ON personal_budgets(user_id, start_date, end_date);

-- Update existing group_expenses table to track personal expense creation
ALTER TABLE group_expenses ADD COLUMN IF NOT EXISTS personal_expense_created BOOLEAN DEFAULT FALSE;

-- Update existing expenses table for backward compatibility
ALTER TABLE expenses ADD COLUMN IF NOT EXISTS migrated_to_personal BOOLEAN DEFAULT FALSE;