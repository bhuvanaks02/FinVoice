-- Comprehensive Commerce Tracking Database Schema
-- Detailed tracking for all commerce activities: rides, food, ecommerce, groceries

-- ==============================================
-- FOOD ORDER TRACKING TABLES
-- ==============================================

-- Food order sessions (before confirmation)
CREATE TABLE IF NOT EXISTS food_order_sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) NOT NULL,
    platform VARCHAR(20) NOT NULL, -- 'zomato', 'swiggy', 'uber_eats'
    restaurant_name VARCHAR(100),
    restaurant_id VARCHAR(50),
    cuisine_type VARCHAR(50),
    restaurant_rating DECIMAL(2,1),
    delivery_address TEXT,
    estimated_delivery_time INTEGER, -- in minutes
    
    -- Order details
    items JSONB NOT NULL, -- Array of items with quantities and prices
    subtotal DECIMAL(8,2) NOT NULL,
    taxes DECIMAL(8,2) DEFAULT 0,
    delivery_fee DECIMAL(8,2) DEFAULT 0,
    platform_fee DECIMAL(8,2) DEFAULT 0,
    discount_amount DECIMAL(8,2) DEFAULT 0,
    total_amount DECIMAL(8,2) NOT NULL,
    
    -- Session status
    status VARCHAR(20) DEFAULT 'ITEMS_SELECTED', -- 'ITEMS_SELECTED', 'CONFIRMED', 'CANCELLED', 'EXPIRED'
    payment_method VARCHAR(20),
    confirmed_at TIMESTAMP,
    expires_at TIMESTAMP DEFAULT (NOW() + INTERVAL '15 minutes'),
    
    -- Order result
    order_id VARCHAR(50),
    expense_id VARCHAR(50),
    delivery_partner_details JSONB,
    
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Food order status tracking
CREATE TABLE IF NOT EXISTS food_order_tracking (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    order_id VARCHAR(50) NOT NULL,
    user_id UUID REFERENCES users(id) NOT NULL,
    platform VARCHAR(20) NOT NULL,
    restaurant_name VARCHAR(100) NOT NULL,
    
    -- Current order status
    status VARCHAR(30) NOT NULL, -- 'CONFIRMED', 'PREPARING', 'OUT_FOR_DELIVERY', 'DELIVERED', 'CANCELLED'
    status_timestamp TIMESTAMP DEFAULT NOW(),
    
    -- Restaurant and delivery details
    preparation_time INTEGER, -- estimated minutes
    delivery_partner_name VARCHAR(100),
    delivery_partner_phone VARCHAR(15),
    delivery_partner_rating DECIMAL(2,1),
    
    -- Location tracking
    delivery_partner_lat DECIMAL(10,8),
    delivery_partner_lng DECIMAL(11,8),
    estimated_delivery_time INTEGER, -- minutes remaining
    
    -- Order completion
    delivered_at TIMESTAMP,
    actual_delivery_time INTEGER, -- actual minutes taken
    customer_rating DECIMAL(2,1),
    review_text TEXT,
    
    -- Metadata
    tracking_data JSONB,
    
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- ==============================================
-- ECOMMERCE TRACKING TABLES
-- ==============================================

-- Ecommerce purchase sessions
CREATE TABLE IF NOT EXISTS ecommerce_purchase_sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) NOT NULL,
    platform VARCHAR(20) NOT NULL, -- 'amazon', 'flipkart', 'myntra', 'nykaa'
    category VARCHAR(50) NOT NULL,
    seller_name VARCHAR(100),
    delivery_address TEXT,
    
    -- Purchase details
    items JSONB NOT NULL, -- Array of products with quantities, prices, specifications
    subtotal DECIMAL(10,2) NOT NULL,
    taxes DECIMAL(10,2) DEFAULT 0,
    shipping_fee DECIMAL(8,2) DEFAULT 0,
    handling_fee DECIMAL(8,2) DEFAULT 0,
    discount_amount DECIMAL(10,2) DEFAULT 0,
    coupon_code VARCHAR(50),
    total_amount DECIMAL(10,2) NOT NULL,
    
    -- Delivery details
    estimated_delivery_date DATE,
    delivery_type VARCHAR(30), -- 'STANDARD', 'EXPRESS', 'SAME_DAY', 'NEXT_DAY'
    packaging_preference VARCHAR(20), -- 'STANDARD', 'ECO_FRIENDLY', 'GIFT_WRAP'
    
    -- Session status
    status VARCHAR(20) DEFAULT 'CART_READY', -- 'CART_READY', 'CONFIRMED', 'CANCELLED', 'EXPIRED'
    payment_method VARCHAR(30),
    confirmed_at TIMESTAMP,
    expires_at TIMESTAMP DEFAULT (NOW() + INTERVAL '30 minutes'),
    
    -- Order result
    order_id VARCHAR(50),
    expense_id VARCHAR(50),
    tracking_number VARCHAR(50),
    
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Ecommerce order tracking
CREATE TABLE IF NOT EXISTS ecommerce_order_tracking (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    order_id VARCHAR(50) NOT NULL,
    user_id UUID REFERENCES users(id) NOT NULL,
    platform VARCHAR(20) NOT NULL,
    seller_name VARCHAR(100),
    
    -- Current order status
    status VARCHAR(30) NOT NULL, -- 'CONFIRMED', 'PACKED', 'SHIPPED', 'OUT_FOR_DELIVERY', 'DELIVERED', 'RETURNED'
    status_timestamp TIMESTAMP DEFAULT NOW(),
    
    -- Shipping details
    courier_partner VARCHAR(50), -- 'Blue Dart', 'DTDC', 'Amazon Logistics'
    tracking_number VARCHAR(50),
    shipping_date DATE,
    expected_delivery_date DATE,
    
    -- Delivery details
    delivery_attempt_count INTEGER DEFAULT 0,
    delivery_instructions TEXT,
    delivered_at TIMESTAMP,
    delivered_to VARCHAR(100), -- Person who received
    delivery_proof_url TEXT, -- Photo/signature
    
    -- Return/exchange tracking
    return_eligible_until DATE,
    return_initiated_at TIMESTAMP,
    return_reason TEXT,
    refund_amount DECIMAL(10,2),
    refund_processed_at TIMESTAMP,
    
    -- Customer feedback
    product_rating DECIMAL(2,1),
    delivery_rating DECIMAL(2,1),
    review_text TEXT,
    review_images TEXT[],
    
    -- Metadata
    tracking_data JSONB,
    
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- ==============================================
-- GROCERY/QUICK COMMERCE TRACKING TABLES
-- ==============================================

-- Grocery order sessions
CREATE TABLE IF NOT EXISTS grocery_order_sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) NOT NULL,
    platform VARCHAR(20) NOT NULL, -- 'blinkit', 'zepto', 'instamart', 'dunzo'
    store_name VARCHAR(100),
    store_location VARCHAR(100),
    delivery_address TEXT,
    delivery_type VARCHAR(20) DEFAULT 'QUICK', -- 'QUICK', 'SCHEDULED'
    scheduled_delivery_time TIMESTAMP,
    
    -- Order details
    items JSONB NOT NULL, -- Grocery items with quantities, prices, brands
    subtotal DECIMAL(8,2) NOT NULL,
    delivery_fee DECIMAL(8,2) DEFAULT 0,
    handling_fee DECIMAL(8,2) DEFAULT 0,
    bag_fee DECIMAL(8,2) DEFAULT 0,
    tip_amount DECIMAL(8,2) DEFAULT 0,
    discount_amount DECIMAL(8,2) DEFAULT 0,
    total_amount DECIMAL(8,2) NOT NULL,
    
    -- Quick delivery specifics
    estimated_delivery_time INTEGER DEFAULT 10, -- minutes for quick commerce
    priority_delivery BOOLEAN DEFAULT FALSE,
    delivery_instructions TEXT,
    
    -- Session status
    status VARCHAR(20) DEFAULT 'CART_READY', -- 'CART_READY', 'CONFIRMED', 'CANCELLED', 'EXPIRED'
    payment_method VARCHAR(20),
    confirmed_at TIMESTAMP,
    expires_at TIMESTAMP DEFAULT (NOW() + INTERVAL '5 minutes'), -- Quick expiry for groceries
    
    -- Order result
    order_id VARCHAR(50),
    expense_id VARCHAR(50),
    delivery_partner_details JSONB,
    
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Grocery order tracking
CREATE TABLE IF NOT EXISTS grocery_order_tracking (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    order_id VARCHAR(50) NOT NULL,
    user_id UUID REFERENCES users(id) NOT NULL,
    platform VARCHAR(20) NOT NULL,
    store_name VARCHAR(100),
    
    -- Current order status
    status VARCHAR(30) NOT NULL, -- 'CONFIRMED', 'PICKING', 'PACKED', 'OUT_FOR_DELIVERY', 'DELIVERED', 'CANCELLED'
    status_timestamp TIMESTAMP DEFAULT NOW(),
    
    -- Store and delivery details
    picker_name VARCHAR(100),
    packing_time INTEGER, -- minutes taken to pack
    delivery_partner_name VARCHAR(100),
    delivery_partner_phone VARCHAR(15),
    delivery_partner_rating DECIMAL(2,1),
    
    -- Real-time tracking
    delivery_partner_lat DECIMAL(10,8),
    delivery_partner_lng DECIMAL(11,8),
    estimated_arrival_time INTEGER, -- minutes
    
    -- Item substitutions/unavailability
    substitutions JSONB, -- Items that were substituted or unavailable
    final_amount DECIMAL(8,2), -- After substitutions/refunds
    
    -- Delivery completion
    delivered_at TIMESTAMP,
    actual_delivery_time INTEGER, -- actual minutes taken
    tip_given DECIMAL(8,2),
    customer_rating DECIMAL(2,1),
    delivery_photo_url TEXT,
    
    -- Metadata
    tracking_data JSONB,
    
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- ==============================================
-- UNIVERSAL COMMERCE ANALYTICS VIEW
-- ==============================================

-- Comprehensive view for analytics dashboard
CREATE OR REPLACE VIEW commerce_analytics_view AS
SELECT 
    -- Common fields
    pe.expense_id,
    pe.user_id,
    pe.amount,
    pe.description,
    pe.category,
    pe.created_at,
    pe.payment_method,
    
    -- Commerce specific details
    pe.commerce_type,
    pe.vendor_name,
    pe.platform,
    pe.order_id,
    pe.tracking_id,
    pe.estimated_time,
    pe.status as order_status,
    
    -- Additional commerce details based on commerce_type
    pe.commerce_type as service_type,
    
    -- Calculate days since order
    EXTRACT(DAYS FROM NOW() - pe.created_at) as days_ago,
    
    -- Monthly grouping
    DATE_TRUNC('month', pe.created_at) as month_year
    
FROM personal_expenses pe
WHERE pe.commerce_type IS NOT NULL
ORDER BY pe.created_at DESC;

-- ==============================================
-- INDEXES FOR PERFORMANCE
-- ==============================================

-- Food order indexes
CREATE INDEX IF NOT EXISTS idx_food_sessions_user_status ON food_order_sessions(user_id, status, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_food_tracking_order ON food_order_tracking(order_id, status_timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_food_tracking_user ON food_order_tracking(user_id, status);

-- Ecommerce indexes
CREATE INDEX IF NOT EXISTS idx_ecommerce_sessions_user_status ON ecommerce_purchase_sessions(user_id, status, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_ecommerce_tracking_order ON ecommerce_order_tracking(order_id, status_timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_ecommerce_tracking_user ON ecommerce_order_tracking(user_id, status);

-- Grocery indexes
CREATE INDEX IF NOT EXISTS idx_grocery_sessions_user_status ON grocery_order_sessions(user_id, status, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_grocery_tracking_order ON grocery_order_tracking(order_id, status_timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_grocery_tracking_user ON grocery_order_tracking(user_id, status);

-- Analytics indexes
CREATE INDEX IF NOT EXISTS idx_personal_expenses_commerce ON personal_expenses(user_id, commerce_type, category, created_at DESC) WHERE commerce_type IS NOT NULL;

-- ==============================================
-- CLEANUP FUNCTIONS
-- ==============================================

-- Cleanup expired sessions across all commerce types
CREATE OR REPLACE FUNCTION cleanup_expired_commerce_sessions()
RETURNS void AS $$
BEGIN
    -- Cleanup food sessions
    UPDATE food_order_sessions 
    SET status = 'EXPIRED' 
    WHERE status = 'ITEMS_SELECTED' 
    AND expires_at < NOW();
    
    -- Cleanup ecommerce sessions
    UPDATE ecommerce_purchase_sessions 
    SET status = 'EXPIRED' 
    WHERE status = 'CART_READY' 
    AND expires_at < NOW();
    
    -- Cleanup grocery sessions
    UPDATE grocery_order_sessions 
    SET status = 'EXPIRED' 
    WHERE status = 'CART_READY' 
    AND expires_at < NOW();
    
    -- Cleanup ride sessions (from previous migration)
    UPDATE ride_booking_sessions 
    SET status = 'EXPIRED' 
    WHERE status = 'OPTIONS_SHOWN' 
    AND expires_at < NOW();
END;
$$ LANGUAGE plpgsql;

-- Schedule cleanup to run every 5 minutes
-- Note: This would typically be handled by a cron job or background task