-- Create expense_requests table for approval workflow
CREATE TABLE IF NOT EXISTS expense_requests (
    id SERIAL PRIMARY KEY,
    expense_id UUID NOT NULL REFERENCES group_expenses(id) ON DELETE CASCADE,
    from_user_id TEXT NOT NULL,
    to_user_id TEXT NOT NULL,
    group_id TEXT NOT NULL,
    amount DECIMAL(10,2) NOT NULL DEFAULT 0,
    request_type VARCHAR(50) DEFAULT 'expense_approval',
    status VARCHAR(20) DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    responded_at TIMESTAMP,
    response_message TEXT
);

-- Create settlement_requests table for settlement workflow
CREATE TABLE IF NOT EXISTS settlement_requests (
    id SERIAL PRIMARY KEY,
    from_user_id TEXT NOT NULL,
    to_user_id TEXT NOT NULL,
    group_id TEXT NOT NULL,
    amount DECIMAL(10,2) NOT NULL,
    status VARCHAR(20) DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    responded_at TIMESTAMP,
    response_message TEXT
);

-- Create indexes for better performance
CREATE INDEX IF NOT EXISTS idx_expense_requests_to_user ON expense_requests(to_user_id);
CREATE INDEX IF NOT EXISTS idx_expense_requests_from_user ON expense_requests(from_user_id);
CREATE INDEX IF NOT EXISTS idx_expense_requests_status ON expense_requests(status);
CREATE INDEX IF NOT EXISTS idx_settlement_requests_to_user ON settlement_requests(to_user_id);
CREATE INDEX IF NOT EXISTS idx_settlement_requests_from_user ON settlement_requests(from_user_id);
CREATE INDEX IF NOT EXISTS idx_settlement_requests_status ON settlement_requests(status);

-- Add comments
COMMENT ON TABLE expense_requests IS 'Tracks expense approval requests between users';
COMMENT ON TABLE settlement_requests IS 'Tracks settlement requests between users';