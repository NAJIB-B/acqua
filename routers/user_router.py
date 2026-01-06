from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status, UploadFile, Response
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from shared_logging import get_service_logger
logger = get_service_logger("auth-service")

from database import get_intaris_db
from dependencies import get_current_user
from controllers.user_controller import UserController
from controllers.audit_controller import AuditController
from controllers.role_controller import RoleController
from controllers.privilege_controller import PrivilegeController
from schemas.auth_schemas import UserCreate, UserResponse, UserUpdate, NotificationPreferenceResponse, NotificationPreferenceUpdate, NotificationResponse, ReadNotificatonRequest, ReadMultipleNotificationsRequest
from models.models import Users


router = APIRouter(prefix="/auth/users", tags=["user management"])



@router.get("/{tenant_id}", response_model=List[UserResponse])
async def get_users(
    tenant_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_intaris_db),
) -> List[UserResponse]:
    """
    Get all users for a specific tenant.
    Requires 'VIEW_USERS' permission.
    """

    if "MANAGE_USERS_AND_ROLES" not in current_user.get("permissions", []):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions to view users",
        )

    try:

        users = await UserController.get_tenant_users(db, tenant_id)

        user_response = []

        for user in users:
            # Get user with roles and permissions
            roles_perms = await UserController.get_user_roles_and_permissions(
                db, user.id
            )
            user_data = {
                "id": user.id,
                "email": user.email,  # Use original email
                "firstname": user.firstname,
                "lastname": user.lastname,
                "name": user.name,
                "is_active_user": user.is_active_user,
                "primaryphoneno": user.primaryphoneno,
                "tenant_id": user.tenant_id,
                "status": user.status,
                "created_at": user.created_at,
                "roles": roles_perms["roles"],
                "permissions": roles_perms["permissions"],
            }

            user_response.append(UserResponse(**user_data))

        return user_response

    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Error getting users for tenant '{tenant_id}': {e}", exc_info=True
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve users for the tenant",
        )


@router.get("/me/avatar")
async def get_profile_picture(
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_intaris_db),
):
    """
    Retrieves the authenticated user's profile picture
    """

    try:

        user_id = current_user["id"]
        logger.info(f"Attempting to retrieve profile picture data for user {user_id}")

        profile_data = await UserController.get_profile_picture_data(db, user_id)

        if not profile_data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Profile picture not found.",
            )

        image_bytes, content_type = profile_data

        return Response(content=image_bytes, media_type=content_type)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting user profile picture: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve users's profile picture",
        )


@router.put("/me/avatar")
async def update_profile_picture(
    file: UploadFile,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_intaris_db),
):
    """Update user's profile picture"""
    MAX_FILE_SIZE_MB = 5
    MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024

    try:

        content_type = file.content_type
        if not file.content_type or not file.content_type.startswith("image/"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Uploaded file must be an image (e.g., image/jpeg, image/png).",
            )

        image_data = await file.read()
        if len(image_data) > MAX_FILE_SIZE_BYTES:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"File size exceeds {MAX_FILE_SIZE_MB}MB limit.",
            )
        update_success = await UserController.update_profile_pic(
            db,
            current_user["id"],
            image_data=image_data,
            content_type=file.content_type,
        )
        if not update_success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to update profile picture due to an internal error.",
            )
        await db.commit()

        logger.info(
            f"Profile picture updated successfully for user {current_user['email']}"
        )

        return {"message": "Profile picture updated successfully."}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating user profile picture: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update profile picture due to an internal error.",
        )

@router.delete("/me/avatar", status_code=status.HTTP_204_NO_CONTENT)
async def delete_profile_picture(
	current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_intaris_db),
):
    """Delete user profile picture"""
    
    try:
    
        delete_success = await UserController.delete_profile_picture(db, user_id=current_user['id'])
    
        if not delete_success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to delete profile picture due to an internal error.",
            )
        await db.commit()
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting user profile picture: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete profile picture due to an internal error.",
        )
    
    
@router.get("/me/notification", response_model=List[NotificationResponse])
async def get_user_notifications(
    is_read: Optional[bool] = Query(None, description="Filter by read or un-read notifications"),
    limit: int = Query(10, ge=1, le=100, description="Number of items to return"),
    page: int = Query(1, ge=1, description="Page number for pagination"),
	current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_intaris_db),
):
    """Get user notifications"""
    
    try:
        notifications = await UserController.get_user_notifications(
            db, 
            user_id=current_user['id'], 
            is_read=is_read,
            limit=limit,
            page=page
            )
        
        if notifications is None:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to retrieve notifications due to an internal error.",
            )
            
        return notifications
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving user notification preference : {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve notifications due to an internal error.",
        )
        
