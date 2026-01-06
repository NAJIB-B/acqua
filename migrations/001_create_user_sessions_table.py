"""
Migration: Create user_sessions table for session management

This migration creates the user_sessions table to track user sessions
with timeout and invalidation capabilities.
"""
import asyncio
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
import os
from datetime import datetime


async def upgrade():
    """Create the user_sessions table"""
    
    # Get database connection details from environment
    db_host = os.getenv("DB_HOST", "localhost")
    db_port = os.getenv("DB_PORT", "5432")
    db_name = os.getenv("DB_NAME", "postgres")
    db_user = os.getenv("DB_USER", "postgres")
    db_password = os.getenv("DB_PASSWORD", "")
    
    # Create async engine
    database_url = f"postgresql+asyncpg://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"
    engine = create_async_engine(database_url, echo=True)
    
    async with engine.begin() as conn:
        # Create user_sessions table
        await conn.execute(text("""
            CREATE TABLE IF NOT EXISTS intaris.user_sessions (
                id BIGINT PRIMARY KEY GENERATED ALWAYS AS IDENTITY,
                user_id BIGINT NOT NULL,
                token VARCHAR(512) NOT NULL UNIQUE,
                ip_address VARCHAR(45) NOT NULL,
                user_agent VARCHAR(500),
                created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
                last_activity TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
                session_timeout TIMESTAMP WITH TIME ZONE NOT NULL,
                absolute_timeout TIMESTAMP WITH TIME ZONE NOT NULL,
                is_active BOOLEAN DEFAULT TRUE,
                CONSTRAINT fk_user_sessions_user_id 
                    FOREIGN KEY (user_id) 
                    REFERENCES intaris.users(id) 
                    ON DELETE CASCADE
            )
        """))
        
        # Create indexes for performance
        await conn.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_user_sessions_user_id 
            ON intaris.user_sessions(user_id)
        """))
        
        await conn.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_user_sessions_token 
            ON intaris.user_sessions(token)
        """))
        
        await conn.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_user_sessions_is_active 
            ON intaris.user_sessions(is_active)
        """))
        
        await conn.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_user_sessions_session_timeout 
            ON intaris.user_sessions(session_timeout)
        """))
        
        print("✅ user_sessions table created successfully")
    
    await engine.dispose()


async def downgrade():
    """Drop the user_sessions table"""
    
    # Get database connection details from environment
    db_host = os.getenv("DB_HOST", "localhost")
    db_port = os.getenv("DB_PORT", "5432")
    db_name = os.getenv("DB_NAME", "postgres")
    db_user = os.getenv("DB_USER", "postgres")
    db_password = os.getenv("DB_PASSWORD", "")
    
    # Create async engine
    database_url = f"postgresql+asyncpg://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"
    engine = create_async_engine(database_url, echo=True)
    
    async with engine.begin() as conn:
        # Drop indexes
        await conn.execute(text("""
            DROP INDEX IF EXISTS intaris.idx_user_sessions_session_timeout
        """))
        
        await conn.execute(text("""
            DROP INDEX IF EXISTS intaris.idx_user_sessions_is_active
        """))
        
        await conn.execute(text("""
            DROP INDEX IF EXISTS intaris.idx_user_sessions_token
        """))
        
        await conn.execute(text("""
            DROP INDEX IF EXISTS intaris.idx_user_sessions_user_id
        """))
        
        # Drop table
        await conn.execute(text("""
            DROP TABLE IF EXISTS intaris.user_sessions CASCADE
        """))
        
        print("✅ user_sessions table dropped successfully")
    
    await engine.dispose()


async def main():
    """Run migration"""
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "downgrade":
        print("Running downgrade migration...")
        await downgrade()
    else:
        print("Running upgrade migration...")
        await upgrade()


if __name__ == "__main__":
    asyncio.run(main())

