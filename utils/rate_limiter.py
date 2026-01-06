"""
Rate limiting utilities for security
"""
from slowapi import Limiter
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from fastapi import HTTPException, status
from shared_logging import get_service_logger

logger = get_service_logger("auth-service")

# Initialize rate limiter
limiter = Limiter(key_func=get_remote_address)

# Rate limit configurations
LOGIN_RATE_LIMIT = "5/minute"  # 5 login attempts per minute
PASSWORD_RESET_RATE_LIMIT = "3/minute"  # 3 password reset attempts per minute
TOKEN_REFRESH_RATE_LIMIT = "10/minute"  # 10 token refresh attempts per minute
API_GENERAL_RATE_LIMIT = "100/minute"  # 100 general API calls per minute


def rate_limit_exceeded_handler(request, exc: RateLimitExceeded):
    """Handle rate limit exceeded errors"""
    logger.warning(f"Rate limit exceeded for {request.client.host}: {exc.detail}")
    raise HTTPException(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        detail="Too many requests. Please try again later."
    )

