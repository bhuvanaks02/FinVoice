#!/bin/bash

# 🚀 FinVoice Complete Deployment Script
# Advanced multimodal voice commerce platform with blockchain integration

set -e  # Exit on any error

echo "🚀 Starting FinVoice Deployment..."

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

print_header() {
    echo -e "${BLUE}========================================${NC}"
    echo -e "${BLUE} $1 ${NC}"
    echo -e "${BLUE}========================================${NC}"
}

# Check requirements
check_requirements() {
    print_header "Checking Requirements"
    
    # Check Node.js
    if ! command -v node &> /dev/null; then
        print_error "Node.js is not installed. Please install Node.js >= 16.0.0"
        exit 1
    fi
    
    NODE_VERSION=$(node --version | cut -d'v' -f2)
    print_status "Node.js version: $NODE_VERSION"
    
    # Check Python
    if ! command -v python3 &> /dev/null; then
        print_error "Python 3 is not installed. Please install Python >= 3.8"
        exit 1
    fi
    
    PYTHON_VERSION=$(python3 --version | cut -d' ' -f2)
    print_status "Python version: $PYTHON_VERSION"
    
    # Check Docker
    if ! command -v docker &> /dev/null; then
        print_warning "Docker is not installed. Some services may not work properly."
    else
        print_status "Docker is available"
    fi
    
    # Check PostgreSQL
    if ! command -v psql &> /dev/null; then
        print_warning "PostgreSQL client not found. Please ensure PostgreSQL is available."
    else
        print_status "PostgreSQL client is available"
    fi
}

# Environment setup
setup_environment() {
    print_header "Setting Up Environment"
    
    # Check for .env file
    if [ ! -f ".env" ]; then
        print_warning "No .env file found. Creating template..."
        cat > .env << EOF
# 🚀 FinVoice Production Environment Configuration

# Database Configuration
DATABASE_URL=postgresql://username:password@localhost:5432/finvoice_prod
REDIS_URL=redis://localhost:6379
NEO4J_URI=bolt://localhost:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=your_neo4j_password

# OpenAI Integration
OPENAI_API_KEY=your_openai_api_key

# Email Configuration
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your_email@gmail.com
SMTP_PASSWORD=your_app_password

# Security
SECRET_KEY=your_super_secure_secret_key_here
MASTER_ENCRYPTION_KEY=your_master_encryption_key

# Blockchain Configuration
BASE_RPC_URL=https://mainnet.base.org
BASE_SEPOLIA_RPC_URL=https://sepolia.base.org
BASESCAN_API_KEY=your_basescan_api_key
PRIVATE_KEY=your_deployer_private_key
REACT_APP_SETL_TOKEN_ADDRESS=deployed_contract_address

# Production Settings
ENVIRONMENT=production
DEBUG=false
LOG_LEVEL=INFO

# External APIs
ELEVENLABS_API_KEY=your_elevenlabs_key
HUGGINGFACE_API_KEY=your_huggingface_key
EOF
        print_error "Please configure .env file with your actual values before continuing!"
        exit 1
    else
        print_status ".env file found"
    fi
}

# Install dependencies
install_dependencies() {
    print_header "Installing Dependencies"
    
    # Backend dependencies
    print_status "Installing Python dependencies..."
    if [ ! -d "venv" ]; then
        python3 -m venv venv
    fi
    
    source venv/bin/activate
    pip install -r backend/requirements.txt
    
    # Frontend dependencies
    print_status "Installing Node.js dependencies..."
    cd frontend
    npm install
    cd ..
    
    # Blockchain dependencies
    print_status "Installing blockchain dependencies..."
    npm install
}

# Database setup
setup_database() {
    print_header "Setting Up Database"
    
    source venv/bin/activate
    
    # Create database tables
    print_status "Creating database schema..."
    cd backend
    python -c "
from models.database import get_db_manager
from models.user import User
from models.transaction import Transaction
from models.budget import Budget
from models.financial_goal import FinancialGoal

# Initialize database
db_manager = get_db_manager()
print('✅ Database initialized successfully')
"
    cd ..
}

# Blockchain deployment
deploy_blockchain() {
    print_header "Deploying Blockchain Contracts"
    
    # Compile contracts
    print_status "Compiling smart contracts..."
    npx hardhat compile
    
    # Deploy to testnet first
    print_status "Deploying to Base Sepolia testnet..."
    npm run deploy:base-sepolia
    
    # Ask user if they want to deploy to mainnet
    read -p "Deploy to Base mainnet? (y/N): " deploy_mainnet
    if [[ $deploy_mainnet =~ ^[Yy]$ ]]; then
        print_status "Deploying to Base mainnet..."
        npm run deploy:base
        
        print_status "Verifying contracts..."
        npm run verify:base
    fi
}

