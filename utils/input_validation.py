"""
Input validation and sanitization utilities
"""
import re
from typing import Any, Optional
from fastapi import HTTPException, status


def sanitize_string(value: str, max_length: int = 255, allow_special: bool = False) -> str:
    """
    Sanitize string input
    
    Args:
        value: String to sanitize
        max_length: Maximum allowed length
        allow_special: Whether to allow special characters
    
    Returns:
        Sanitized string
    
    Raises:
        HTTPException: If validation fails
    """
    if not isinstance(value, str):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Input must be a string"
        )
    
    # Remove leading/trailing whitespace
    value = value.strip()
    
    # Check length
    if len(value) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Input cannot be empty"
        )
    
    if len(value) > max_length:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Input exceeds maximum length of {max_length} characters"
        )
    
    # Check for null bytes
    if '\x00' in value:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Input contains invalid characters"
        )
    
    # Check for SQL injection patterns
    sql_patterns = [
        r"(\b(UNION|SELECT|INSERT|UPDATE|DELETE|DROP|CREATE|ALTER|EXEC|EXECUTE)\b)",
        r"(--|;|\/\*|\*\/|xp_|sp_)",
        r"('|\")\s*(OR|AND)\s*('|\")?",
    ]
    
    for pattern in sql_patterns:
        if re.search(pattern, value, re.IGNORECASE):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Input contains potentially malicious content"
            )
    
    # Check for XSS patterns
    xss_patterns = [
        r"<script[^>]*>.*?</script>",
        r"javascript:",
        r"on\w+\s*=",
        r"<iframe",
        r"<object",
        r"<embed",
    ]
    
    for pattern in xss_patterns:
        if re.search(pattern, value, re.IGNORECASE):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Input contains potentially malicious content"
            )
    
    return value


def validate_email(email: str) -> str:
    """
    Validate and sanitize email address
    
    Args:
        email: Email address to validate
    
    Returns:
        Validated email address
    
    Raises:
        HTTPException: If validation fails
    """
    email = sanitize_string(email, max_length=255)
    
    # Basic email validation
    email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    if not re.match(email_pattern, email):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid email address format"
        )
    
    return email.lower()


def validate_phone(phone: str) -> str:
    """
    Validate and sanitize phone number
    
    Args:
        phone: Phone number to validate
    
    Returns:
        Validated phone number
    
    Raises:
        HTTPException: If validation fails
    """
    phone = sanitize_string(phone, max_length=20)
    
    # Allow only digits, spaces, hyphens, parentheses, and plus sign
    if not re.match(r'^[\d\s\-()++]+$', phone):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid phone number format"
        )
    
    return phone


def validate_name(name: str, min_length: int = 2, max_length: int = 100) -> str:
    """
    Validate and sanitize name
    
    Args:
        name: Name to validate
        min_length: Minimum length
        max_length: Maximum length
    
    Returns:
        Validated name
    
    Raises:
        HTTPException: If validation fails
    """
    name = sanitize_string(name, max_length=max_length)
    
    if len(name) < min_length:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Name must be at least {min_length} characters long"
        )
    
    # Allow only letters, spaces, hyphens, and apostrophes
    if not re.match(r"^[a-zA-Z\s'-]+$", name):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Name contains invalid characters"
        )
    
    return name


def validate_integer(value: Any, min_value: Optional[int] = None, max_value: Optional[int] = None) -> int:
    """
    Validate integer input
    
    Args:
        value: Value to validate
        min_value: Minimum allowed value
        max_value: Maximum allowed value
    
    Returns:
        Validated integer
    
    Raises:
        HTTPException: If validation fails
    """
    try:
        int_value = int(value)
    except (ValueError, TypeError):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Input must be a valid integer"
        )
    
    if min_value is not None and int_value < min_value:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Value must be at least {min_value}"
        )
    
    if max_value is not None and int_value > max_value:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Value must be at most {max_value}"
        )
    
    return int_value

