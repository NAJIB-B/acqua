import json
from typing import List, Optional, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from shared_logging import get_service_logger
logger = get_service_logger("auth-service")
from pywebpush import webpush, WebPushException
from config import settings

from models.models import (
    PushSubscription
)


class PushController:
    """Controller for push notification operations"""

    @staticmethod
    async def save_subscription(
        db: AsyncSession, endpoint: str, p256dh: str, auth: str, user_id: int
    ) -> Optional[PushSubscription]:
        """save push notification details for user"""

        try:

            push_subscription = PushSubscription(
                endpoint=endpoint,
                p256dh=p256dh,
                auth=auth,
                user_id=user_id,
            )

            db.add(push_subscription)
            await db.flush()
            await db.refresh(push_subscription)

            logger.info(f"Saved push subscription with id: {push_subscription.id}")
            return push_subscription

        except Exception as e:
            logger.error(f"Error queuing notification: {e}")
            await db.rollback()
            return None

    @staticmethod
    async def send_push_notificaton(
        db: AsyncSession,
        title: str, message: str, link: str
    ):
        """Sends a push notification to a specific subscription."""

        try:
            
            query = select(PushSubscription).where(PushSubscription.user_id == 5)
            push_subscription = (await db.execute(query)).scalars().first()
            payload = json.dumps({"title": title, "body": message, "link": link})

            webpush(
                subscription_info={
                    "endpoint": push_subscription.endpoint,
                    "keys": {"p256dh": push_subscription.p256dh,
                             "auth": push_subscription.auth},
                },
                data=payload,
                vapid_private_key=settings.vapid_private_key,
            )

            print(
                f"Notification sent successfully to subscription ID"
            )

        except WebPushException as e:
            print(f"Web push error: {e}")
        except Exception as e:
            print(f"An unexpected error occurred: {e}")
