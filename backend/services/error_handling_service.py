"""
Production-Ready Error Handling and Fallback System for FinVoice
Comprehensive error recovery, logging, and fallback mechanisms
"""

import os
import json
import logging
import traceback
import time
from typing import Dict, List, Any, Optional, Callable
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from functools import wraps
from enum import Enum
import threading
import asyncio
from concurrent.futures import ThreadPoolExecutor

from models.database import get_db_manager

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ErrorSeverity(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class ServiceType(Enum):
    VOICE_PROCESSING = "voice_processing"
    BROWSER_AUTOMATION = "browser_automation" 
    COMMERCE_SERVICE = "commerce_service"
    BLOCKCHAIN = "blockchain"
    DATABASE = "database"
    AUTHENTICATION = "authentication"
    PAYMENT = "payment"
    API_EXTERNAL = "api_external"

@dataclass
class ErrorContext:
    service_type: ServiceType
    operation: str
    user_id: Optional[str]
    request_data: Dict[str, Any]
    error_message: str
    error_type: str
    stack_trace: str
    timestamp: datetime
    severity: ErrorSeverity
    recovery_attempted: bool = False
    recovery_successful: bool = False

@dataclass
class FallbackResponse:
    success: bool
    message: str
    data: Dict[str, Any]
    fallback_used: str
    original_error: str
    user_friendly: bool = True

class CircuitBreaker:
    """Circuit breaker pattern for external services"""
    
    def __init__(self, failure_threshold: int = 5, recovery_timeout: int = 60):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.failure_count = 0
        self.last_failure_time = None
        self.state = "closed"  # closed, open, half-open
        self.lock = threading.RLock()
    
    def call(self, func: Callable, *args, **kwargs):
        """Execute function with circuit breaker protection"""
        with self.lock:
            if self.state == "open":
                if time.time() - self.last_failure_time < self.recovery_timeout:
                    raise Exception("Circuit breaker is OPEN - service unavailable")
                else:
                    self.state = "half-open"
            
            try:
                result = func(*args, **kwargs)
                self.on_success()
                return result
            except Exception as e:
                self.on_failure()
                raise e
    
    def on_success(self):
        """Reset circuit breaker on successful call"""
        self.failure_count = 0
        self.state = "closed"
    
    def on_failure(self):
        """Handle failure in circuit breaker"""
        self.failure_count += 1
        self.last_failure_time = time.time()
        
        if self.failure_count >= self.failure_threshold:
            self.state = "open"

class ErrorHandlingService:
    """Comprehensive error handling and recovery service"""
    
    def __init__(self):
        self.db_manager = get_db_manager()
        self.error_history = []
        self.circuit_breakers = {}
        self.retry_configs = {
            ServiceType.BROWSER_AUTOMATION: {'max_retries': 3, 'backoff': 2.0},
            ServiceType.COMMERCE_SERVICE: {'max_retries': 2, 'backoff': 1.5},
            ServiceType.BLOCKCHAIN: {'max_retries': 5, 'backoff': 3.0},
            ServiceType.DATABASE: {'max_retries': 3, 'backoff': 1.0},
            ServiceType.API_EXTERNAL: {'max_retries': 2, 'backoff': 2.0}
        }
        
        # Fallback responses
        self.fallback_responses = {
            ServiceType.VOICE_PROCESSING: self._voice_processing_fallback,
            ServiceType.BROWSER_AUTOMATION: self._browser_automation_fallback,
            ServiceType.COMMERCE_SERVICE: self._commerce_service_fallback,
            ServiceType.BLOCKCHAIN: self._blockchain_fallback,
            ServiceType.DATABASE: self._database_fallback,
            ServiceType.PAYMENT: self._payment_fallback
        }
        
        logger.info("Error Handling Service initialized")
    
    def handle_error(self, error: Exception, service_type: ServiceType, operation: str, 
                    user_id: str = None, request_data: Dict[str, Any] = None) -> FallbackResponse:
        """Main error handling entry point"""
        try:
            # Create error context
            error_context = ErrorContext(
                service_type=service_type,
                operation=operation,
                user_id=user_id,
                request_data=request_data or {},
                error_message=str(error),
                error_type=type(error).__name__,
                stack_trace=traceback.format_exc(),
                timestamp=datetime.now(),
                severity=self._classify_error_severity(error, service_type)
            )
            
            # Log error
            self._log_error(error_context)
            
            # Store in database for analysis
            self._store_error(error_context)
            
            # Attempt recovery
            recovery_result = self._attempt_recovery(error_context)
            
            if recovery_result.success:
                return recovery_result
            else:
                # Return appropriate fallback
                return self._get_fallback_response(error_context)
                
        except Exception as fallback_error:
            logger.critical(f"Error in error handler itself: {fallback_error}")
            return FallbackResponse(
                success=False,
                message="A system error occurred. Please try again later.",
                data={},
                fallback_used="emergency_fallback",
                original_error=str(error),
                user_friendly=True
            )
    
    def _classify_error_severity(self, error: Exception, service_type: ServiceType) -> ErrorSeverity:
        """Classify error severity based on type and service"""
        error_type = type(error).__name__
        
        # Critical errors
        if any(critical in error_type.lower() for critical in ['authentication', 'security', 'permission']):
            return ErrorSeverity.CRITICAL
        
        # High severity
        if service_type in [ServiceType.DATABASE, ServiceType.AUTHENTICATION, ServiceType.PAYMENT]:
            return ErrorSeverity.HIGH
        
        if any(high in error_type.lower() for high in ['connection', 'timeout', 'network']):
            return ErrorSeverity.HIGH
        
        # Medium severity
        if service_type in [ServiceType.BLOCKCHAIN, ServiceType.COMMERCE_SERVICE]:
            return ErrorSeverity.MEDIUM
        
        # Default to low
        return ErrorSeverity.LOW
    
    def _log_error(self, error_context: ErrorContext):
        """Log error with appropriate level"""
        log_msg = f"[{error_context.service_type.value}] {error_context.operation}: {error_context.error_message}"
        
        if error_context.severity == ErrorSeverity.CRITICAL:
            logger.critical(log_msg, extra={'error_context': asdict(error_context)})
        elif error_context.severity == ErrorSeverity.HIGH:
            logger.error(log_msg, extra={'error_context': asdict(error_context)})
        elif error_context.severity == ErrorSeverity.MEDIUM:
            logger.warning(log_msg, extra={'error_context': asdict(error_context)})
        else:
            logger.info(log_msg)
    
    def _store_error(self, error_context: ErrorContext):
        """Store error in database for analysis"""
        try:
            self.db_manager.store_error_log({
                'service_type': error_context.service_type.value,
                'operation': error_context.operation,
                'user_id': error_context.user_id,
                'error_message': error_context.error_message,
                'error_type': error_context.error_type,
                'severity': error_context.severity.value,
                'timestamp': error_context.timestamp.isoformat(),
                'request_data': json.dumps(error_context.request_data),
                'stack_trace': error_context.stack_trace
            })
        except Exception as e:
            logger.error(f"Failed to store error in database: {e}")
    
    def _attempt_recovery(self, error_context: ErrorContext) -> FallbackResponse:
        """Attempt automatic error recovery"""
        try:
            service_type = error_context.service_type
            
            # Get retry configuration
            retry_config = self.retry_configs.get(service_type, {'max_retries': 1, 'backoff': 1.0})
            
            # Skip recovery for critical errors
            if error_context.severity == ErrorSeverity.CRITICAL:
                return FallbackResponse(
                    success=False,
                    message="Critical error - manual intervention required",
                    data={},
                    fallback_used="no_recovery",
                    original_error=error_context.error_message
                )
            
            # Implement specific recovery strategies
            if service_type == ServiceType.BROWSER_AUTOMATION:
                return self._recover_browser_automation(error_context)
            elif service_type == ServiceType.DATABASE:
                return self._recover_database_connection(error_context)
            elif service_type == ServiceType.API_EXTERNAL:
                return self._recover_external_api(error_context)
            else:
                return FallbackResponse(success=False, message="No recovery available", data={}, 
                                      fallback_used="none", original_error=error_context.error_message)
                
        except Exception as e:
            logger.error(f"Recovery attempt failed: {e}")
            return FallbackResponse(success=False, message="Recovery failed", data={}, 
                                  fallback_used="recovery_failed", original_error=str(e))
    
    def _recover_browser_automation(self, error_context: ErrorContext) -> FallbackResponse:
        """Specific recovery for browser automation errors"""
        try:
            from .browser_automation import get_commerce_engine
            
            # Common browser issues and solutions
            if "browser" in error_context.error_message.lower():
                # Try to reset browser pool
                engine = get_commerce_engine()
                engine.cleanup()
                engine.__init__()  # Reinitialize
                
                return FallbackResponse(
                    success=True,
                    message="Browser automation recovered - please retry your request",
                    data={'recovery_action': 'browser_pool_reset'},
                    fallback_used="browser_recovery",
                    original_error=error_context.error_message
                )
            
            return FallbackResponse(success=False, message="Browser recovery failed", data={}, 
                                  fallback_used="browser_recovery_failed", original_error=error_context.error_message)
            
        except Exception as e:
            return FallbackResponse(success=False, message=f"Browser recovery error: {e}", data={}, 
                                  fallback_used="browser_recovery_error", original_error=str(e))
    
    def _recover_database_connection(self, error_context: ErrorContext) -> FallbackResponse:
        """Specific recovery for database errors"""
        try:
            # Attempt to reconnect to database
            test_connection = self.db_manager.test_connection()
            
            if test_connection:
                return FallbackResponse(
                    success=True,
                    message="Database connection recovered",
                    data={'recovery_action': 'database_reconnect'},
                    fallback_used="database_recovery",
                    original_error=error_context.error_message
                )
            else:
                return FallbackResponse(success=False, message="Database recovery failed", data={}, 
                                      fallback_used="database_recovery_failed", original_error=error_context.error_message)
                
        except Exception as e:
            return FallbackResponse(success=False, message=f"Database recovery error: {e}", data={}, 
                                  fallback_used="database_recovery_error", original_error=str(e))
    
    def _recover_external_api(self, error_context: ErrorContext) -> FallbackResponse:
        """Specific recovery for external API errors"""
        try:
            # Use circuit breaker for external APIs
            service_key = f"{error_context.service_type.value}_{error_context.operation}"
            
            if service_key not in self.circuit_breakers:
                self.circuit_breakers[service_key] = CircuitBreaker()
            
            circuit_breaker = self.circuit_breakers[service_key]
            circuit_breaker.on_failure()
            
            return FallbackResponse(
                success=False,
                message=f"External API temporarily unavailable. Circuit breaker engaged.",
                data={'circuit_breaker_state': circuit_breaker.state},
                fallback_used="circuit_breaker",
                original_error=error_context.error_message
            )
            
        except Exception as e:
            return FallbackResponse(success=False, message=f"API recovery error: {e}", data={}, 
                                  fallback_used="api_recovery_error", original_error=str(e))
    
    def _get_fallback_response(self, error_context: ErrorContext) -> FallbackResponse:
        """Get appropriate fallback response"""
        fallback_handler = self.fallback_responses.get(error_context.service_type)
        
        if fallback_handler:
            return fallback_handler(error_context)
        else:
            return self._generic_fallback(error_context)
    
    def _voice_processing_fallback(self, error_context: ErrorContext) -> FallbackResponse:
        """Fallback for voice processing errors"""
        return FallbackResponse(
            success=True,
            message="Voice processing is temporarily unavailable. You can type your message instead.",
            data={
                'fallback_mode': 'text_input',
                'suggestions': ['Try typing your request', 'Check microphone permissions']
            },
            fallback_used="voice_to_text_fallback",
            original_error=error_context.error_message
        )
    
    def _browser_automation_fallback(self, error_context: ErrorContext) -> FallbackResponse:
        """Fallback for browser automation errors"""
        return FallbackResponse(
            success=True,
            message="Automated ordering is temporarily unavailable. Here are direct links to order manually.",
            data={
                'fallback_mode': 'manual_links',
                'manual_links': {
                    'zomato': 'https://www.zomato.com',
                    'swiggy': 'https://www.swiggy.com',
                    'uber': 'https://m.uber.com',
                    'amazon': 'https://www.amazon.in'
                },
                'instructions': 'Click the links above to complete your order manually'
            },
            fallback_used="manual_links_fallback",
            original_error=error_context.error_message
        )
    
    def _commerce_service_fallback(self, error_context: ErrorContext) -> FallbackResponse:
        """Fallback for commerce service errors"""
        return FallbackResponse(
            success=True,
            message="Our smart ordering is temporarily down. I can still help you find what you need!",
            data={
                'fallback_mode': 'basic_search',
                'suggestions': [
                    'Search manually on your preferred app',
                    'Try again in a few minutes',
                    'Use voice command: "search everywhere" for raw search'
                ]
            },
            fallback_used="basic_search_fallback",
            original_error=error_context.error_message
        )
    
    def _blockchain_fallback(self, error_context: ErrorContext) -> FallbackResponse:
        """Fallback for blockchain errors"""
        return FallbackResponse(
            success=True,
            message="SETL rewards are temporarily unavailable, but your transaction will proceed normally. Rewards will be credited once the system recovers.",
            data={
                'fallback_mode': 'pending_rewards',
                'reward_status': 'will_be_credited_later',
                'message': 'Your transaction can continue without blockchain features'
            },
            fallback_used="pending_rewards_fallback",
            original_error=error_context.error_message
        )
    
    def _database_fallback(self, error_context: ErrorContext) -> FallbackResponse:
        """Fallback for database errors"""
        return FallbackResponse(
            success=False,
            message="Our system is temporarily unavailable. Please try again in a few moments.",
            data={
                'fallback_mode': 'system_maintenance',
                'estimated_recovery': '5-10 minutes',
                'support_contact': 'help@finvoice.ai'
            },
            fallback_used="system_maintenance_fallback",
            original_error=error_context.error_message,
            user_friendly=True
        )
    
    def _payment_fallback(self, error_context: ErrorContext) -> FallbackResponse:
        """Fallback for payment errors"""
        return FallbackResponse(
            success=True,
            message="Payment processing encountered an issue. You can complete payment directly on the platform.",
            data={
                'fallback_mode': 'direct_payment',
                'instructions': 'Complete payment on the platform and return to track your order',
                'support_available': True
            },
            fallback_used="direct_payment_fallback",
            original_error=error_context.error_message
        )
    
    def _generic_fallback(self, error_context: ErrorContext) -> FallbackResponse:
        """Generic fallback for unknown service types"""
        return FallbackResponse(
            success=False,
            message="We encountered an unexpected issue. Our team has been notified and is working on a fix.",
            data={
                'fallback_mode': 'generic_error',
                'error_id': f"ERR_{int(time.time())}",
                'support_contact': 'help@finvoice.ai'
            },
            fallback_used="generic_fallback",
            original_error=error_context.error_message,
            user_friendly=True
        )
    
    def retry_with_backoff(self, func: Callable, service_type: ServiceType, *args, **kwargs):
        """Retry function with exponential backoff"""
        retry_config = self.retry_configs.get(service_type, {'max_retries': 1, 'backoff': 1.0})
        max_retries = retry_config['max_retries']
        backoff_factor = retry_config['backoff']
        
        last_exception = None
        
        for attempt in range(max_retries + 1):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                last_exception = e
                
                if attempt < max_retries:
                    wait_time = backoff_factor ** attempt
                    logger.warning(f"Attempt {attempt + 1} failed, retrying in {wait_time}s: {e}")
                    time.sleep(wait_time)
                else:
                    logger.error(f"All {max_retries + 1} attempts failed for {func.__name__}")
        
        # If all retries failed, raise the last exception
        raise last_exception
    
    def get_error_statistics(self, hours: int = 24) -> Dict[str, Any]:
        """Get error statistics for monitoring"""
        try:
            since_time = datetime.now() - timedelta(hours=hours)
            error_stats = self.db_manager.get_error_statistics(since_time)
            
            return {
                'total_errors': error_stats.get('total', 0),
                'errors_by_service': error_stats.get('by_service', {}),
                'errors_by_severity': error_stats.get('by_severity', {}),
                'recovery_rate': error_stats.get('recovery_rate', 0),
                'most_common_errors': error_stats.get('common_errors', []),
                'time_period_hours': hours
            }
            
        except Exception as e:
            logger.error(f"Failed to get error statistics: {e}")
            return {
                'total_errors': 0,
                'error': str(e)
            }

# Global error handling service instance
error_service: Optional[ErrorHandlingService] = None

def get_error_service() -> ErrorHandlingService:
    """Get global error service instance"""
    global error_service
    if error_service is None:
        error_service = ErrorHandlingService()
    return error_service

# Decorator for automatic error handling
def handle_errors(service_type: ServiceType, operation: str = None):
    """Decorator to automatically handle errors in functions"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                error_service = get_error_service()
                
                # Extract user_id if available from args/kwargs
                user_id = kwargs.get('user_id') or (args[0] if args and isinstance(args[0], str) else None)
                
                return error_service.handle_error(
                    error=e,
                    service_type=service_type,
                    operation=operation or func.__name__,
                    user_id=user_id,
                    request_data={'args': str(args), 'kwargs': str(kwargs)}
                )
        return wrapper
    return decorator

# Async version of the decorator
def handle_errors_async(service_type: ServiceType, operation: str = None):
    """Async decorator to automatically handle errors in async functions"""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            try:
                return await func(*args, **kwargs)
            except Exception as e:
                error_service = get_error_service()
                
                # Extract user_id if available from args/kwargs
                user_id = kwargs.get('user_id') or (args[0] if args and isinstance(args[0], str) else None)
                
                return error_service.handle_error(
                    error=e,
                    service_type=service_type,
                    operation=operation or func.__name__,
                    user_id=user_id,
                    request_data={'args': str(args), 'kwargs': str(kwargs)}
                )
        return wrapper
    return decorator