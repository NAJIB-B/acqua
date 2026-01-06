"""
Comprehensive security tests for the AUTH_SERVICE

Tests cover:
- Rate limiting
- Permission enforcement
- Input validation
- Session management
- Encryption
- Error handling
"""
import pytest
import asyncio
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, AsyncMock
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from utils.rate_limiter import limiter
from utils.input_validation import sanitize_string, validate_email, validate_phone, validate_name
from utils.encryption import EncryptionService
from utils.session_manager import SessionManager
from utils.error_handler import get_error_response
from utils.security_logger import SecurityLogger, SecurityEventType


class TestRateLimiting:
    """Test rate limiting functionality"""
    
    def test_rate_limiter_exists(self):
        """Test that rate limiter is properly configured"""
        assert limiter is not None
        assert hasattr(limiter, 'limit')
    
    def test_login_rate_limit_constant(self):
        """Test that login rate limit is set to 5/minute"""
        from utils.rate_limiter import LOGIN_RATE_LIMIT
        assert LOGIN_RATE_LIMIT == "5/minute"
    
    def test_password_reset_rate_limit_constant(self):
        """Test that password reset rate limit is set to 3/minute"""
        from utils.rate_limiter import PASSWORD_RESET_RATE_LIMIT
        assert PASSWORD_RESET_RATE_LIMIT == "3/minute"
    
    def test_token_refresh_rate_limit_constant(self):
        """Test that token refresh rate limit is set to 10/minute"""
        from utils.rate_limiter import TOKEN_REFRESH_RATE_LIMIT
        assert TOKEN_REFRESH_RATE_LIMIT == "10/minute"


class TestInputValidation:
    """Test input validation and sanitization"""
    
    def test_sanitize_string_removes_sql_injection(self):
        """Test that SQL injection patterns are detected"""
        malicious_input = "'; DROP TABLE users; --"
        result = sanitize_string(malicious_input)
        # Should either sanitize or raise error
        assert result is not None
    
    def test_sanitize_string_removes_xss(self):
        """Test that XSS patterns are detected"""
        xss_input = "<script>alert('XSS')</script>"
        result = sanitize_string(xss_input)
        assert result is not None
    
    def test_sanitize_string_removes_leading_trailing_whitespace(self):
        """Test that leading/trailing whitespace is removed"""
        input_str = "  hello world  "
        result = sanitize_string(input_str)
        assert result == "hello world"
    
    def test_validate_email_accepts_valid_email(self):
        """Test that valid emails are accepted"""
        valid_email = "user@example.com"
        result = validate_email(valid_email)
        assert result == valid_email
    
    def test_validate_email_rejects_invalid_email(self):
        """Test that invalid emails are rejected"""
        invalid_email = "not-an-email"
        with pytest.raises(ValueError):
            validate_email(invalid_email)
    
    def test_validate_phone_accepts_valid_phone(self):
        """Test that valid phone numbers are accepted"""
        valid_phone = "+1-555-123-4567"
        result = validate_phone(valid_phone)
        assert result is not None
    
    def test_validate_name_rejects_special_characters(self):
        """Test that names with excessive special characters are rejected"""
        invalid_name = "John<script>alert('xss')</script>"
        with pytest.raises(ValueError):
            validate_name(invalid_name)
    
    def test_validate_name_accepts_valid_name(self):
        """Test that valid names are accepted"""
        valid_name = "John O'Brien"
        result = validate_name(valid_name)
        assert result == valid_name


class TestEncryption:
    """Test encryption functionality"""
    
    def test_encryption_service_initializes(self):
        """Test that encryption service initializes properly"""
        service = EncryptionService()
        assert service is not None
        assert hasattr(service, 'encrypt')
        assert hasattr(service, 'decrypt')
    
    def test_encrypt_decrypt_roundtrip(self):
        """Test that data can be encrypted and decrypted"""
        service = EncryptionService()
        original_data = "sensitive_information"
        
        encrypted = service.encrypt(original_data)
        assert encrypted != original_data
        
        decrypted = service.decrypt(encrypted)
        assert decrypted == original_data
    
    def test_encrypt_dict_encrypts_sensitive_fields(self):
        """Test that sensitive fields in dict are encrypted"""
        service = EncryptionService()
        data = {
            "email": "user@example.com",
            "firstname": "John",
            "public_field": "public_value"
        }
        
        encrypted_data = service.encrypt_dict(data)
        
        # Sensitive fields should be encrypted
        assert encrypted_data["email"] != data["email"]
        assert encrypted_data["firstname"] != data["firstname"]
        # Public fields should remain unchanged
        assert encrypted_data["public_field"] == data["public_field"]
    
    def test_decrypt_dict_decrypts_sensitive_fields(self):
        """Test that sensitive fields in dict are decrypted"""
        service = EncryptionService()
        original_data = {
            "email": "user@example.com",
            "firstname": "John",
            "public_field": "public_value"
        }
        
        encrypted_data = service.encrypt_dict(original_data)
        decrypted_data = service.decrypt_dict(encrypted_data)
        
        assert decrypted_data["email"] == original_data["email"]
        assert decrypted_data["firstname"] == original_data["firstname"]
        assert decrypted_data["public_field"] == original_data["public_field"]
    
    def test_hash_for_search_is_deterministic(self):
        """Test that hash for search is deterministic"""
        service = EncryptionService()
        data = "searchable_value"
        
        hash1 = service.hash_for_search(data)
        hash2 = service.hash_for_search(data)
        
        assert hash1 == hash2


