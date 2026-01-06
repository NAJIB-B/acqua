import uvicorn
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.middleware.httpsredirect import HTTPSRedirectMiddleware
from slowapi import Limiter
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from shared_logging import logger, setup_service_logging, get_service_logger

from config import settings
from database import init_db, close_db
from utils.rate_limiter import rate_limit_exceeded_handler
from middleware.security_headers import SecurityHeadersMiddleware
from middleware.request_size_limit import RequestSizeLimitMiddleware
from routers import (
    auth_router,
    user_router,
    health_router,
    tenant_router,
    role_router,
    privilege_router,
    location_router,
    notification_router,
    push_router,
    payment_router,
)

# Setup service-specific logging
log_level = getattr(settings, 'log_level', 'INFO') if hasattr(settings, 'log_level') and settings.log_level and settings.log_level.strip() else "INFO"
setup_service_logging("auth-service", log_level)
logger = get_service_logger("auth-service")

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifespan events"""
    # Startup
    try:
        await init_db()
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.error(f"Error during startup: {e}")
        raise

    yield

    # Shutdown
    try:
        await close_db()
        logger.info("🔌 Database connections gracefully closed")
    except Exception as e:
        logger.error(f"Error during shutdown: {e}")

app = FastAPI(
    title="Credtheon Authentication Service",
    description="Authentication and authorization service for Credtheon platform",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/auth/docs",
    openapi_url="/auth/openapi.json"
)

# Add rate limiter
limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, rate_limit_exceeded_handler)

# Add request size limit middleware (must be added first)
app.add_middleware(RequestSizeLimitMiddleware)

# Add security headers middleware (must be added before CORS)
app.add_middleware(SecurityHeadersMiddleware)

# Add HTTPS redirect middleware (only in production)
if not settings.debug:
    app.add_middleware(HTTPSRedirectMiddleware)

# Add trusted host middleware
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["localhost", "127.0.0.1", "*.intaris.com"]  # Configure for your domain
)

# Add CORS middleware
# Parse CORS origins from comma-separated string
origins = []
if settings.cors_origins:
    origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()]
    logger.info(f"CORS origins configured: {origins}")
else:
    logger.warning("No CORS origins configured, using default localhost:10900")
    origins = ["http://localhost:10900"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=settings.cors_allow_credentials,
    allow_methods=[settings.cors_allow_methods] if settings.cors_allow_methods != "*" else ["*"],
    allow_headers=[settings.cors_allow_headers] if settings.cors_allow_headers != "*" else ["*"],
)

# Include routers
app.include_router(health_router.router)
app.include_router(auth_router.router)
app.include_router(user_router.router)
app.include_router(tenant_router.router)
app.include_router(role_router.router)
app.include_router(privilege_router.router)
app.include_router(location_router.router)
app.include_router(notification_router.router)
app.include_router(push_router.router)
app.include_router(payment_router.router)

print(f"the port {settings.auth_port}")
if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings.app_host,
        port=settings.auth_port,
        reload=settings.debug,
        log_level="info",
        ssl_keyfile=settings.ssl_key_file,
        ssl_certfile=settings.ssl_cert_file
    )
