"""
Pytest configuration and fixtures for AUTH_SERVICE tests
"""
import pytest
import asyncio
import os
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from unittest.mock import AsyncMock, MagicMock

# Set test environment variables
os.environ["DEBUG"] = "true"
os.environ["DB_HOST"] = "localhost"
os.environ["DB_PORT"] = "5432"
os.environ["DB_NAME"] = "test_intaris"
os.environ["DB_USER"] = "postgres"
os.environ["DB_PASSWORD"] = "postgres"
os.environ["SECRET_KEY"] = "test-secret-key-for-testing-only"
os.environ["ENCRYPTION_KEY"] = "test-encryption-key-for-testing"
os.environ["ENCRYPTION_SALT"] = "test-salt-for-testing"


@pytest.fixture(scope="session")
def event_loop():
    """Create an event loop for async tests"""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
async def mock_db_session():
    """Create a mock database session"""
    mock_session = AsyncMock(spec=AsyncSession)
    mock_session.commit = AsyncMock()
    mock_session.rollback = AsyncMock()
    mock_session.close = AsyncMock()
    return mock_session


@pytest.fixture
def mock_request():
    """Create a mock FastAPI request"""
    mock_req = MagicMock()
    mock_req.client.host = "192.168.1.1"
    mock_req.headers.get = MagicMock(return_value="Mozilla/5.0")
    return mock_req


@pytest.fixture
def test_user_data():
    """Provide test user data"""
    return {
        "id": 1,
        "email": "test@example.com",
        "firstname": "Test",
        "lastname": "User",
        "tenant_id": "test-tenant",
        "is_active_user": True,
        "is_super_admin": False,
        "permissions": ["VIEW_DASHBOARD", "VIEW_USERS"]
    }


@pytest.fixture
def test_credentials():
    """Provide test credentials"""
    return {
        "email": "test@example.com",
        "password": "TestPassword123!"
    }


@pytest.fixture
def test_invalid_credentials():
    """Provide invalid test credentials"""
    return {
        "email": "invalid@example.com",
        "password": "WrongPassword123!"
    }


@pytest.fixture
def test_weak_password():
    """Provide weak password for testing"""
    return "weak"


@pytest.fixture
def test_strong_password():
    """Provide strong password for testing"""
    return "StrongPassword123!@#"


@pytest.fixture
def test_malicious_input():
    """Provide malicious input for testing"""
    return {
        "sql_injection": "'; DROP TABLE users; --",
        "xss": "<script>alert('XSS')</script>",
        "command_injection": "; rm -rf /",
        "path_traversal": "../../etc/passwd"
    }


@pytest.fixture
def test_valid_input():
    """Provide valid input for testing"""
    return {
        "email": "user@example.com",
        "name": "John Doe",
        "phone": "+1-555-123-4567",
        "address": "123 Main St, City, State 12345"
    }


# Markers for test categorization
def pytest_configure(config):
    """Register custom markers"""
    config.addinivalue_line(
        "markers", "security: mark test as a security test"
    )
    config.addinivalue_line(
        "markers", "rate_limit: mark test as a rate limiting test"
    )
    config.addinivalue_line(
        "markers", "encryption: mark test as an encryption test"
    )
    config.addinivalue_line(
        "markers", "validation: mark test as an input validation test"
    )
    config.addinivalue_line(
        "markers", "session: mark test as a session management test"
    )
    config.addinivalue_line(
        "markers", "logging: mark test as a security logging test"
    )

