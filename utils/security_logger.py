"""
Centralized security logging for audit trail
"""
import json
from datetime import datetime
from typing import Any, Dict, Optional
from shared_logging import get_service_logger
from enum import Enum

logger = get_service_logger("auth-service")


class SecurityEventType(str, Enum):
    """Types of security events to log"""
    LOGIN_SUCCESS = "LOGIN_SUCCESS"
    LOGIN_FAILURE = "LOGIN_FAILURE"
    LOGIN_ATTEMPT_RATE_LIMITED = "LOGIN_ATTEMPT_RATE_LIMITED"
    PASSWORD_RESET_REQUESTED = "PASSWORD_RESET_REQUESTED"
    PASSWORD_RESET_SUCCESS = "PASSWORD_RESET_SUCCESS"
    PASSWORD_RESET_FAILURE = "PASSWORD_RESET_FAILURE"
    PASSWORD_CHANGED = "PASSWORD_CHANGED"
    TOKEN_REFRESH = "TOKEN_REFRESH"
    TOKEN_REFRESH_FAILURE = "TOKEN_REFRESH_FAILURE"
    PERMISSION_DENIED = "PERMISSION_DENIED"
    UNAUTHORIZED_ACCESS = "UNAUTHORIZED_ACCESS"
    INVALID_INPUT = "INVALID_INPUT"
    SUSPICIOUS_ACTIVITY = "SUSPICIOUS_ACTIVITY"
    ACCOUNT_LOCKED = "ACCOUNT_LOCKED"
    ACCOUNT_UNLOCKED = "ACCOUNT_UNLOCKED"
    USER_CREATED = "USER_CREATED"
    USER_DELETED = "USER_DELETED"
    USER_UPDATED = "USER_UPDATED"
    ROLE_ASSIGNED = "ROLE_ASSIGNED"
    ROLE_REVOKED = "ROLE_REVOKED"
    PRIVILEGE_GRANTED = "PRIVILEGE_GRANTED"
    PRIVILEGE_REVOKED = "PRIVILEGE_REVOKED"
    CONFIGURATION_CHANGED = "CONFIGURATION_CHANGED"
    SECURITY_POLICY_VIOLATION = "SECURITY_POLICY_VIOLATION"


class SecurityLogger:
    """Centralized security event logger"""
    
    @staticmethod
    def log_event(
        event_type: SecurityEventType,
        user_id: Optional[int] = None,
        email: Optional[str] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        severity: str = "INFO"
    ) -> None:
        """
        Log a security event
        
        Args:
            event_type: Type of security event
            user_id: ID of the user involved
            email: Email of the user involved
            ip_address: IP address of the request
            user_agent: User agent string
            details: Additional details about the event
            severity: Log severity level (INFO, WARNING, ERROR, CRITICAL)
        """
        event_data = {
            "timestamp": datetime.utcnow().isoformat(),
            "event_type": event_type.value,
            "user_id": user_id,
            "email": email,
            "ip_address": ip_address,
            "user_agent": user_agent,
            "details": details or {}
        }
        
        # Log based on severity
        log_message = f"SECURITY_EVENT: {json.dumps(event_data)}"
        
        if severity == "CRITICAL":
            logger.critical(log_message)
        elif severity == "ERROR":
            logger.error(log_message)
        elif severity == "WARNING":
            logger.warning(log_message)
        else:
            logger.info(log_message)
    
    @staticmethod
    def log_login_success(
        user_id: int,
        email: str,
        ip_address: str,
        user_agent: str
    ) -> None:
        """Log successful login"""
        SecurityLogger.log_event(
            event_type=SecurityEventType.LOGIN_SUCCESS,
            user_id=user_id,
            email=email,
            ip_address=ip_address,
            user_agent=user_agent,
            severity="INFO"
        )
    
    @staticmethod
    def log_login_failure(
        email: str,
        ip_address: str,
        user_agent: str,
        reason: str
    ) -> None:
        """Log failed login attempt"""
        SecurityLogger.log_event(
            event_type=SecurityEventType.LOGIN_FAILURE,
            email=email,
            ip_address=ip_address,
            user_agent=user_agent,
            details={"reason": reason},
            severity="WARNING"
        )
    
    @staticmethod
    def log_permission_denied(
        user_id: int,
        email: str,
        ip_address: str,
        resource: str,
        action: str,
        required_permission: str
    ) -> None:
        """Log permission denied event"""
        SecurityLogger.log_event(
            event_type=SecurityEventType.PERMISSION_DENIED,
            user_id=user_id,
            email=email,
            ip_address=ip_address,
            details={
                "resource": resource,
                "action": action,
                "required_permission": required_permission
            },
            severity="WARNING"
        )
    
    @staticmethod
    def log_suspicious_activity(
        ip_address: str,
        activity_type: str,
        details: Dict[str, Any]
    ) -> None:
        """Log suspicious activity"""
        SecurityLogger.log_event(
            event_type=SecurityEventType.SUSPICIOUS_ACTIVITY,
            ip_address=ip_address,
            details={
                "activity_type": activity_type,
                **details
            },
            severity="CRITICAL"
        )
    
    @staticmethod
    def log_password_changed(
        user_id: int,
        email: str,
        ip_address: str
    ) -> None:
        """Log password change"""
        SecurityLogger.log_event(
            event_type=SecurityEventType.PASSWORD_CHANGED,
            user_id=user_id,
            email=email,
            ip_address=ip_address,
            severity="INFO"
        )
    
    @staticmethod
    def log_invalid_input(
        ip_address: str,
        field: str,
        reason: str
    ) -> None:
        """Log invalid input attempt"""
        SecurityLogger.log_event(
            event_type=SecurityEventType.INVALID_INPUT,
            ip_address=ip_address,
            details={
                "field": field,
                "reason": reason
            },
            severity="WARNING"
        )