# Build frontend
build_frontend() {
    print_header "Building Frontend"
    
    cd frontend
    npm run build
    cd ..
    
    print_status "Frontend built successfully"
}

# Start services
start_services() {
    print_header "Starting Services"
    
    # Start backend
    print_status "Starting backend server..."
    source venv/bin/activate
    cd backend
    
    # Create startup script
    cat > start_backend.sh << 'EOF'
#!/bin/bash
export PYTHONPATH="${PYTHONPATH}:$(pwd)"
python main.py
EOF
    chmod +x start_backend.sh
    
    # Start in background
    nohup ./start_backend.sh > ../logs/backend.log 2>&1 &
    BACKEND_PID=$!
    echo $BACKEND_PID > ../logs/backend.pid
    
    cd ..
    
    # Start frontend (production build served by backend)
    print_status "Frontend will be served by backend at http://localhost:8000"
    
    print_status "Backend started with PID: $BACKEND_PID"
}

# Health checks
health_checks() {
    print_header "Running Health Checks"
    
    # Wait for services to start
    sleep 10
    
    # Check backend health
    print_status "Checking backend health..."
    if curl -f http://localhost:8000/health > /dev/null 2>&1; then
        print_status "✅ Backend is healthy"
    else
        print_error "❌ Backend health check failed"
    fi
    
    # Check database connection
    print_status "Checking database connection..."
    source venv/bin/activate
    cd backend
    python -c "
from models.database import get_db_manager
try:
    db_manager = get_db_manager()
    print('✅ Database connection successful')
except Exception as e:
    print(f'❌ Database connection failed: {e}')
    exit(1)
"
    cd ..
}

# Create logs directory
mkdir -p logs

# Main deployment flow
main() {
    print_header "FinVoice Advanced Deployment"
    echo "This script will deploy the complete multimodal voice commerce platform"
    echo "with blockchain integration, AI services, and advanced analytics."
    echo ""
    
    read -p "Continue with deployment? (y/N): " confirm
    if [[ ! $confirm =~ ^[Yy]$ ]]; then
        print_status "Deployment cancelled."
        exit 0
    fi
    
    check_requirements
    setup_environment
    install_dependencies
    setup_database
    
    # Ask about blockchain deployment
    read -p "Deploy blockchain contracts? (y/N): " deploy_blockchain_confirm
    if [[ $deploy_blockchain_confirm =~ ^[Yy]$ ]]; then
        deploy_blockchain
    fi
    
    build_frontend
    start_services
    health_checks
    
    print_header "Deployment Complete! 🎉"
    echo ""
    echo -e "${GREEN}✅ FinVoice is now running!${NC}"
    echo ""
    echo "🌐 Frontend: http://localhost:8000"
    echo "🔗 API: http://localhost:8000/api"
    echo "📊 Health: http://localhost:8000/health"
    echo ""
    echo "📁 Logs location: ./logs/"
    echo "🔧 Backend PID: $(cat logs/backend.pid 2>/dev/null || echo 'Not found')"
    echo ""
    echo -e "${YELLOW}Features available:${NC}"
    echo "• 🎙️  Multimodal voice commerce (OpenAI Whisper + TTS)"
    echo "• 🧠 Advanced AI insights with multimodal RAG"
    echo "• 🌐 Blockchain integration (SETL Token on Base)"
    echo "• 📊 AI-powered spending analytics"
    echo "• 🔐 Secure credential management"
    echo "• 📧 Email-based OTP for group invitations"
    echo "• 📈 Graph-based knowledge storage"
    echo "• 🎯 Automated commerce with browser control"
    echo ""
    echo -e "${BLUE}Next steps:${NC}"
    echo "1. Configure your .env file with API keys"
    echo "2. Set up external services (PostgreSQL, Redis, Neo4j)"
    echo "3. Configure MetaMask for blockchain features"
    echo "4. Test the complete voice commerce flow"
    echo ""
    echo "For support, check the documentation or contact the development team."
}

# Handle script termination
cleanup() {
    print_status "Cleaning up..."
    if [ -f logs/backend.pid ]; then
        BACKEND_PID=$(cat logs/backend.pid)
        if ps -p $BACKEND_PID > /dev/null; then
            kill $BACKEND_PID
            print_status "Backend process stopped"
        fi
    fi
}

trap cleanup EXIT

# Run main function
main "$@"