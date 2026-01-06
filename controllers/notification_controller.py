from datetime import datetime
from typing import List, Optional, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from shared_logging import get_service_logger
logger = get_service_logger("auth-service")

from models.models import (
    NotificationQueue,
    NotificationStatus,
    NotificationType,
    Notifications,
)


class NotificationController:
    """Controller for notification operations"""

    @staticmethod
    async def create_notification(
        db: AsyncSession, notification: NotificationQueue
    ) -> bool:
        """Create in app notification"""

        try:
            new_notification = Notifications(
                user_id=notification.user_id,
                tenant_id=notification.tenant_id,
                title=notification.subject,
                message=notification.body,
                is_read=False,
            )
            link = notification.data.get("link")
            if link:
                new_notification.link = link

            db.add(new_notification)
            await db.commit()

            return True

        except Exception as e:
            logger.error(f"Error creating notification: {e}")
            await db.rollback()
            return False

    @staticmethod
    async def get_by_id(
        db: AsyncSession, notification_id: int
    ) -> Optional[NotificationQueue]:
        """Get tenant by ID"""
        try:
            query = select(NotificationQueue).where(
                NotificationQueue.id == notification_id
            )
            result = await db.execute(query)
            return result.scalar_one_or_none()
        except Exception as e:
            logger.error(f"Error getting notification {notification_id}: {e}")
            return None

    @staticmethod
    async def get_by_tenant_id(
        db: AsyncSession, tenant_id: str
    ) -> List[NotificationQueue]:
        """Get all users of a tenant"""
        try:
            query = select(NotificationQueue).where(
                NotificationQueue.tenant_id == tenant_id
            )
            result = await db.execute(query)
            return result.scalars().all()
        except Exception as e:
            logger.error(f"Error getting notification for tenant {tenant_id}: {e}")

    @staticmethod
    async def get_all_notifications(
        db: AsyncSession,
        status: Optional[NotificationStatus] = None,
        type: Optional[NotificationType] = None,
        limit: int = 10,
        page: int = 1,
    ) -> List[NotificationQueue]:
        """Get all notifications"""

        skip = (page - 1) * limit

        query = select(NotificationQueue).order_by(NotificationQueue.created_at.desc())

        if status:
            query = query.where(NotificationQueue.status == status)

        if type:
            query = query.where(NotificationQueue.notification_type == type)

        query = query.offset(skip).limit(limit)

        try:
            result = await db.execute(query)
            return result.scalars().all()
        except Exception as e:
            logger.error(f"An error occurred while fetching notifications: {e}")
            return []
