"""
Session management utilities for secure session handling
"""
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete, and_
from shared_logging import get_service_logger
from config import settings

logger = get_service_logger("auth-service")


class SessionManager:
    """Manage user sessions with timeout and invalidation"""
    
    # Session timeout in minutes (default 30 minutes)
    SESSION_TIMEOUT_MINUTES = 30
    
    # Absolute session timeout in hours (default 8 hours)
    ABSOLUTE_SESSION_TIMEOUT_HOURS = 8
    
    @staticmethod
    async def create_session(
        db: AsyncSession,
        user_id: int,
        ip_address: str,
        user_agent: str,
        token: str
    ) -> Dict[str, Any]:
        """
        Create a new session record
        
        Args:
            db: Database session
            user_id: User ID
            ip_address: Client IP address
            user_agent: Client user agent
            token: Session token
        
        Returns:
            Session data
        """
        from models.models import UserSession
        
        now = datetime.utcnow()
        session_timeout = now + timedelta(minutes=SessionManager.SESSION_TIMEOUT_MINUTES)
        absolute_timeout = now + timedelta(hours=SessionManager.ABSOLUTE_SESSION_TIMEOUT_HOURS)
        
        session = UserSession(
            user_id=user_id,
            token=token,
            ip_address=ip_address,
            user_agent=user_agent,
            created_at=now,
            last_activity=now,
            session_timeout=session_timeout,
            absolute_timeout=absolute_timeout,
            is_active=True
        )
        
        db.add(session)
        await db.commit()
        
        logger.info(f"Session created for user {user_id} from {ip_address}")
        
        return {
            "session_id": session.id,
            "user_id": user_id,
            "created_at": now,
            "timeout_at": session_timeout
        }
    
    @staticmethod
    async def validate_session(
        db: AsyncSession,
        user_id: int,
        token: str,
        ip_address: str
    ) -> bool:
        """
        Validate if a session is still active
        
        Args:
            db: Database session
            user_id: User ID
            token: Session token
            ip_address: Client IP address
        
        Returns:
            True if session is valid, False otherwise
        """
        from models.models import UserSession
        
        try:
            stmt = select(UserSession).where(
                and_(
                    UserSession.user_id == user_id,
                    UserSession.token == token,
                    UserSession.is_active == True
                )
            )
            
            result = await db.execute(stmt)
            session = result.scalar_one_or_none()
            
            if not session:
                logger.warning(f"Session not found for user {user_id}")
                return False
            
            now = datetime.utcnow()
            
            # Check if session has timed out
            if now > session.session_timeout:
                logger.warning(f"Session timeout for user {user_id}")
                await SessionManager.invalidate_session(db, session.id)
                return False
            
            # Check if absolute timeout reached
            if now > session.absolute_timeout:
                logger.warning(f"Absolute session timeout for user {user_id}")
                await SessionManager.invalidate_session(db, session.id)
                return False
            
            # Check IP address (optional security check)
            if session.ip_address != ip_address:
                logger.warning(
                    f"IP address mismatch for user {user_id}: "
                    f"expected {session.ip_address}, got {ip_address}"
                )
                # Don't invalidate, just log warning
            
            # Update last activity
            session.last_activity = now
            await db.commit()
            
            return True
        
        except Exception as e:
            logger.error(f"Error validating session: {e}")
            return False
    
    @staticmethod
    async def invalidate_session(db: AsyncSession, session_id: int) -> None:
        """
        Invalidate a session
        
        Args:
            db: Database session
            session_id: Session ID to invalidate
        """
        from models.models import UserSession
        
        try:
            stmt = select(UserSession).where(UserSession.id == session_id)
            result = await db.execute(stmt)
            session = result.scalar_one_or_none()
            
            if session:
                session.is_active = False
                await db.commit()
                logger.info(f"Session {session_id} invalidated")
        
        except Exception as e:
            logger.error(f"Error invalidating session: {e}")
    
    @staticmethod
    async def invalidate_user_sessions(db: AsyncSession, user_id: int) -> None:
        """
        Invalidate all sessions for a user (logout all devices)
        
        Args:
            db: Database session
            user_id: User ID
        """
        from models.models import UserSession
        
        try:
            stmt = select(UserSession).where(
                and_(
                    UserSession.user_id == user_id,
                    UserSession.is_active == True
                )
            )
            
            result = await db.execute(stmt)
            sessions = result.scalars().all()
            
            for session in sessions:
                session.is_active = False
            
            await db.commit()
            logger.info(f"All sessions invalidated for user {user_id}")
        
        except Exception as e:
            logger.error(f"Error invalidating user sessions: {e}")
    
    @staticmethod
    async def cleanup_expired_sessions(db: AsyncSession) -> int:
        """
        Clean up expired sessions from database
        
        Args:
            db: Database session
        
        Returns:
            Number of sessions deleted
        """
        from models.models import UserSession
        
        try:
            now = datetime.utcnow()
            
            # Delete sessions that expired more than 7 days ago
            cutoff_date = now - timedelta(days=7)
            
            stmt = delete(UserSession).where(
                and_(
                    UserSession.is_active == False,
                    UserSession.session_timeout < cutoff_date
                )
            )
            
            result = await db.execute(stmt)
            await db.commit()
            
            deleted_count = result.rowcount
            logger.info(f"Cleaned up {deleted_count} expired sessions")
            
            return deleted_count
        
        except Exception as e:
            logger.error(f"Error cleaning up expired sessions: {e}")
            return 0

