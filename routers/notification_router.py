from typing import List, Optional
from fastapi import APIRouter, Depends, Query, status, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from shared_logging import get_service_logger
logger = get_service_logger("auth-service")

from models.models import NotificationStatus, NotificationType
from schemas.notification_schemas import NotificationQueueRequest, NotificationQueueResponse, ProposalReceivedRequest, ProposalProcessedRequest, SendTemplatedEmailRequest
from services.notification_service import NotificationService
from controllers.notification_controller import NotificationController
from database import get_intaris_db
from dependencies import get_current_user

router = APIRouter(prefix="/auth/notification", tags=["notification"])

@router.post("", response_model=NotificationQueueResponse)
async def queue_notification(data: NotificationQueueRequest, db: AsyncSession = Depends(get_intaris_db)):
    """Adds notification to notification queue"""
    
    try:
        
        queued_notification = await NotificationService.queue_notification(
			db=db,
            to_email=data.to_email,
            subject=data.subject,
            body=data.body,
            notification_type=data.notification_type,
            priority=data.priority,
            max_attempts=data.max_attempts,
            email_template_type=data.email_template_type,
            scheduled_at=data.scheduled_at,
            tenant_id=data.tenant_id,
            user_id=data.user_id,
            data=data.data
		)
        
        if not queued_notification:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to queue notification"
            )
            
        logger.info(f"notification queued: {queued_notification.id}")
        return queued_notification
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error queuing notification: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to queue notification due to an internal error"
        )

@router.get("", response_model=List[NotificationQueueResponse])
async def get_all_notifications(
    status: Optional[NotificationStatus] = Query(None, description="Filter by notification status"),
    type: Optional[NotificationType] = Query(None, description="Filter by notification type"),
    limit: int = Query(10, ge=1, le=100, description="Number of items to return"),
    page: int = Query(1, ge=1, description="Page number for pagination"),
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_intaris_db)):
    
    """
    Retrieves a list of notifications based on provided query parameters.
    
    - **status**: Filter by PENDING, SENT, FAILED, or RETRY.
    - **type**: Filter by EMAIL, SMS, or PUSH.
    - **limit**: The number of notifications per page (1-100).
    - **page**: The page number to retrieve.
    """
    
    try:
        notifications = await NotificationController.get_all_notifications(
			db,
            status=status,
            type=type,
            limit=limit,
            page=page
		)
        
        if not notifications:
            return []
        
        return notifications
    except Exception as e:
        logger.error(f"Failed to retrieve notifications")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve notifications: {str(e)}"
        )
        
@router.get("/{notification_id}", response_model=NotificationQueueResponse)
async def get_notification_by_id(notification_id: int, current_user: dict = Depends(get_current_user), db: AsyncSession = Depends(get_intaris_db)):
    """Get notification by id"""
    
    try:
        notification = await NotificationController.get_by_id(db, notification_id=notification_id)
        
        if not notification:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="notificataion not found"
            )
            
        return notification
    except Exception as e:
        logger.error(f"Failed to retrieve notification")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve notification: {str(e)}"
        )

@router.get("/tenant/{tenant_id}", response_model=List[NotificationQueueResponse])
async def get_notifications_for_tenant(tenant_id: str, current_user: dict = Depends(get_current_user), db: AsyncSession = Depends(get_intaris_db)):
    """Get notification by tenant id"""
    
    try:
        notification = await NotificationController.get_by_tenant_id(db, tenant_id=tenant_id)
        
        if not notification:
            return []
            
        return notification
    except Exception as e:
        logger.error(f"Failed to retrieve notifications")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve notifications: {str(e)}"
        )

@router.post("/email", response_model=NotificationQueueResponse)
async def send_templated_email(
    data: SendTemplatedEmailRequest,
    db: AsyncSession = Depends(get_intaris_db),
):
    """Queues a generic templated email using the provided template type and data."""

    queued_notification = await NotificationService.queue_notification(
        db=db,
        to_email=data.to_email,
        subject="",  # subject is provided by template method
        body="",     # body will be generated by template method
        notification_type=NotificationType.EMAIL,
        priority=5,
        max_attempts=3,
        email_template_type=data.email_template_type,
        scheduled_at=None,
        tenant_id=data.tenant_id,
        user_id=data.user_id,
        data=data.data,
    )

    if not queued_notification:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to queue templated email",
        )

    return queued_notification