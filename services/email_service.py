import asyncio
import aiosmtplib
from datetime import datetime, timezone
from typing import Optional, List
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from shared_logging import get_service_logger
logger = get_service_logger("auth-service")

from models.models import EmailQueue
from config import settings

class EmailService:
    """Service for email operations and queue management"""
    
    @staticmethod
    async def queue_email(
        db: AsyncSession,
        to_email: str,
        subject: str,
        body: str,
        from_email: Optional[str] = None,
        priority: int = 5,
        scheduled_at: Optional[datetime] = None,
        tenant_id: Optional[str] = None
    ) -> Optional[EmailQueue]:
        """Queue an email for sending"""
        try:
            email_queue = EmailQueue(
                to_email=to_email,
                from_email=from_email or settings.smtp_username,
                subject=subject,
                body=body,
                priority=priority,
                scheduled_at=scheduled_at or datetime.now(timezone.utc),
                tenant_id=tenant_id,
                status='PENDING'
            )
            
            db.add(email_queue)
            await db.commit()
            await db.refresh(email_queue)
            
            logger.info(f"Queued email {email_queue.id} to {to_email}")
            return email_queue
            
        except Exception as e:
            logger.error(f"Error queuing email: {e}")
            await db.rollback()
            return None
    
    @staticmethod
    async def get_pending_emails(db: AsyncSession, limit: int = 10) -> List[EmailQueue]:
        """Get pending emails to send"""
        try:
            query = select(EmailQueue).where(
                EmailQueue.status == 'PENDING',
                EmailQueue.scheduled_at <= datetime.now(timezone.utc),
                EmailQueue.attempts < EmailQueue.max_attempts
            ).order_by(EmailQueue.priority.asc(), EmailQueue.created_at.asc()).limit(limit)
            
            result = await db.execute(query)
            return list(result.scalars().all())
            
        except Exception as e:
            logger.error(f"Error getting pending emails: {e}")
            return []
    
    @staticmethod
    async def send_email(email_data: EmailQueue) -> bool:
        """Send a single email"""
        try:
            # Create message
            message = MIMEMultipart()
            message["From"] = email_data.from_email
            message["To"] = email_data.to_email
            message["Subject"] = email_data.subject
            
            # Add body
            message.attach(MIMEText(email_data.body, "html"))
            
            # Send email
            await aiosmtplib.send(
                message,
                hostname=settings.smtp_server,
                port=settings.smtp_port,
                start_tls=settings.smtp_use_tls,
                username=settings.smtp_username,
                password=settings.smtp_password,
            )
            
            logger.info(f"Email sent successfully to {email_data.to_email}")
            return True
            
        except Exception as e:
            logger.error(f"Error sending email to {email_data.to_email}: {e}")
            return False
    
    @staticmethod
    async def update_email_status(
        db: AsyncSession,
        email_id: int,
        status: str,
        error_message: Optional[str] = None
    ) -> bool:
        """Update email status"""
        try:
            update_data = {
                "status": status,
                "attempts": EmailQueue.attempts + 1
            }
            
            if status == 'SENT':
                update_data["sent_at"] = datetime.now(timezone.utc)
            elif error_message:
                update_data["error_message"] = error_message
            
            query = update(EmailQueue).where(EmailQueue.id == email_id).values(**update_data)
            await db.execute(query)
            await db.commit()
            
            return True
            
        except Exception as e:
            logger.error(f"Error updating email status: {e}")
            await db.rollback()
            return False
    
    @staticmethod
    async def process_email_queue(db: AsyncSession) -> int:
        """Process pending emails in queue"""
        try:
            pending_emails = await EmailService.get_pending_emails(db)
            sent_count = 0
            
            for email in pending_emails:
                success = await EmailService.send_email(email)
                
                if success:
                    await EmailService.update_email_status(db, email.id, 'SENT')
                    sent_count += 1
                else:
                    # Check if max attempts reached
                    if email.attempts + 1 >= email.max_attempts:
                        await EmailService.update_email_status(
                            db, email.id, 'FAILED', 
                            f"Max attempts ({email.max_attempts}) reached"
                        )
                    else:
                        await EmailService.update_email_status(
                            db, email.id, 'RETRY',
                            "Failed to send, will retry"
                        )
                
                # Small delay between emails
                await asyncio.sleep(0.1)
            
            if sent_count > 0:
                logger.info(f"Processed {sent_count} emails from queue")
            
            return sent_count
            
        except Exception as e:
            logger.error(f"Error processing email queue: {e}")
            return 0
    
    @staticmethod
    async def send_welcome_email(
        db: AsyncSession,
        user_email: str,
        user_name: str,
        tenant_name: str,
        tenant_id: str
    ) -> bool:
        """Send welcome email to new user"""
        try:
            subject = f"Welcome to {tenant_name} - Credtheon Platform"
            body = f"""
            <html>
            <body>
                <h2>Welcome to Credtheon Platform!</h2>
                <p>Dear {user_name},</p>
                <p>Your account has been successfully created for <strong>{tenant_name}</strong>.</p>
                <p>You can now log in to the platform using your email address.</p>
                <p>If you have any questions, please contact your administrator.</p>
                <br>
                <p>Best regards,<br>Credtheon Platform Team</p>
            </body>
            </html>
            """
            
            email_queued = await EmailService.queue_email(
                db=db,
                to_email=user_email,
                subject=subject,
                body=body,
                tenant_id=tenant_id,
                priority=3
            )
            
            return email_queued is not None
            
        except Exception as e:
            logger.error(f"Error sending welcome email: {e}")
            return False
    
    @staticmethod
    async def send_password_reset_email(
        db: AsyncSession,
        user_email: str,
        user_name: str,
        reset_token: str,
        tenant_id: str
    ) -> bool:
        """Send password reset email"""
        try:
            subject = "Password Reset - Credtheon Platform"
            reset_url = f"{settings.frontend_url}/reset-password?token={reset_token}"
            
            body = f"""
            <html>
            <body>
                <h2>Password Reset Request</h2>
                <p>Dear {user_name},</p>
                <p>You have requested to reset your password for the Credtheon Platform.</p>
                <p>Click the link below to reset your password:</p>
                <p><a href="{reset_url}">Reset Password</a></p>
                <p>This link will expire in 24 hours.</p>
                <p>If you did not request this reset, please ignore this email.</p>
                <br>
                <p>Best regards,<br>Credtheon Platform Team</p>
            </body>
            </html>
            """
            
            email_queued = await EmailService.queue_email(
                db=db,
                to_email=user_email,
                subject=subject,
                body=body,
                tenant_id=tenant_id,
                priority=1  # High priority
            )
            
            return email_queued is not None
            
        except Exception as e:
            logger.error(f"Error sending password reset email: {e}")
            return False
