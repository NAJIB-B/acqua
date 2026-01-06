from fastapi import APIRouter, Depends, Query, status, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from shared_logging import get_service_logger
logger = get_service_logger("auth-service")

from schemas.notification_schemas import SavePushSubscriptionRequest, SavePushSubscriptionResponse
from controllers.push_controller import PushController
from database import get_intaris_db
from dependencies import get_current_user

router = APIRouter(prefix="/auth/push", tags=["push notification"])


@router.post("/save-subscription", response_model=SavePushSubscriptionResponse, status_code=status.HTTP_201_CREATED)
async def save_push_subscription(
    push_subscription_data: SavePushSubscriptionRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_intaris_db)):
    """save push subscription"""
    
    try:
        save_subscription = await PushController.save_subscription(
            db,
            endpoint=push_subscription_data.endpoint,
            p256dh=push_subscription_data.p256dh,
            auth=push_subscription_data.auth,
            user_id=push_subscription_data.user_id)
        
        if not save_subscription:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to save subscription"
            )
        
        await db.commit()
        
        logger.info(f"subscription saved successfully")
        return save_subscription
                
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error saving subscription: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to save subscription due to an internal error"
        )
        

         
        