@router.put("/me/notification")
async def read_notification(
	notification_data: ReadNotificatonRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_intaris_db),
):
    """"mark user notification as read"""
    
    try:   
        
        read_success =  await UserController.read_notification(
            db, 
            notification_data.notification_id,
            current_user['id'])
        
        if not read_success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to read notification due to an internal error.",
            )
            
        await db.commit()
        
        return {"message": "Notification read successfully"}
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error reading user notification : {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to read notification  due to an internal error.",
        )
        
@router.put("/me/notification/read-multiple", response_model=dict, status_code=status.HTTP_200_OK)
async def read_multiple_notifications_endpoint(
    notification_data: ReadMultipleNotificationsRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_intaris_db),
):
    """Mark multiple user notifications as read."""
    
    try:
        read_success = await UserController.read_multiple_notifications(
            db,
            notification_data.notification_ids,
            current_user['id']
        )
        
        if not read_success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to mark multiple notifications as read due to an internal error.",
            )
        
        await db.commit()
        
        return {"message": "Notifications marked as read successfully."}
    
    except Exception as e:
        if isinstance(e, HTTPException):
            raise e
        logger.error(f"Error marking multiple user notifications as read: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to mark multiple notifications as read due to an internal error.",
        )


@router.get("/me/notification-preferences", response_model=NotificationPreferenceResponse)
async def get_notification_preference(
	current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_intaris_db),
):
    """Get user notification preference"""
    
    try:
        
        notification_preference = await UserController.get_notification_preference(db, user_id=current_user['id'])
        
        if not notification_preference:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to retrieve notification preference due to an internal error.",
            )
            
        return notification_preference
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving user notification preference : {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve notification preference  due to an internal error.",
        )
    
    
    
@router.put("/me/notification-preferences", response_model=NotificationPreferenceResponse)
async def update_notification_preference(
	preference_data: NotificationPreferenceUpdate,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_intaris_db),
):
    """"Update user notification preference"""
    
    try:
        
        update_data = preference_data.model_dump()
        
        notification_preference = await UserController.update_notification_preference(db, user_id=current_user['id'], preference_data=update_data)
        
        if not notification_preference:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to update notification preference due to an internal error.",
            )
            
        await db.commit()
        
        return notification_preference
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating user notification preference : {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update notification preference  due to an internal error.",
        )
            
        
    
@router.put("", response_model=UserResponse)
async def update_user(
	user_data: UserUpdate,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_intaris_db),
): 
    """Update user"""
    
    try:
        
        update_data = user_data.model_dump()
        
        updated_user = await UserController.update_user(db, user_id=current_user['id'], update_data=update_data)
        
        if not updated_user:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error updating user due to internal server error"
            )
            
        await db.commit()
        
        logger.info(f"User updated successfully")
        return updated_user

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating user {current_user['id']}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update user",
        )
        
        
            

@router.post("", response_model=UserResponse)
async def create_user(
    user_data: UserCreate,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_intaris_db),
):
    """Create new user"""
    try:

        # Create user
        new_user = await UserController.create_user(
            db=db,
            email=user_data.email,
            password=user_data.password,
            tenant_id=user_data.tenant_id,
            firstname=user_data.firstname,
            lastname=user_data.lastname,
            primaryphoneno=user_data.primaryphoneno,
            created_by=str(current_user["id"]),
        )

        if not new_user:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to create user",
            )

        # Assign roles if provided
        if user_data.role_ids:
            await UserController.assign_roles(
                db, new_user.id, user_data.role_ids, user_data.tenant_id
            )

        # Log user creation
        await AuditController.log_action(
            db=db,
            user_id=current_user["id"],
            tenant_id=current_user["tenant_id"],
            action="CREATE_USER",
            resource="USER",
            resource_id=str(new_user.id),
            new_values={"email": user_data.email, "tenant_id": user_data.tenant_id},
        )

        # Get user with roles and permissions
        roles_perms = await UserController.get_user_roles_and_permissions(
            db, new_user.id
        )

        user_response_data = {
            "id": new_user.id,
            "email": user_data.email,  # Use original email
            "firstname": new_user.firstname,
            "lastname": new_user.lastname,
            "name": new_user.name,
            "is_active_user": new_user.is_active_user,
            "primaryphoneno": new_user.primaryphoneno,
            "tenant_id": new_user.tenant_id,
            "status": new_user.status,
            "created_at": new_user.created_at,
            "roles": roles_perms["roles"],
            "permissions": roles_perms["permissions"],
        }

        return UserResponse(**user_response_data)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating user: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create user",
        )
