# Database Fix Summary

## Issues Fixed

### 1. Missing Tables Error
**Error:** `relation "expense_requests" does not exist`
**Cause:** Missing expense_requests and settlement_requests tables
**Fix:** Created both tables with proper schema

### 2. Data Type Mismatches
**Error:** JOIN failures in /api/requests/pending and /api/requests/sent
**Cause:** users.id (UUID) couldn't join with expense_requests user_id fields (TEXT)
**Fix:** Updated all user_id and group_id fields to UUID type

### 3. Missing Constraints
**Error:** ON CONFLICT clause failing in settlement_requests insertions
**Cause:** Missing unique constraint for conflict resolution
**Fix:** Added unique constraint on (from_user_id, to_user_id, group_id)

## Database Changes Applied

### New Tables Created:
```sql
-- expense_requests table
CREATE TABLE expense_requests (
    id SERIAL PRIMARY KEY,
    expense_id UUID NOT NULL REFERENCES group_expenses(id),
    from_user_id UUID NOT NULL,
    to_user_id UUID NOT NULL,  
    group_id UUID NOT NULL,
    amount DECIMAL(10,2) DEFAULT 0,
    request_type VARCHAR(50) DEFAULT 'expense_approval',
    status VARCHAR(20) DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    responded_at TIMESTAMP,
    response_message TEXT
);

-- settlement_requests table  
CREATE TABLE settlement_requests (
    id SERIAL PRIMARY KEY,
    from_user_id UUID NOT NULL,
    to_user_id UUID NOT NULL,
    group_id UUID NOT NULL,
    amount DECIMAL(10,2) NOT NULL,
    status VARCHAR(20) DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    responded_at TIMESTAMP,
    response_message TEXT,
    CONSTRAINT unique_settlement_request UNIQUE (from_user_id, to_user_id, group_id)
);
```

### Indexes Added:
- idx_expense_requests_to_user
- idx_expense_requests_from_user  
- idx_expense_requests_status
- idx_settlement_requests_to_user
- idx_settlement_requests_from_user
- idx_settlement_requests_status

## Expected Results

✅ `/api/requests/pending` endpoint now works  
✅ `/api/requests/sent` endpoint now works  
✅ `/api/groups` endpoint no longer throws errors  
✅ Blockchain expenses appear in requests tab  
✅ Full approval workflow functional  

The application should now work without 500 errors on the Requests tab.