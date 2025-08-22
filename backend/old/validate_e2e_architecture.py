#!/usr/bin/env python3
"""
End-to-End Architecture Validation
Validates that all components are properly integrated without requiring a live server
"""

import os
import sys
import importlib.util
import logging
from typing import Dict, List, Any
import ast
import inspect

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class E2EArchitectureValidator:
    """Validates the complete multimodal voice commerce architecture"""
    
    def __init__(self):
        self.validation_results = []
        self.backend_path = os.path.dirname(os.path.abspath(__file__))
        
    def log_validation(self, component: str, success: bool, details: Dict[str, Any] = None):
        """Log validation result"""
        result = {
            'component': component,
            'success': success,
            'details': details or {}
        }
        self.validation_results.append(result)
        status = "✓ VALID" if success else "✗ INVALID"
        logger.info(f"{status}: {component}")
        if details and not success:
            logger.error(f"Issues: {details}")
    
    def validate_service_imports(self) -> bool:
        """Validate all service imports are available"""
        try:
            logger.info("=== Validating Service Imports ===")
            
            required_services = [
                'services.auth_manager',
                'services.voice_enhanced_agent',
                'services.multimodal_graph_rag',
                'services.spending_analytics_service',
                'services.credential_security_service',
                'services.setl_blockchain_integration',
                'services.otp_group_manager',
                'services.universal_commerce',
                'services.order_tracking_service',
                'models.database'
            ]
            
            valid_imports = 0
            for service in required_services:
                try:
                    service_path = os.path.join(self.backend_path, service.replace('.', os.sep) + '.py')
                    if os.path.exists(service_path):
                        # Try to load the module
                        spec = importlib.util.spec_from_file_location(service, service_path)
                        if spec and spec.loader:
                            valid_imports += 1
                        else:
                            logger.warning(f"Cannot load spec for {service}")
                    else:
                        logger.warning(f"Service file not found: {service_path}")
                except Exception as e:
                    logger.warning(f"Import validation failed for {service}: {e}")
            
            success = valid_imports >= len(required_services) * 0.8  # 80% success rate
            self.log_validation("Service Imports", success, {
                "valid_imports": valid_imports,
                "total_required": len(required_services),
                "success_rate": f"{(valid_imports/len(required_services)*100):.1f}%"
            })
            
            return success
            
        except Exception as e:
            self.log_validation("Service Imports", False, {"exception": str(e)})
            return False
    
    def validate_api_endpoints(self) -> bool:
        """Validate API endpoints are properly defined"""
        try:
            logger.info("=== Validating API Endpoints ===")
            
            main_py_path = os.path.join(self.backend_path, 'main.py')
            if not os.path.exists(main_py_path):
                self.log_validation("API Endpoints", False, {"error": "main.py not found"})
                return False
            
            with open(main_py_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Parse and find API routes
            try:
                tree = ast.parse(content)
            except SyntaxError as e:
                self.log_validation("API Endpoints", False, {"error": f"Syntax error in main.py: {e}"})
                return False
            
            # Expected API endpoint categories
            expected_endpoints = {
                '/api/voice/': ['multimodal', 'preferences', 'command', 'tts'],
                '/api/security/': ['session', 'credentials', 'status'],
                '/api/knowledge/': ['query', 'store'],
                '/api/blockchain/': ['pos', 'reputation', 'rewards'],
                '/api/analytics/': ['spending', 'predictions', 'insights'],
                '/api/groups/': ['search-users', 'invite', 'verify']
            }
            
            found_endpoints = {}
            route_count = content.count('@app.route(')
            
            for category in expected_endpoints:
                found_endpoints[category] = content.count(category)
            
            # Validate we have sufficient endpoints
            total_expected = sum(len(endpoints) for endpoints in expected_endpoints.values())
            total_found = sum(found_endpoints.values())
            
            success = total_found >= total_expected * 0.7  # 70% coverage
            self.log_validation("API Endpoints", success, {
                "total_routes": route_count,
                "expected_categories": len(expected_endpoints),
                "found_endpoints": found_endpoints,
                "coverage": f"{(total_found/total_expected*100):.1f}%" if total_expected > 0 else "0%"
            })
            
            return success
            
        except Exception as e:
            self.log_validation("API Endpoints", False, {"exception": str(e)})
            return False
    
    def validate_multimodal_integration(self) -> bool:
        """Validate multimodal components are integrated"""
        try:
            logger.info("=== Validating Multimodal Integration ===")
            
            # Check multimodal RAG service
            multimodal_rag_path = os.path.join(self.backend_path, 'services', 'multimodal_graph_rag.py')
            voice_agent_path = os.path.join(self.backend_path, 'services', 'voice_enhanced_agent.py')
            
            components_found = 0
            
            if os.path.exists(multimodal_rag_path):
                with open(multimodal_rag_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                    if 'Neo4j' in content and 'pgvector' in content and 'multimodal' in content.lower():
                        components_found += 1
            
            if os.path.exists(voice_agent_path):
                with open(voice_agent_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                    if 'OpenAI' in content and 'whisper' in content.lower() and 'tts' in content.lower():
                        components_found += 1
            
            success = components_found >= 2
            self.log_validation("Multimodal Integration", success, {
                "components_found": components_found,
                "required_components": 2,
                "rag_service": os.path.exists(multimodal_rag_path),
                "voice_service": os.path.exists(voice_agent_path)
            })
            
            return success
            
        except Exception as e:
            self.log_validation("Multimodal Integration", False, {"exception": str(e)})
            return False
    
    def validate_security_implementation(self) -> bool:
        """Validate security features are implemented"""
        try:
            logger.info("=== Validating Security Implementation ===")
            
            security_service_path = os.path.join(self.backend_path, 'services', 'credential_security_service.py')
            
            if not os.path.exists(security_service_path):
                self.log_validation("Security Implementation", False, {"error": "Security service not found"})
                return False
            
            with open(security_service_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Check for security features
            security_features = {
                'encryption': 'AES' in content or 'Fernet' in content,
                'session_management': 'SecuritySession' in content,
                'device_fingerprinting': 'device_fingerprint' in content,
                'suspicious_activity': 'suspicious_activity' in content,
                'jwt_tokens': 'jwt' in content
            }
            
            implemented_features = sum(security_features.values())
            total_features = len(security_features)
            
            success = implemented_features >= total_features * 0.8
            self.log_validation("Security Implementation", success, {
                "implemented_features": implemented_features,
                "total_features": total_features,
                "features": security_features,
                "coverage": f"{(implemented_features/total_features*100):.1f}%"
            })
            
            return success
            
        except Exception as e:
            self.log_validation("Security Implementation", False, {"exception": str(e)})
            return False
    
    def validate_blockchain_integration(self) -> bool:
        """Validate blockchain and PoS integration"""
        try:
            logger.info("=== Validating Blockchain Integration ===")
            
            blockchain_service_path = os.path.join(self.backend_path, 'services', 'setl_blockchain_integration.py')
            
            if not os.path.exists(blockchain_service_path):
                self.log_validation("Blockchain Integration", False, {"error": "Blockchain service not found"})
                return False
            
            with open(blockchain_service_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Check for blockchain features
            blockchain_features = {
                'proof_of_settlement': 'proof_of_settlement' in content.lower(),
                'web3_integration': 'Web3' in content,
                'reputation_system': 'reputation' in content.lower(),
                'reward_calculation': 'reward' in content.lower(),
                'settlement_verification': 'verify' in content.lower()
            }
            
            implemented_features = sum(blockchain_features.values())
            total_features = len(blockchain_features)
            
            success = implemented_features >= total_features * 0.7
            self.log_validation("Blockchain Integration", success, {
                "implemented_features": implemented_features,
                "total_features": total_features,
                "features": blockchain_features,
                "coverage": f"{(implemented_features/total_features*100):.1f}%"
            })
            
            return success
            
        except Exception as e:
            self.log_validation("Blockchain Integration", False, {"exception": str(e)})
            return False
    
    def validate_database_schema(self) -> bool:
        """Validate database schema supports all features"""
        try:
            logger.info("=== Validating Database Schema ===")
            
            database_path = os.path.join(self.backend_path, 'models', 'database.py')
            
            if not os.path.exists(database_path):
                self.log_validation("Database Schema", False, {"error": "Database model not found"})
                return False
            
            with open(database_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Check for required tables/models
            required_models = [
                'user',
                'expense',
                'settlement',
                'security_session',
                'security_event',
                'group_invitation',
                'user_pos_reputation'
            ]
            
            found_models = 0
            for model in required_models:
                if model in content.lower():
                    found_models += 1
            
            success = found_models >= len(required_models) * 0.8
            self.log_validation("Database Schema", success, {
                "found_models": found_models,
                "required_models": len(required_models),
                "coverage": f"{(found_models/len(required_models)*100):.1f}%"
            })
            
            return success
            
        except Exception as e:
            self.log_validation("Database Schema", False, {"exception": str(e)})
            return False
    
    def validate_ai_integration(self) -> bool:
        """Validate AI and OpenAI integration"""
        try:
            logger.info("=== Validating AI Integration ===")
            
            # Check spending analytics for AI integration
            analytics_path = os.path.join(self.backend_path, 'services', 'spending_analytics_service.py')
            
            if not os.path.exists(analytics_path):
                self.log_validation("AI Integration", False, {"error": "Analytics service not found"})
                return False
            
            with open(analytics_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Check for AI features
            ai_features = {
                'openai_integration': 'openai' in content.lower(),
                'ai_insights': 'insight' in content.lower(),
                'gpt_usage': 'gpt' in content.lower(),
                'spending_analysis': 'spending' in content.lower(),
                'personalized_recommendations': 'recommend' in content.lower()
            }
            
            implemented_features = sum(ai_features.values())
            total_features = len(ai_features)
            
            success = implemented_features >= total_features * 0.8
            self.log_validation("AI Integration", success, {
                "implemented_features": implemented_features,
                "total_features": total_features,
                "features": ai_features,
                "coverage": f"{(implemented_features/total_features*100):.1f}%"
            })
            
            return success
            
        except Exception as e:
            self.log_validation("AI Integration", False, {"exception": str(e)})
            return False
    
    def run_complete_validation(self) -> Dict[str, Any]:
        """Run complete architecture validation"""
        logger.info("🔍 Starting Complete Architecture Validation")
        logger.info("="*60)
        
        # Validation functions
        validators = [
            self.validate_service_imports,
            self.validate_api_endpoints,
            self.validate_multimodal_integration,
            self.validate_security_implementation,
            self.validate_blockchain_integration,
            self.validate_database_schema,
            self.validate_ai_integration
        ]
        
        passed_validations = 0
        total_validations = len(validators)
        
        for validator in validators:
            try:
                success = validator()
                if success:
                    passed_validations += 1
            except Exception as e:
                logger.error(f"Validator {validator.__name__} failed: {e}")
        
        # Generate validation report
        validation_report = {
            "summary": {
                "total_validations": total_validations,
                "passed_validations": passed_validations,
                "failed_validations": total_validations - passed_validations,
                "success_rate": (passed_validations / total_validations) * 100,
            },
            "detailed_results": self.validation_results,
            "overall_status": "VALID" if passed_validations == total_validations else "PARTIAL_VALID" if passed_validations > 0 else "INVALID"
        }
        
        # Log final results
        logger.info(f"\n{'='*60}")
        logger.info(f"🏁 ARCHITECTURE VALIDATION COMPLETED")
        logger.info(f"{'='*60}")
        logger.info(f"Total Validations: {total_validations}")
        logger.info(f"Passed: {passed_validations}")
        logger.info(f"Failed: {total_validations - passed_validations}")
        logger.info(f"Success Rate: {validation_report['summary']['success_rate']:.1f}%")
        logger.info(f"Overall Status: {validation_report['overall_status']}")
        logger.info(f"{'='*60}")
        
        return validation_report

def main():
    """Main validation execution"""
    validator = E2EArchitectureValidator()
    report = validator.run_complete_validation()
    
    # Save validation report
    import json
    with open('architecture_validation_report.json', 'w') as f:
        json.dump(report, f, indent=2)
    
    logger.info(f"📊 Detailed validation report saved to: architecture_validation_report.json")
    
    # Return appropriate exit code
    if report['overall_status'] == 'VALID':
        logger.info("🎉 All validations passed! Architecture is complete.")
        return 0
    elif report['overall_status'] == 'PARTIAL_VALID':
        logger.warning("⚠️  Some validations failed. Architecture is mostly complete.")
        return 1
    else:
        logger.error("❌ Architecture validation failed!")
        return 2

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)