from datetime import datetime, timezone
from typing import List, Optional, Dict, Any, Tuple
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException, status
from sqlalchemy import select, update, and_
from shared_logging import get_service_logger
logger = get_service_logger("auth-service")
from models.models import (
    Users,
    Password,
    UserRoles,
    Roles,
    RolePrivileges,
    Privilege,
    NotificationPreferences,
    Notifications,
)
from utils.security import get_password_hash, verify_password
import secrets
import string

class UserController:
    """Controller for user operations"""

    @staticmethod
    async def get_by_id(db: AsyncSession, user_id: int) -> Optional[Users]:
        """Get user by ID"""
        try:
            query = select(Users).where(Users.id == user_id)
            user = (await db.execute(query)).scalar_one_or_none()
            return user
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error getting user {user_id}: {e}")
            return None

    @staticmethod
    async def get_by_email(db: AsyncSession, email: str) -> Optional[Users]:
        """Get user by email and tenant"""
        try:

            query = select(Users).where(Users.email == email)
            result = await db.execute(query)
            user = result.scalar_one_or_none()

            return user
        
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error getting user by email {email}: {e}")
            return None

    @staticmethod
    async def get_tenant_users(db: AsyncSession, tenant_id: str) -> List[Users]:
        """Get all users of a tenant"""
        try:
            query = select(Users).where(Users.tenant_id == tenant_id)
            result = await db.execute(query)
            return result.scalars().all()
        except Exception as e:
            logger.error(f"Error getting users for tenant with id {tenant_id}")
            return []
        
        
    @staticmethod
    async def get_user_notifications(
        db: AsyncSession, 
        user_id: int,
        is_read: Optional[bool] = None,
        limit: int = 20,
        page: int = 1,) -> List[Notifications]:
        """Get user notifications"""
        

        skip = (page - 1) * limit

        query = select(Notifications).where(Notifications.user_id == user_id)
       
        
        if is_read is not None:
            query = query.where(Notifications.is_read == is_read)


        query = query.order_by(Notifications.created_at.desc())
        query = query.offset(skip).limit(limit)

        try:
            result = await db.execute(query)
            notifications = result.scalars().all()
             
            
            if not notifications:
                raise HTTPException(
					status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Notifications not found for user {user_id}"
				)
                
            return notifications
        
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"An error occurred while fetching notifications: {e}")
            return None
        
    @staticmethod
    async def read_notification(
		db: AsyncSession,
        notification_id: int,
        user_id: int
	) -> bool:
        """read a single notification"""
        
        try:
            query = select(Notifications).where(Notifications.id == notification_id, Notifications.user_id == user_id)
            notification = (await db.execute(query)).scalars().first()
            
            if not notification:
                raise HTTPException(
					status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Notification with id {notification_id} not found for user"
				)
                
            if notification.is_read:
                logger.info(f"Notification {notification_id} for user {user_id} already marked as read.")
                return True
            
            notification.is_read = True
            
            await db.flush()
            
            return True
            
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"An error occurred while reading notification: {e}")
            await db.rollback()
            return False
        
    @staticmethod
    async def read_multiple_notifications(
		db: AsyncSession,
        notification_ids: List[int],
        user_id: int
	) -> bool:
        """read a multiple notifications"""
        

        try:
            check_query = select(Notifications.id).where(Notifications.id.in_(notification_ids))
            
            check_query = check_query.where(Notifications.user_id == user_id)
            
            existing_ids = (await db.execute(check_query)).scalars().all()
            
            
            if len(existing_ids) != len(notification_ids):
                missing_ids = set(notification_ids) - set(existing_ids)
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"One or more notifications not found or do not belong to user: {list(missing_ids)}"
                )

            update_stmt = (
                update(Notifications)
                .where(Notifications.id.in_(notification_ids))
                .where(Notifications.is_read == False)
                .values(is_read=True))
            

            update_stmt = update_stmt.where(Notifications.user_id == user_id)

            await db.execute(update_stmt)
            await db.flush()

            logger.info(f"Marked notifications {notification_ids} as read for user {user_id}.")
            return True
        
        except HTTPException:
            raise   
        except Exception as e:
            logger.error(f"Error marking multiple notifications as read: {e}")
            await db.rollback()
            return False

            
            

    @staticmethod
    async def get_user_password(db: AsyncSession, user_id: int) -> Optional[str]:
        """Get user password hash"""
        try:
            query = select(Password.password).where(Password.userid == user_id)
            result = await db.execute(query)
            return result.scalar_one_or_none()
        except Exception as e:
            logger.error(f"Error getting password for user {user_id}: {e}")
            return None

    @staticmethod
    async def get_user_password_record(
        db: AsyncSession, user_id: int
    ) -> Optional[Password]:
        """Get user password record"""
        try:
            query = select(Password).where(Password.userid == user_id)
            password = (await db.execute(query)).scalars().first()
            return password
        except Exception as e:
            logger.error(f"Error getting password for user {user_id}: {e}")
            return None

    @staticmethod
    async def reset_user_password(
        db: AsyncSession, user_id: int, password: str
    ) -> bool:
        """update user password"""
        try:
            query = select(Password).where(Password.userid == user_id)
            user_password = (await db.execute(query)).scalars().first()

            if not user_password:
                logger.error(
                    f"Password record not found for user {user_id}. Cannot update password."
                )
                return False

            hashed_password = get_password_hash(password)
            user_password.password = hashed_password
            user_password.lastupdateddate = datetime.now(timezone.utc)

            await db.flush()

            logger.info(f"Password record updated for user {user_id}")
            return True
        except Exception as e:
            logger.error(f"Error updating password for user {user_id}: {e}")
            await db.rollback()
            return False

    @staticmethod
    async def update_user_password(
        db: AsyncSession, old_password: str, new_password: str, user_id: int
    ) -> bool:
        """Update user password and activate the user if they were inactive."""
        
        try:
            user = await UserController.get_by_id(db, user_id=user_id)
            if not user:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"No user found with  id: {user_id}"
                )
            password_record = await UserController.get_user_password_record(
                db, user_id=user_id
            )
            if not password_record:
                logger.error(
                    f"Password record not found for user {user_id}. Cannot update password."
                )
                return False
            valid_password = verify_password(old_password, password_record.password)

            if not valid_password:
                logger.error(
                    f"Old password is incorrect for user  {user_id}. Cannot update password."
                )
                return False

            new_hashed_password = get_password_hash(new_password)
            password_record.password = new_hashed_password
            password_record.lastupdateddate = datetime.now(timezone.utc)
            
            #update user status to active
            if not user.is_active_user:
                user.is_active_user = True

            await db.flush()

            logger.info(f"Password record updated for user {password_record.userid}")
            return True
        except Exception as e:
            logger.error(
                f"Error updating password for user {password_record.userid}: {e}"
            )
            await db.rollback()
            return False

    @staticmethod
    async def get_user_roles_and_permissions(
        db: AsyncSession, user_id: int
    ) -> Dict[str, List]:
        """Get user roles and permissions"""
        try:
            # Get user roles with explicit join condition
            roles_query = (
                select(Roles)
                .join(UserRoles, Roles.id == UserRoles.role_id)
                .where(UserRoles.user_id == user_id)
            )
            roles_result = await db.execute(roles_query)
            roles = list(roles_result.scalars().all())

            # Get permissions for these roles
            role_ids = [role.id for role in roles]
            if role_ids:
                perms_query = (
                    select(Privilege)
                    .join(RolePrivileges, Privilege.id == RolePrivileges.privilege_id)
                    .where(RolePrivileges.role_id.in_(role_ids))
                )
                perms_result = await db.execute(perms_query)
                permissions = list(perms_result.scalars().all())
            else:
                permissions = []

            return {
                "roles": [
                    {"id": r.id, "name": r.name, "description": r.description}
                    for r in roles
                ],
                "permissions": [
                    {"id": p.id, "name": p.name, "type": p.type} for p in permissions
                ],
            }
        except Exception as e:
            logger.error(f"Error getting roles and permissions for user {user_id}: {e}")
            return {"roles": [], "permissions": []}

    @staticmethod
    async def create_user(
        db: AsyncSession,
        email: str,
        tenant_id: str,
        password: Optional[str] = None,
        firstname: Optional[str] = None,
        lastname: Optional[str] = None,
        primaryphoneno: Optional[str] = None,
        created_by: Optional[str] = None,
        is_super_admin: bool = False,
        is_active_user: bool = False,
    ) -> Optional[Users]:
        """Create new user"""
        try:
            
            # Check if user already exists
            existing_user = await UserController.get_by_email(db, email)
                  

            if existing_user:
                raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User with this email already exists",
            )

            if password is None:
                password = ''.join(secrets.choice(string.ascii_letters + string.digits) for _ in range(12))
                logger.info(f"Generated password for user {email}: {password}")

            name = f"{firstname} {lastname}"

            # Create user
            new_user = Users(
                name=name,
                email=email,
                firstname=firstname,
                lastname=lastname,
                primaryphoneno=primaryphoneno,
                tenant_id=tenant_id,
                createdby=created_by,
                is_super_admin=is_super_admin,
                is_active_user=is_active_user,
                status=1,
            )
            if not new_user:
                logger.error(
                    f"Error creating user"
                )
                return None

            db.add(new_user)
            await db.flush()  # Get the user ID

            # Create password record
            password_hash = get_password_hash(password)
            new_password = Password(
                userid=new_user.id,
                password=password_hash,
                lastupdateddate=datetime.now(timezone.utc),
            )

            db.add(new_password)

            # TODO:send email to user with password

            # Create notification preference for user
            await UserController.create_notification_preference(db, user_id=new_user.id)

            logger.info(f"Created new user {new_user.id}")
            return new_user

        except HTTPException:
            raise

        except Exception as e:
            logger.error(f"Error creating user: {e}")
            await db.rollback()
            return None

    @staticmethod
    async def update_user(
        db: AsyncSession,
        user_id: int,
        update_data: Dict[str, Any],
        updated_by: Optional[str] = None,
    ) -> Optional[Users]:
        """Update user"""
        try:
            user = await UserController.get_by_id(db, user_id)
            if not user:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
                )

            # Update user fields
            for field, value in update_data.items():
                if (
                    hasattr(user, field)
                    and value is not None
                    and field
                    not in [
                        "id",
                        "created_at",
                    ]
                ):
                    setattr(user, field, value)

            user.updatedby = updated_by
            user.lastupdateddate = datetime.now(timezone.utc)

            await db.flush()
            await db.refresh(user)
            logger.info(f"Updated user {user_id}")
            return user

        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error updating user {user_id}: {e}")
            await db.rollback()
            return None

    @staticmethod
    async def update_last_login(db: AsyncSession, user_id: int) -> bool:
        """Update user last login date"""
        try:
            query = (
                update(Users)
                .where(Users.id == user_id)
                .values(lastlogindate=datetime.now(timezone.utc))
            )
            await db.execute(query)
            await db.commit()
            return True
        except Exception as e:
            logger.error(f"Error updating last login for user {user_id}: {e}")
            await db.rollback()
            return False

    @staticmethod
    async def create_notification_preference(
        db: AsyncSession,
        user_id: int,
    ) -> Optional[NotificationPreferences]:
        """Create notification preferenc"""

        try:
            notification_preference = NotificationPreferences(
                email=True,
                push=True,
                daily_deadline_remainder=True,
                weekly_summary_report=True,
                user_id=user_id,
            )

            db.add(notification_preference)

            logger.info(f"Created new notification preference for user {user_id}")
            return notification_preference

        except HTTPException:
            raise

        except Exception as e:
            logger.error(
                f"Error creating notification preference for user {user_id}: {e}"
            )
            await db.rollback()
            return None

    @staticmethod
    async def update_notification_preference(
        db: AsyncSession, user_id: int, preference_data: Dict[str, Any]
    ) -> Optional[NotificationPreferences]:
        """Update notification preferenc"""

        try:
            query = select(NotificationPreferences).where(
                NotificationPreferences.user_id == user_id
            )
            notification_preference = (await db.execute(query)).scalars().first()
            if not notification_preference:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Notification preference for user not found",
                )

            # Update  fields
            for field, value in preference_data.items():
                if (
                    hasattr(notification_preference, field)
                    and value is not None
                    and field
                    not in [
                        "id",
                        "createddate",
                        "user_id"
                    ]
                ):
                    setattr(notification_preference, field, value)

            await db.flush()
            await db.refresh(notification_preference)
            logger.info(f"Updated user {user_id} notification preference")
            return notification_preference
        except HTTPException:
            raise
        except Exception as e:
            logger.error(
                f"Error updating notification preference for user {user_id}: {e}"
            )
            await db.rollback()
            return None
        
    @staticmethod
    async def get_notification_preference(db: AsyncSession, user_id: int) -> Optional[NotificationPreferences]:
        """Get user notification preference"""
        
        try:
            
            query = select(NotificationPreferences).where(NotificationPreferences.user_id == user_id)
            notification_preference = (await db.execute(query)).scalars().first()
            
            if not notification_preference:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Notification preference for user not found",
                )
                
            return notification_preference
        except HTTPException:
            raise
        except Exception as e:
            logger.error(
                f"Error retrieving notification preference for user {user_id}: {e}"
            )
            return None
        
            
                

    @staticmethod
    async def assign_roles(
        db: AsyncSession, user_id: int, role_ids: List[int], tenant_id: str
    ) -> bool:
        """Assign roles to user"""
        try:
            # Remove existing roles
            await db.execute(select(UserRoles).where(UserRoles.user_id == user_id))

            # Add new roles
            for role_id in role_ids:
                user_role = UserRoles(
                    user_id=user_id, role_id=role_id, tenant_id=tenant_id
                )
                db.add(user_role)

            await db.commit()
            logger.info(f"Assigned roles {role_ids} to user {user_id}")
            return True
        except Exception as e:
            logger.error(f"Error assigning roles to user {user_id}: {e}")
            await db.rollback()
            return False

    @staticmethod
    async def assign_a_role(
        db: AsyncSession, user_id: int, role_id: int, tenant_id: str
    ) -> bool:
        """Assign roles to user"""
        try:
            # check if user already has role
            role = await db.execute(
                select(UserRoles).where(
                    and_(
                        UserRoles.user_id == user_id,
                        UserRoles.role_id == role_id,
                        UserRoles.tenant_id == tenant_id,
                    )
                )
            )
            existing_role_result = role.scalars().first()

            if existing_role_result:
                logger.info(f"user {user_id} already has role {role_id}")
                return True
            # Add new roles

            user_role = UserRoles(user_id=user_id, role_id=role_id, tenant_id=tenant_id)

            db.add(user_role)

            await db.flush()
            logger.info(f"Assigned role {role_id} to user {user_id}")
            return True
        except Exception as e:
            logger.error(f"Error assigning roles to user {user_id}: {e}")
            await db.rollback()
            return False

    @staticmethod
    async def update_profile_pic(
        db: AsyncSession,
        user_id: int,
        image_data: Optional[bytes],
        content_type: Optional[str],
    ) -> bool:
        """
        Updates a user's profile picture binary data and content type in the database.
        """
        try:
            user = await UserController.get_by_id(db, user_id=user_id)
            if not user:
                logger.warning(
                    f"User not found with ID {user_id} for profile picture update."
                )
                return False

            user.profile_picture_data = image_data
            user.profile_picture_content_type = content_type
            await db.flush()
            logger.info(
                f"User {user_id} profile picture data updated. Content-Type: {content_type}"
            )
            return True
        except Exception as e:
            logger.error(f"Error updating profile picture data for user {user_id}: {e}")
            await db.rollback()
            return False

    @staticmethod
    async def get_profile_picture_data(
        db: AsyncSession, user_id: int
    ) -> Optional[Tuple[bytes, str]]:
        """
        Retrieves a user's profile picture binary data and content type from the database.
        """
        try:
            user = await db.get(Users, user_id)
            if user and user.profile_picture_data and user.profile_picture_content_type:
                return user.profile_picture_data, user.profile_picture_content_type
            logger.info(f"No profile picture data found for user {user_id}.")
            return None
        except Exception as e:
            logger.error(f"Error getting profile picture data for user {user_id}: {e}")
            return None

    @staticmethod
    async def delete_profile_picture(db: AsyncSession, user_id: int) -> bool:
        """Deletes user profile picture"""

        try:

            user = await db.get(Users, user_id)
            if not user:
                logger.warning(
                    f"User not found with ID {user_id} for profile picture update."
                )
                return False

            user.profile_picture_content_type = None
            user.profile_picture_data = None

            await db.flush()

            return True

        except Exception as e:
            logger.error(f"Error deleting profile picture data for user {user_id}: {e}")
            return False
