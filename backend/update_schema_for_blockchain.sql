-- Add blockchain support columns to group_expenses table
ALTER TABLE group_expenses 
ADD COLUMN IF NOT EXISTS blockchain_expense_id TEXT,
ADD COLUMN IF NOT EXISTS blockchain_tx_data JSONB,
ADD COLUMN IF NOT EXISTS stake_amount DECIMAL(18,8),
ADD COLUMN IF NOT EXISTS settlement_hours INTEGER,
ADD COLUMN IF NOT EXISTS use_blockchain BOOLEAN DEFAULT FALSE;

-- Add wallet address support to users table
ALTER TABLE users 
ADD COLUMN IF NOT EXISTS wallet_address VARCHAR(42),
ADD COLUMN IF NOT EXISTS setc_balance DECIMAL(18,8) DEFAULT 0;

-- Create index on wallet address for quick lookups
CREATE INDEX IF NOT EXISTS idx_users_wallet_address ON users(wallet_address);
CREATE INDEX IF NOT EXISTS idx_expenses_blockchain_id ON group_expenses(blockchain_expense_id);

-- Add wallet addresses to group_members table for multi-sig support
ALTER TABLE group_members 
ADD COLUMN IF NOT EXISTS member_wallet_address VARCHAR(42);

-- Create SETC transactions tracking table
CREATE TABLE IF NOT EXISTS setc_transactions (
    id SERIAL PRIMARY KEY,
    user_id TEXT NOT NULL,
    wallet_address VARCHAR(42) NOT NULL,
    transaction_type VARCHAR(20) NOT NULL, -- 'airdrop', 'stake', 'settle', 'liquidate'
    amount DECIMAL(18,8) NOT NULL,
    tx_hash VARCHAR(66),
    block_number BIGINT,
    status VARCHAR(20) DEFAULT 'pending', -- 'pending', 'confirmed', 'failed'
    expense_id TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    confirmed_at TIMESTAMP
);

-- Create index for transaction lookups
CREATE INDEX IF NOT EXISTS idx_setc_transactions_user_id ON setc_transactions(user_id);
CREATE INDEX IF NOT EXISTS idx_setc_transactions_wallet ON setc_transactions(wallet_address);
CREATE INDEX IF NOT EXISTS idx_setc_transactions_expense ON setc_transactions(expense_id);

-- Create liquidation tracking table
CREATE TABLE IF NOT EXISTS setc_liquidations (
    id SERIAL PRIMARY KEY,
    expense_id TEXT NOT NULL,
    blockchain_expense_id TEXT,
    liquidator_wallet VARCHAR(42) NOT NULL,
    defaulter_wallets JSONB NOT NULL,
    liquidated_amount DECIMAL(18,8) NOT NULL,
    tx_hash VARCHAR(66),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    status VARCHAR(20) DEFAULT 'pending'
);

-- Add settlement tracking with blockchain integration
ALTER TABLE settlements 
ADD COLUMN IF NOT EXISTS blockchain_tx_hash VARCHAR(66),
ADD COLUMN IF NOT EXISTS setc_reward_amount DECIMAL(18,8);

COMMENT ON TABLE setc_transactions IS 'Tracks all SETC token transactions including airdrops, staking, settlements, and liquidations';
COMMENT ON TABLE setc_liquidations IS 'Tracks liquidation events for defaulted blockchain expenses';