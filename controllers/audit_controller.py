from datetime import datetime, timezone
from typing import Optional, Dict, Any, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
import json

from models.models import AuditLogs
from shared_logging import get_service_logger
logger = get_service_logger("auth-service")

class AuditController:
    """Controller for audit log operations"""
    
    @staticmethod
    async def log_action(
        db: AsyncSession,
        user_id: Optional[int],
        tenant_id: str,
        action: str,
        resource: str,
        resource_id: Optional[str] = None,
        old_values: Optional[Dict[str, Any]] = None,
        new_values: Optional[Dict[str, Any]] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ) -> Optional[AuditLogs]:
        """Log an audit action"""
        try:
            audit_log = AuditLogs(
                user_id=user_id,
                tenant_id=tenant_id,
                action=action,
                resource=resource,
                resource_id=resource_id,
                old_values=json.dumps(old_values) if old_values else None,
                new_values=json.dumps(new_values) if new_values else None,
                ip_address=ip_address,
                user_agent=user_agent,
                timestamp=datetime.now(timezone.utc)
            )
            
            db.add(audit_log)
            await db.commit()
            await db.refresh(audit_log)
            
            logger.info(f"Audit log created: {action} on {resource} by user {user_id}")
            return audit_log
            
        except Exception as e:
            logger.error(f"Error creating audit log: {e}")
            await db.rollback()
            return None
    
    @staticmethod
    async def get_audit_logs(
        db: AsyncSession,
        tenant_id: str,
        user_id: Optional[int] = None,
        resource: Optional[str] = None,
        action: Optional[str] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[AuditLogs]:
        """Get audit logs with filters"""
        try:
            query = select(AuditLogs).where(AuditLogs.tenant_id == tenant_id)
            
            if user_id:
                query = query.where(AuditLogs.user_id == user_id)
            if resource:
                query = query.where(AuditLogs.resource == resource)
            if action:
                query = query.where(AuditLogs.action == action)
            
            query = query.order_by(desc(AuditLogs.timestamp)).limit(limit).offset(offset)
            
            result = await db.execute(query)
            return list(result.scalars().all())
            
        except Exception as e:
            logger.error(f"Error getting audit logs: {e}")
            return []
    
    @staticmethod
    async def get_user_activity(
        db: AsyncSession,
        user_id: int,
        tenant_id: str,
        limit: int = 50
    ) -> List[AuditLogs]:
        """Get recent activity for a specific user"""
        try:
            query = select(AuditLogs).where(
                AuditLogs.user_id == user_id,
                AuditLogs.tenant_id == tenant_id
            ).order_by(desc(AuditLogs.timestamp)).limit(limit)
            
            result = await db.execute(query)
            return list(result.scalars().all())
            
        except Exception as e:
            logger.error(f"Error getting user activity for user {user_id}: {e}")
            return []
