"""
Error handling utilities for secure error responses
"""
from fastapi import HTTPException, status
from fastapi.responses import JSONResponse
from fastapi.requests import Request
from shared_logging import get_service_logger
from config import settings
import traceback

logger = get_service_logger("auth-service")


def get_error_response(
    error: Exception,
    status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR,
    operation: str = "operation"
) -> dict:
    """
    Get a safe error response that doesn't leak sensitive information
    
    Args:
        error: The exception that occurred
        status_code: HTTP status code
        operation: Description of the operation that failed
    
    Returns:
        Dictionary with safe error message
    """
    # Log the full error details server-side
    logger.error(f"Error during {operation}: {str(error)}", exc_info=True)
    
    # Return generic message to client in production
    if not settings.debug:
        return {
            "error": "An error occurred processing your request",
            "status_code": status_code
        }
    
    # In debug mode, return more details
    return {
        "error": str(error),
        "status_code": status_code,
        "type": type(error).__name__,
        "traceback": traceback.format_exc()
    }


async def generic_exception_handler(request: Request, exc: Exception):
    """
    Generic exception handler that returns safe error messages
    """
    logger.error(f"Unhandled exception: {str(exc)}", exc_info=True)
    
    if not settings.debug:
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "error": "An error occurred processing your request",
                "status_code": status.HTTP_500_INTERNAL_SERVER_ERROR
            }
        )
    
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": str(exc),
            "type": type(exc).__name__,
            "traceback": traceback.format_exc()
        }
    )


def safe_database_error(error: Exception, operation: str = "database operation") -> dict:
    """
    Handle database errors safely
    """
    logger.error(f"Database error during {operation}: {str(error)}", exc_info=True)
    
    if not settings.debug:
        return {
            "error": "A database error occurred",
            "status_code": status.HTTP_500_INTERNAL_SERVER_ERROR
        }
    
    return {
        "error": str(error),
        "status_code": status.HTTP_500_INTERNAL_SERVER_ERROR
    }


def safe_validation_error(error: Exception, field: str = "input") -> dict:
    """
    Handle validation errors safely
    """
    logger.warning(f"Validation error for {field}: {str(error)}")
    
    if not settings.debug:
        return {
            "error": f"Invalid {field}",
            "status_code": status.HTTP_400_BAD_REQUEST
        }
    
    return {
        "error": str(error),
        "status_code": status.HTTP_400_BAD_REQUEST
    }

