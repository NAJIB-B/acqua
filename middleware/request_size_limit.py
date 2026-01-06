"""
Request size limit middleware to prevent large payload attacks
"""
from fastapi import Request, HTTPException, status
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response
from shared_logging import get_service_logger

logger = get_service_logger("auth-service")

# Maximum request size: 10 MB
MAX_REQUEST_SIZE = 10 * 1024 * 1024  # 10 MB

# Maximum JSON payload size: 5 MB
MAX_JSON_SIZE = 5 * 1024 * 1024  # 5 MB

# Maximum form data size: 5 MB
MAX_FORM_SIZE = 5 * 1024 * 1024  # 5 MB


class RequestSizeLimitMiddleware(BaseHTTPMiddleware):
    """
    Middleware to enforce request size limits
    Prevents large payload attacks and resource exhaustion
    """
    
    async def dispatch(self, request: Request, call_next) -> Response:
        # Get content length from headers
        content_length = request.headers.get("content-length")
        
        if content_length:
            try:
                content_length = int(content_length)
            except ValueError:
                logger.warning(f"Invalid content-length header: {content_length}")
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid content-length header"
                )
            
            # Check against maximum request size
            if content_length > MAX_REQUEST_SIZE:
                logger.warning(
                    f"Request size {content_length} exceeds maximum {MAX_REQUEST_SIZE} "
                    f"from {request.client.host}"
                )
                raise HTTPException(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    detail=f"Request size exceeds maximum allowed size of {MAX_REQUEST_SIZE // (1024*1024)} MB"
                )
            
            # Check specific content types
            content_type = request.headers.get("content-type", "")
            
            if "application/json" in content_type and content_length > MAX_JSON_SIZE:
                logger.warning(
                    f"JSON payload size {content_length} exceeds maximum {MAX_JSON_SIZE} "
                    f"from {request.client.host}"
                )
                raise HTTPException(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    detail=f"JSON payload exceeds maximum allowed size of {MAX_JSON_SIZE // (1024*1024)} MB"
                )
            
            if "multipart/form-data" in content_type and content_length > MAX_FORM_SIZE:
                logger.warning(
                    f"Form data size {content_length} exceeds maximum {MAX_FORM_SIZE} "
                    f"from {request.client.host}"
                )
                raise HTTPException(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    detail=f"Form data exceeds maximum allowed size of {MAX_FORM_SIZE // (1024*1024)} MB"
                )
        
        response = await call_next(request)
        return response

