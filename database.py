from config import get_intaris_db_url
from sqlalchemy import MetaData, text
from sqlalchemy.ext.asyncio import (AsyncSession, async_sessionmaker,
                                    create_async_engine)
from sqlalchemy.ext.declarative import declarative_base
from shared_logging import get_service_logger
logger = get_service_logger("auth-service")
from models.models import Base


# Create engine
intaris_engine = create_async_engine(
    get_intaris_db_url(),
    echo=False,
    pool_pre_ping=True,
    pool_recycle=1800,
    pool_timeout=300,
    pool_size=10,
    max_overflow=20
)

# Create session factory
IntarisSessionLocal = async_sessionmaker(
    intaris_engine,
    class_=AsyncSession,
    expire_on_commit=False
)

async def get_intaris_db():
    """Dependency to get intaris database session"""
    async with IntarisSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()

async def init_db():
    """Initialize database tables"""
    async with intaris_engine.begin() as conn:
        # Create the schema first if it doesn't exist
        await conn.execute(text("CREATE SCHEMA IF NOT EXISTS intaris"))
        # Create tables for intaris database (only if they don't exist)
        await conn.run_sync(Base.metadata.create_all)



async def close_db():
    """Close database connections"""
    await intaris_engine.dispose()
