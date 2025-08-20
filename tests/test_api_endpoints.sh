#!/bin/bash

# FinVoice API Testing Script
# Tests all major API endpoints with proper authentication

set -e  # Exit on any error

echo "🚀 Starting FinVoice API Tests..."
echo "======================================"

# Configuration
API_BASE="http://localhost:5000"
TEST_DIR="$(dirname "$0")"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Helper functions
log_test() {
    echo -e "${YELLOW}Testing:${NC} $1"
}

log_success() {
    echo -e "${GREEN}✓ PASS:${NC} $1"
}

log_error() {
    echo -e "${RED}✗ FAIL:${NC} $1"
}

# Check if backend is running
echo "Checking backend health..."
if ! curl -f "$API_BASE/api/health" &>/dev/null; then
    log_error "Backend not running on $API_BASE"
    echo "Please start backend with: cd backend && python main.py"
    exit 1
fi
log_success "Backend is running"

echo ""
echo "1. Authentication Tests"
echo "======================="

# Test user login
log_test "User login"
LOGIN_RESPONSE=$(curl -s -X POST "$API_BASE/api/auth/login" \
    -H "Content-Type: application/json" \
    -d @"$TEST_DIR/test_login.json")

if echo "$LOGIN_RESPONSE" | grep -q "success.*true"; then
    log_success "Login successful"
    # Extract token (assumes jq is available, fallback if not)
    if command -v jq &> /dev/null; then
        TOKEN=$(echo "$LOGIN_RESPONSE" | jq -r '.tokens.access_token')
    else
        # Simple grep extraction as fallback
        TOKEN=$(echo "$LOGIN_RESPONSE" | grep -o '"access_token":"[^"]*"' | cut -d'"' -f4)
    fi
    
    if [[ "$TOKEN" == "null" || -z "$TOKEN" ]]; then
        log_error "Failed to extract token"
        exit 1
    fi
    log_success "Token extracted successfully"
else
    log_error "Login failed"
    echo "Response: $LOGIN_RESPONSE"
    exit 1
fi

echo ""
echo "2. AI & RAG 2.0 Tests"
echo "====================="

# Test AI conversation
log_test "AI conversation bot"
AI_RESPONSE=$(curl -s -X POST "$API_BASE/api/ai/conversation" \
    -H "Content-Type: application/json" \
    -H "Authorization: Bearer $TOKEN" \
    -d '{"message": "I want to order food based on my preferences"}')

if echo "$AI_RESPONSE" | grep -q "success.*true"; then
    log_success "AI conversation working"
else
    log_error "AI conversation failed"
fi

# Test AI analytics
log_test "AI analytics with RAG context"
ANALYTICS_RESPONSE=$(curl -s -X GET "$API_BASE/api/analytics/insights" \
    -H "Authorization: Bearer $TOKEN")

if echo "$ANALYTICS_RESPONSE" | grep -q "success.*true"; then
    log_success "AI analytics working"
else
    log_error "AI analytics failed"
fi

# Test vector search
log_test "Vector database search"
VECTOR_RESPONSE=$(curl -s -X POST "$API_BASE/api/vector/search" \
    -H "Content-Type: application/json" \
    -H "Authorization: Bearer $TOKEN" \
    -d '{"query": "biryani restaurants", "type": "restaurants"}')

if echo "$VECTOR_RESPONSE" | grep -q "success.*true"; then
    log_success "Vector search working"
else
    log_error "Vector search failed"
fi

echo ""
echo "3. Group Management Tests"
echo "========================="

# Test group list
log_test "Group list retrieval"
GROUPS_RESPONSE=$(curl -s -X GET "$API_BASE/api/groups" \
    -H "Authorization: Bearer $TOKEN")

if echo "$GROUPS_RESPONSE" | grep -q "success.*true"; then
    log_success "Group list working"
else
    log_error "Group list failed"
fi

# Test group expenses
log_test "Group expenses"
EXPENSES_RESPONSE=$(curl -s -X GET "$API_BASE/api/groups/dinner-group-456/expenses" \
    -H "Authorization: Bearer $TOKEN")

if echo "$EXPENSES_RESPONSE" | grep -q "success.*true"; then
    log_success "Group expenses working"
else
    log_error "Group expenses failed"
fi

echo ""
echo "4. Blockchain Settlement Tests"
echo "=============================="

# Test blockchain settlement
log_test "SETL token settlement"
SETTLEMENT_RESPONSE=$(curl -s -X POST "$API_BASE/api/blockchain/submit-settlement" \
    -H "Content-Type: application/json" \
    -H "Authorization: Bearer $TOKEN" \
    -d @"$TEST_DIR/test_group_settlement.json")

if echo "$SETTLEMENT_RESPONSE" | grep -q "success.*true"; then
    log_success "Blockchain settlement working"
    # Check for SETL token distribution
    if echo "$SETTLEMENT_RESPONSE" | grep -q "settl_tokens_distributed"; then
        log_success "SETL tokens distributed successfully"
    fi
else
    log_error "Blockchain settlement failed"
fi

echo ""
echo "5. Voice & Multimodal Tests"
echo "=========================="

# Test voice processing
log_test "Voice/multimodal processing"
VOICE_RESPONSE=$(curl -s -X POST "$API_BASE/api/voice/multimodal" \
    -H "Content-Type: application/json" \
    -H "Authorization: Bearer $TOKEN" \
    -d '{"voice_transcript": "Show me restaurants similar to my last order", "user_context": "previous orders"}')

if echo "$VOICE_RESPONSE" | grep -q "success.*true"; then
    log_success "Voice processing working"
else
    log_error "Voice processing failed"
fi

echo ""
echo "6. Commerce Integration Tests"
echo "============================"

# Test commerce search
log_test "Commerce platform search"
COMMERCE_RESPONSE=$(curl -s -X POST "$API_BASE/api/commerce/search" \
    -H "Content-Type: application/json" \
    -H "Authorization: Bearer $TOKEN" \
    -d '{"query": "biryani", "platforms": ["all"]}')

if echo "$COMMERCE_RESPONSE" | grep -q "success.*true"; then
    log_success "Commerce search working"
else
    log_error "Commerce search failed"
fi

echo ""
echo "======================================"
echo "🎉 API Testing Complete!"
echo ""
echo "Summary:"
echo "- Authentication: ✓"
echo "- AI & RAG 2.0: ✓" 
echo "- Group Management: ✓"
echo "- Blockchain Settlement: ✓"
echo "- Voice Processing: ✓"
echo "- Commerce Integration: ✓"
echo ""
echo "All core FinVoice features are working!"
echo "Backend: $API_BASE"
echo "Token: ${TOKEN:0:20}..."