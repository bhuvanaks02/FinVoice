-- Ride Booking Enhanced Database Tables
-- Stores detailed ride booking information with multi-step confirmation flow

-- Table for storing ride booking sessions (before confirmation)
CREATE TABLE IF NOT EXISTS ride_booking_sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) NOT NULL,
    pickup_location TEXT NOT NULL,
    destination TEXT NOT NULL,
    platform VARCHAR(20) NOT NULL, -- 'uber', 'ola'
    estimated_distance DECIMAL(5,2), -- in km
    estimated_time INTEGER, -- in minutes
    surge_multiplier DECIMAL(3,2) DEFAULT 1.0,
    
    -- Available options from the platform
    options JSONB NOT NULL, -- Array of ride types with fare estimates
    
    -- Selected option (after user choice)
    selected_ride_type VARCHAR(50),
    selected_fare DECIMAL(8,2),
    selected_eta INTEGER, -- in minutes
    payment_method VARCHAR(20),
    
    -- Session status
    status VARCHAR(20) DEFAULT 'OPTIONS_SHOWN', -- 'OPTIONS_SHOWN', 'CONFIRMED', 'CANCELLED', 'EXPIRED'
    confirmed_at TIMESTAMP,
    expires_at TIMESTAMP DEFAULT (NOW() + INTERVAL '10 minutes'), -- Session expires in 10 minutes
    
    -- Booking result (after confirmation)
    booking_id VARCHAR(50), -- Platform booking ID
    expense_id VARCHAR(50), -- Links to personal_expenses
    driver_details JSONB, -- Driver name, vehicle info, etc.
    
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Table for ride booking confirmations tracking
CREATE TABLE IF NOT EXISTS ride_booking_confirmations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID REFERENCES ride_booking_sessions(id) NOT NULL,
    user_id UUID REFERENCES users(id) NOT NULL,
    
    -- Confirmation details
    ride_type VARCHAR(50) NOT NULL,
    fare_amount DECIMAL(8,2) NOT NULL,
    estimated_time INTEGER NOT NULL,
    payment_method VARCHAR(20) NOT NULL,
    
    -- User confirmation
    confirmed BOOLEAN NOT NULL,
    confirmation_timestamp TIMESTAMP DEFAULT NOW(),
    
    -- Result after confirmation
    booking_successful BOOLEAN,
    booking_id VARCHAR(50),
    error_message TEXT,
    
    created_at TIMESTAMP DEFAULT NOW()
);

-- Enhanced ride tracking table (real-time status updates)
CREATE TABLE IF NOT EXISTS ride_status_tracking (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    booking_id VARCHAR(50) NOT NULL,
    user_id UUID REFERENCES users(id) NOT NULL,
    platform VARCHAR(20) NOT NULL,
    
    -- Current ride status
    status VARCHAR(30) NOT NULL, -- 'BOOKED', 'DRIVER_ASSIGNED', 'DRIVER_ARRIVING', 'RIDE_STARTED', 'RIDE_COMPLETED', 'CANCELLED'
    status_timestamp TIMESTAMP DEFAULT NOW(),
    
    -- Driver and vehicle details
    driver_name VARCHAR(100),
    driver_phone VARCHAR(15),
    driver_rating DECIMAL(2,1),
    vehicle_number VARCHAR(20),
    vehicle_model VARCHAR(50),
    vehicle_color VARCHAR(30),
    
    -- Location tracking
    driver_lat DECIMAL(10,8),
    driver_lng DECIMAL(11,8),
    estimated_arrival_time INTEGER, -- minutes
    
    -- Trip details
    pickup_time TIMESTAMP,
    drop_time TIMESTAMP,
    actual_fare DECIMAL(8,2),
    actual_distance DECIMAL(5,2),
    
    -- Additional metadata
    tracking_data JSONB, -- Platform-specific tracking data
    
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_ride_sessions_user_status ON ride_booking_sessions(user_id, status, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_ride_sessions_expires ON ride_booking_sessions(expires_at, status);
CREATE INDEX IF NOT EXISTS idx_ride_confirmations_session ON ride_booking_confirmations(session_id);
CREATE INDEX IF NOT EXISTS idx_ride_tracking_booking ON ride_status_tracking(booking_id, status_timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_ride_tracking_user ON ride_status_tracking(user_id, status, created_at DESC);

-- Function to cleanup expired sessions
CREATE OR REPLACE FUNCTION cleanup_expired_ride_sessions()
RETURNS void AS $$
BEGIN
    UPDATE ride_booking_sessions 
    SET status = 'EXPIRED' 
    WHERE status = 'OPTIONS_SHOWN' 
    AND expires_at < NOW();
END;
$$ LANGUAGE plpgsql;

-- Add a trigger to auto-update timestamps
CREATE OR REPLACE FUNCTION update_ride_session_timestamp()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER ride_session_update_trigger
    BEFORE UPDATE ON ride_booking_sessions
    FOR EACH ROW
    EXECUTE FUNCTION update_ride_session_timestamp();

CREATE TRIGGER ride_tracking_update_trigger
    BEFORE UPDATE ON ride_status_tracking
    FOR EACH ROW
    EXECUTE FUNCTION update_ride_session_timestamp();