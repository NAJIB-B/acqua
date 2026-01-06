import asyncio
from datetime import datetime, timezone
import json
from typing import Any, Dict, Optional, List
from fastapi import HTTPException, status
from fastapi_mail import ConnectionConfig, MessageSchema, MessageType, FastMail

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from shared_logging import get_service_logger
logger = get_service_logger("auth-service")
from pywebpush import webpush, WebPushException

from controllers.notification_controller import NotificationController
from models.models import (
    NotificationQueue,
    NotificationType,
    NotificationStatus,
    PushSubscription,
    EmailTemplateType,
)
from config import settings


class NotificationService:
    """Service for notification operations and queue management"""

    @staticmethod
    async def queue_notification(
        db: AsyncSession,
        subject: str,
        body: str,
        notification_type: NotificationType,
        tenant_id: str,
        user_id: str,
        priority: int = 5,
        max_attempts: int = 3,
        email_template_type: Optional[EmailTemplateType] =None,
        data: Optional[Dict[str, Any]] = None,
        scheduled_at: Optional[datetime] = None,
        to_email: Optional[str] = None
    ) -> Optional[NotificationQueue]:
        """Queue a notification for sending"""
        try:
            notification_queue = NotificationQueue(
                to_email=to_email,
                subject=subject,
                body=body,
                priority=priority,
                scheduled_at=scheduled_at or datetime.now(timezone.utc),
                status=NotificationStatus.PENDING,
                email_template_type=email_template_type,
                max_attempts=max_attempts,
                notification_type=notification_type,
                tenant_id=tenant_id,
                user_id=user_id,
                data=data
            )

            db.add(notification_queue)
            await db.commit()
            await db.refresh(notification_queue)

            logger.info(f"Queued notification {notification_queue.id}")
            return notification_queue

        except Exception as e:
            logger.error(f"Error queuing notification: {e}")
            await db.rollback()
            return None

    @staticmethod
    async def get_pending_notifications(
        db: AsyncSession, limit: int = 10
    ) -> List[NotificationQueue]:
        """Get pending notifications to send"""
        try:
            query = (
                select(NotificationQueue)
                .where(
                    NotificationQueue.status.in_(
                        [
                            NotificationStatus.PENDING,
                            NotificationStatus.RETRY,
                            NotificationStatus.EMAIL_RETRY,
                            NotificationStatus.PUSH_RETRY,
                        ]
                    ),
                    NotificationQueue.scheduled_at <= datetime.now(timezone.utc),
                    NotificationQueue.attempts < NotificationQueue.max_attempts,
                )
                .order_by(
                    NotificationQueue.priority.asc(), NotificationQueue.created_at.asc()
                )
                .limit(limit)
            )

            result = await db.execute(query)
            return list(result.scalars().all())

        except Exception as e:
            logger.error(f"Error getting pending notifications: {e}")
            return []

    @staticmethod
    async def send_push_notificaton(db: AsyncSession, notification: NotificationQueue):
        """Sends a push notification to a specific subscription."""

        try:

            query = select(PushSubscription).where(
                PushSubscription.user_id == notification.user_id
            )
            push_subscription = (await db.execute(query)).scalars().first()
            
            if not push_subscription:
                logger.warning(f"No push subscription found for user ID: {notification.user_id}")
                return False
            payload = json.dumps(
                {
                    "title": notification.subject,
                    "body": notification.body,
                    "link": notification.data.get("link"),
                }
            )

            webpush(
                subscription_info={
                    "endpoint": push_subscription.endpoint,
                    "keys": {
                        "p256dh": push_subscription.p256dh,
                        "auth": push_subscription.auth,
                    },
                },
                data=payload,
                vapid_private_key=settings.vapid_private_key,
                vapid_claims={"sub": "mailto:hanif.adedotun@adeptengr.com"},
            )

            logger.info(
                f"Notification sent successfully to subscription ID: {push_subscription.id}"
            )
           
            return True

        except WebPushException as e:
            print(f"Web push error: {e}")

        except Exception as e:
            logger.error(f"Error sending push notification: {e}")
            return False

    @staticmethod
    async def send_email(email_data: NotificationQueue) -> bool:
        """Send a single email"""
        try:

            if email_data.email_template_type == EmailTemplateType.WELCOME_EMAIL:
                message = await NotificationService.welcome_email_template(
                    email_data.to_email,
                    email_data.data.get("user_name"),
                    email_data.data.get("tenant_name"),
                )
            elif email_data.email_template_type == EmailTemplateType.RESET_PASSWORD:
                message = await NotificationService.password_reset_email_template(
                    email_data.to_email,
                    email_data.data.get("user_name"),
                    email_data.data.get("reset_token"),
                )
            elif email_data.email_template_type == EmailTemplateType.PROPOSAL_RECEIVED:
                message = await NotificationService.proposal_received_email_template(
                    email_data.to_email,
                    email_data.data.get("company_name"),
                    email_data.data.get("solicitation_id"),
                )
            elif email_data.email_template_type == EmailTemplateType.PROPOSAL_PROCESSED:
                message = await NotificationService.proposal_processed_email_template(
                    email_data.to_email,
                    email_data.data.get("company_name"),
                    email_data.data.get("solicitation_id"),
                    email_data.data.get("is_successful", False),
                )

            conf = ConnectionConfig(
                MAIL_USERNAME=settings.smtp_username,
                MAIL_PASSWORD=settings.smtp_password,
                MAIL_FROM=settings.smtp_username,
                MAIL_PORT=int(settings.smtp_port),
                MAIL_SERVER=settings.smtp_server,
                MAIL_SSL_TLS="false",
                MAIL_STARTTLS="false",
                USE_CREDENTIALS="true",
            )

            fm = FastMail(conf)

            # Send email
            await fm.send_message(message)

            logger.info(f"Email sent successfully to {email_data.to_email}")
            return True

        except Exception as e:
            logger.error(f"Error sending email to {email_data.to_email}: {e}")
            return False

    @staticmethod
    async def send_proposal_received_email(
        db: AsyncSession,
        to_email: str,
        tenant_id: str,
        user_id: int,
        company_name: str,
        solicitation_id: str,
    ) -> Optional[NotificationQueue]:
        """Queues a PROPOSAL_RECEIVED email and returns the queued notification"""

        subject = "Proposal Submission Received"
        body = f"Hello {company_name}, your proposal submission to solicitation ID {solicitation_id} has been received successfully"

        return await NotificationService.queue_notification(
            db=db,
            to_email=to_email,
            subject=subject,
            body=body,
            notification_type=NotificationType.EMAIL,
            priority=5,
            max_attempts=3,
            email_template_type=EmailTemplateType.PROPOSAL_RECEIVED,
            scheduled_at=None,
            tenant_id=tenant_id,
            user_id=user_id,
            data={
                "company_name": company_name,
                "solicitation_id": solicitation_id,
            },
        )

    @staticmethod
    async def send_proposal_processed_email(
        db: AsyncSession,
        to_email: str,
        tenant_id: str,
        user_id: int,
        company_name: str,
        solicitation_id: str,
        is_successful: bool,
    ) -> Optional[NotificationQueue]:
        """Queues a PROPOSAL_PROCESSED email and returns the queued notification"""

        subject = (
            "Proposal Processed Successfully"
            if is_successful
            else "Proposal Processing Failed"
        )
        body = (
            f"Hello {company_name}, your proposal submission to solicitation ID {solicitation_id} has been processed into the system successfully"
            if is_successful
            else f"Hello {company_name}, your proposal submission to solicitation ID {solicitation_id} could not be processed into the system"
        )

        return await NotificationService.queue_notification(
            db=db,
            to_email=to_email,
            subject=subject,
            body=body,
            notification_type=NotificationType.EMAIL,
            priority=5,
            max_attempts=3,
            email_template_type=EmailTemplateType.PROPOSAL_PROCESSED,
            scheduled_at=None,
            tenant_id=tenant_id,
            user_id=user_id,
            data={
                "company_name": company_name,
                "solicitation_id": solicitation_id,
                "is_successful": is_successful,
            },
        )

    @staticmethod
    async def update_notification_status(
        db: AsyncSession,
        notification_id: int,
        attempts: int,
        status: str,
        error_message: Optional[str] = None,
    ) -> bool:
        """Update notification status"""
        try:
            update_data = {"status": status, "attempts": attempts + 1, "sent_at": datetime.now(timezone.utc)}

            if status == "SENT":
                update_data["sent_at"] = datetime.now(timezone.utc)
            elif error_message:
                update_data["error_message"] = error_message

            query = (
                update(NotificationQueue)
                .where(NotificationQueue.id == notification_id)
                .values(**update_data)
            )
            await db.execute(query)
            await db.commit()

            return True

        except Exception as e:
            logger.error(f"Error updating notification status: {e}")
            await db.rollback()
            return False

    @staticmethod
    async def process_notification_queue(db: AsyncSession) -> int:
        """Process pending notifications in queue"""
        try:
            pending_notifications = await NotificationService.get_pending_notifications(
                db
            )
            sent_count = 0
            
            

            for notification in pending_notifications:
                
                email_success = False
                push_success = False

                if notification.notification_type == NotificationType.EMAIL:
                    email_success = await NotificationService.send_email(notification)
                    push_success = True

                elif notification.notification_type == NotificationType.PUSH:
                    push_success = await NotificationService.send_push_notificaton(db, notification)
                    email_success = True

                elif notification.notification_type == NotificationType.BOTH:
                    if notification.status in (NotificationStatus.PENDING, NotificationStatus.RETRY):
                        email_success = await NotificationService.send_email(notification)
                        push_success = await NotificationService.send_push_notificaton(db, notification)
                        
                    elif notification.status == NotificationStatus.EMAIL_RETRY:
                        email_success = await NotificationService.send_email(notification)
                        push_success = True
                        
                    elif notification.status == NotificationStatus.PUSH_RETRY:
                        push_success = await NotificationService.send_push_notificaton(db, notification)
                        email_success = True
                        
                final_status = ""
                error_message = ""
                notification_created = False

                if email_success and push_success:
                    final_status = NotificationStatus.SENT.value
                    notification_created = await NotificationController.create_notification(db, notification)
                    sent_count += 1
                    
                elif not email_success and not push_success:
                    if notification.attempts + 1 >= notification.max_attempts:
                        final_status = NotificationStatus.FAILED.value
                        error_message = "Max attempts reached."
                    else:
                        final_status = NotificationStatus.RETRY.value
                        error_message = "Failed to send, will retry."
                elif email_success and not push_success:
                    if notification.attempts + 1 >= notification.max_attempts:
                        if notification.notification_type == NotificationType.PUSH:
                            final_status = NotificationStatus.FAILED.value
                            error_message = "Max attempts reached."
                        else:                        
                            final_status = NotificationStatus.EMAIL_SENT.value
                            error_message = "Max attempts reached."
                    else:
                        final_status = NotificationStatus.PUSH_RETRY.value
                        error_message = "Failed to send, will retry."
                elif not email_success and push_success:
                    if notification.attempts + 1 >= notification.max_attempts:
                        if notification.notification_type == NotificationType.EMAIL:
                            final_status = NotificationStatus.FAILED.value
                            error_message = "Max attempts reached."
                        else:                           
                            final_status = NotificationStatus.PUSH_SENT.value
                            error_message = "Max attempts reached."
                    else:
                        final_status = NotificationStatus.EMAIL_RETRY.value
                        error_message = "Failed to send, will retry."
                        
                        
                await NotificationService.update_notification_status(
                    db, 
                    notification.id,
                    attempts=notification.attempts,
                    status=final_status,
                    error_message=error_message)
                

                # Small delay between emails
                await asyncio.sleep(0.1)

            if sent_count > 0:
                logger.info(f"Processed {sent_count} notifications from queue")

            return sent_count

        except Exception as e:
            logger.error(f"Error processing email queue: {e}")
            return 0

    @staticmethod
    async def welcome_email_template(
        user_email: str,
        user_name: str,
        tenant_name: str,
    ) -> MessageSchema:
        """Send welcome email to new user"""

        subject = f"Welcome to {tenant_name} - Credtheon Platform"
        body = f"""
            <html>
            <body>
                <h2>Welcome to Credtheon Platform!</h2>
                <p>Dear {user_name},</p>
                <p>Your account has been successfully created for <>{tenant_name}</</p>
                <p>You can now log in to the platform using your email address.</p>
                <p>If you have any questions, please contact your administrator.</p>
                <br>
                <p>Best regards,<br>Credtheon Platform Team</p>
            </body>
            </html>
            """

        message = MessageSchema(
            subject=subject,
            recipients=[user_email],
            html=body,
            subtype=MessageType.html,
        )

        return message

    @staticmethod
    async def password_reset_email_template(
        user_email: str,
        user_name: str,
        reset_token: str,
    ) -> MessageSchema:
        """Send password reset email"""

        subject = "Password Reset - Credtheon Platform"
        reset_url = f"{settings.frontend_url}/reset-password?token={reset_token}"


        body = f"""
            <html>
            <body>
                <h2>Password Reset Request</h2>
                <p>Dear {user_name},</p>
                <p>You have requested to reset your password for the Credtheon Platform.</p>
                <p>Click the link below to reset your password:</p>
                <a href="{reset_url}">Reset link</a>
                <p>This link will expire in 10 minutes.</p>
                <p>If you did not request this reset, please ignore this email.</p>
                <br>
                <p>Best regards,<br>Credtheon Platform Team</p>
            </body>
            </html>
            """

        message = MessageSchema(
            subject=subject,
            recipients=[user_email],
            body=body,
            subtype=MessageType.html,
        )

        return message

    @staticmethod
    async def proposal_received_email_template(
        user_email: str,
        company_name: str,
        solicitation_id: str,
    ) -> MessageSchema:
        """Send proposal received confirmation email"""

        subject = "Proposal Submission Received - Credtheon Platform"
        body = f"""
            <html>
            <body>
                <h2>Proposal Submission Received</h2>
                <p>Hello {company_name},</p>
                <p>Your proposal submission to solicitation ID {solicitation_id} has been received successfully.</p>
                <p>We will review your proposal and notify you of the outcome.</p>
                <br>
                <p>Best regards,<br>Credtheon Platform Team</p>
            </body>
            </html>
            """

        message = MessageSchema(
            subject=subject,
            recipients=[user_email],
            body=body,
            subtype=MessageType.html,
        )

        return message

    @staticmethod
    async def proposal_processed_email_template(
        user_email: str,
        company_name: str,
        solicitation_id: str,
        is_successful: bool,
    ) -> MessageSchema:
        """Send proposal processed notification email"""

        if is_successful:
            subject = "Proposal Successfully Processed - Credtheon Platform"
            body = f"""
                <html>
                <body>
                    <h2>Proposal Successfully Processed</h2>
                    <p>Hello {company_name},</p>
                    <p>Your proposal submission to solicitation ID {solicitation_id} has been processed into the system successfully.</p>
                    <br>
                    <p>Best regards,<br>Credtheon Platform Team</p>
                </body>
                </html>
                """
        else:
            subject = "Proposal Processing Failed - Credtheon Platform"
            body = f"""
                <html>
                <body>
                    <h2>Proposal Processing Failed</h2>
                    <p>Hello {company_name},</p>
                    <p>Your proposal submission to solicitation ID {solicitation_id} could not be processed into the system.</p>
                    <p>Please contact support for assistance or try submitting your proposal again.</p>
                    <br>
                    <p>Best regards,<br>Credtheon Platform Team</p>
                </body>
                </html>
                """

        message = MessageSchema(
            subject=subject,
            recipients=[user_email],
            body=body,
            subtype=MessageType.html,
        )

        return message
