#!/usr/bin/env python3
"""
FinVoice: AI-Powered Voice Commerce Assistant
Simplified Backend for Testing
"""

import os
import json
import logging
import sys
from datetime import datetime
from flask import Flask, request, jsonify
from flask_cors import CORS
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-secret-key')

# Enable CORS
CORS(app, origins=["http://localhost:3000", "http://localhost:5173"])

# Basic health check
@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'environment': os.getenv('ENVIRONMENT', 'development'),
        'services': {
            'openai': bool(os.getenv('OPENAI_API_KEY')),
            'database': bool(os.getenv('DATABASE_URL')),
            'redis': bool(os.getenv('REDIS_URL'))
        }
    })

# Test authentication endpoints
@app.route('/api/auth/register', methods=['POST'])
def register():
    """Test registration endpoint"""
    data = request.get_json()
    return jsonify({
        'success': True,
        'message': 'User registered successfully',
        'user_id': 'test-user-123'
    })

@app.route('/api/auth/login', methods=['POST'])
def login():
    """Test login endpoint"""
    data = request.get_json()
    return jsonify({
        'success': True,
        'user': {
            'id': 'test-user-123',
            'email': data.get('email', 'test@example.com'),
            'username': 'testuser',
            'firstName': 'Test',
            'lastName': 'User'
        },
        'tokens': {
            'access_token': 'test-jwt-token',
            'refresh_token': 'test-refresh-token'
        }
    })

# Test voice processing
@app.route('/api/voice/multimodal', methods=['POST'])
def voice_multimodal():
    """Test multimodal voice processing"""
    return jsonify({
        'success': True,
        'response': 'Voice processing working! I can help you with orders, expenses, and more.',
        'modalities_processed': ['text'],
        'ai_insights': 'This is a test response from the voice AI system.'
    })

# Test RAG system
@app.route('/api/knowledge/query', methods=['POST'])
def knowledge_query():
    """Test knowledge graph query"""
    data = request.get_json()
    return jsonify({
        'success': True,
        'results': [
            {
                'content': 'Sample knowledge result',
                'similarity_score': 0.85,
                'source': 'vector_database'
            }
        ],
        'query': data.get('query', ''),
        'graph_context': {
            'user_concepts': ['food', 'budget', 'savings'],
            'related_items': []
        }
    })

# Test blockchain integration
@app.route('/api/blockchain/reputation', methods=['GET'])
def blockchain_reputation():
    """Test blockchain reputation"""
    return jsonify({
        'success': True,
        'reputation': {
            'score': 95,
            'tier': 'gold',
            'setl_balance': 1250.50,
            'total_settlements': 42
        }
    })

# Test analytics
@app.route('/api/analytics/spending', methods=['GET'])
def spending_analytics():
    """Test spending analytics"""
    return jsonify({
        'success': True,
        'analytics': {
            'total_spent': 15750.00,
            'categories': [
                {'name': 'Food', 'amount': 6500.00, 'percentage': 41.3},
                {'name': 'Transport', 'amount': 3200.00, 'percentage': 20.3},
                {'name': 'Shopping', 'amount': 5050.00, 'percentage': 32.1}
            ],
            'insights': [
                'You spent 15% more on food this month',
                'Consider using public transport to save ₹800/month'
            ]
        }
    })

# Test group management
@app.route('/api/groups', methods=['GET'])
def get_groups():
    """Test groups endpoint"""
    return jsonify({
        'success': True,
        'groups': [
            {
                'id': 'group-123',
                'name': 'College Friends',
                'members': ['You', 'Raj', 'Priya'],
                'balance': -234.50,
                'total_expenses': 2500.00
            }
        ]
    })

@app.route('/api/groups/invite', methods=['POST'])
def invite_to_group():
    """Test group invitation"""
    data = request.get_json()
    return jsonify({
        'success': True,
        'message': f"Invitation sent to {data.get('email', 'test@example.com')}",
        'invitation_id': 'invite-456'
    })

if __name__ == '__main__':
    logger.info("Starting FinVoice Development Server...")
    logger.info(f"Environment: {os.getenv('ENVIRONMENT', 'development')}")
    logger.info(f"OpenAI API: {'✓' if os.getenv('OPENAI_API_KEY') else '✗'}")
    
    app.run(
        host='0.0.0.0',
        port=int(os.getenv('PORT', 8000)),
        debug=True
    )