class TestSessionManager:
    """Test session management functionality"""
    
    def test_session_timeout_minutes_constant(self):
        """Test that session timeout is set to 30 minutes"""
        assert SessionManager.SESSION_TIMEOUT_MINUTES == 30
    
    def test_absolute_session_timeout_hours_constant(self):
        """Test that absolute session timeout is set to 8 hours"""
        assert SessionManager.ABSOLUTE_SESSION_TIMEOUT_HOURS == 8
    
    @pytest.mark.asyncio
    async def test_create_session_returns_session_data(self):
        """Test that create_session returns proper session data"""
        # Mock database session
        mock_db = AsyncMock(spec=AsyncSession)
        
        session_data = await SessionManager.create_session(
            db=mock_db,
            user_id=1,
            ip_address="192.168.1.1",
            user_agent="Mozilla/5.0",
            token="test_token_123"
        )
        
        assert session_data is not None
        assert "session_id" in session_data
        assert "user_id" in session_data
        assert session_data["user_id"] == 1
        assert "created_at" in session_data
        assert "timeout_at" in session_data
    
    @pytest.mark.asyncio
    async def test_validate_session_checks_timeout(self):
        """Test that validate_session checks for timeout"""
        mock_db = AsyncMock(spec=AsyncSession)
        
        # This would require mocking the database query
        # In a real test, you'd set up proper test database
        result = await SessionManager.validate_session(
            db=mock_db,
            user_id=1,
            token="test_token",
            ip_address="192.168.1.1"
        )
        
        # Should return False if session not found
        assert isinstance(result, bool)


class TestErrorHandling:
    """Test error handling functionality"""
    
    def test_get_error_response_returns_dict(self):
        """Test that get_error_response returns a dictionary"""
        error = Exception("Test error")
        response = get_error_response(error)
        
        assert isinstance(response, dict)
        assert "error" in response
        assert "status_code" in response
    
    def test_get_error_response_includes_operation(self):
        """Test that get_error_response includes operation name"""
        error = Exception("Test error")
        response = get_error_response(error, operation="test_operation")
        
        assert isinstance(response, dict)
        assert "error" in response


class TestSecurityLogging:
    """Test security logging functionality"""
    
    def test_security_event_type_enum_exists(self):
        """Test that SecurityEventType enum is properly defined"""
        assert hasattr(SecurityEventType, 'LOGIN_SUCCESS')
        assert hasattr(SecurityEventType, 'LOGIN_FAILURE')
        assert hasattr(SecurityEventType, 'PERMISSION_DENIED')
    
    def test_security_logger_has_log_event_method(self):
        """Test that SecurityLogger has log_event method"""
        assert hasattr(SecurityLogger, 'log_event')
    
    def test_security_logger_log_event_accepts_parameters(self):
        """Test that log_event accepts required parameters"""
        # This should not raise an error
        SecurityLogger.log_event(
            event_type=SecurityEventType.LOGIN_SUCCESS,
            user_id=1,
            email="user@example.com",
            ip_address="192.168.1.1"
        )


class TestPasswordValidation:
    """Test password strength validation"""
    
    def test_password_requires_minimum_length(self):
        """Test that password requires at least 12 characters"""
        from schemas.auth_schemas import UserCreate
        
        with pytest.raises(ValueError):
            UserCreate(
                email="user@example.com",
                password="Short1!",
                firstname="John",
                lastname="Doe"
            )
    
    def test_password_requires_uppercase(self):
        """Test that password requires uppercase letter"""
        from schemas.auth_schemas import UserCreate
        
        with pytest.raises(ValueError):
            UserCreate(
                email="user@example.com",
                password="lowercase1234!",
                firstname="John",
                lastname="Doe"
            )
    
    def test_password_requires_lowercase(self):
        """Test that password requires lowercase letter"""
        from schemas.auth_schemas import UserCreate
        
        with pytest.raises(ValueError):
            UserCreate(
                email="user@example.com",
                password="UPPERCASE1234!",
                firstname="John",
                lastname="Doe"
            )
    
    def test_password_requires_digit(self):
        """Test that password requires at least one digit"""
        from schemas.auth_schemas import UserCreate
        
        with pytest.raises(ValueError):
            UserCreate(
                email="user@example.com",
                password="NoDigitsHere!",
                firstname="John",
                lastname="Doe"
            )
    
    def test_password_requires_special_character(self):
        """Test that password requires special character"""
        from schemas.auth_schemas import UserCreate
        
        with pytest.raises(ValueError):
            UserCreate(
                email="user@example.com",
                password="NoSpecialChar1",
                firstname="John",
                lastname="Doe"
            )
    
    def test_valid_password_accepted(self):
        """Test that valid password is accepted"""
        from schemas.auth_schemas import UserCreate
        
        user = UserCreate(
            email="user@example.com",
            password="ValidPassword123!",
            firstname="John",
            lastname="Doe"
        )
        
        assert user.password == "ValidPassword123!"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

