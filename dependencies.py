from fastapi import Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from shared_logging import get_service_logger
logger = get_service_logger("auth-service")

from database import get_intaris_db
from controllers.user_controller import UserController
from controllers.role_controller import RoleController
from utils.security import extract_user_from_token
from utils.encryption import encryption_service

# Security
security = HTTPBearer()

# Dependency to get current user from token
async def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_intaris_db)
):
    """Get current authenticated user"""
    try:
        user_info = extract_user_from_token(credentials.credentials)
        user = await UserController.get_by_id(db, int(user_info["user_id"]))
        logger.info(f"user: {user}")

        if not user or user.status != 1:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found or inactive"
            )

        if hasattr(user, 'is_active_user') and not user.is_active_user:
            
            # Check the URL path the user is trying to access
            request_path = request.url.path
            logger.info(f"in user active block, request_path: {request_path}")
            
            # Allow access ONLY to the password update and logout endpoints.
            # This is a whitelist of allowed paths for inactive users.
            allowed_paths = ["/auth/update-password", "/auth/logout"]
            
            if request_path not in allowed_paths:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Account is not active. You must change your temporary password before proceeding."
                )        

        user_data = {
            "id": user.id,
            "email": user.email,
            "firstname": user.firstname,
            "lastname": user.lastname,
            "name": user.name,
            "tenant_id": user.tenant_id,
            "status": user.status
        }

        # Get user roles and permissions from database
        user_roles = await RoleController.get_user_roles(db, user.id, user.tenant_id)
        role_names = [role.name for role in user_roles]

        # Get all permissions from user's roles
        permissions = set()
        for role in user_roles:
            role_privileges = await RoleController.get_role_privileges(db, role.id, user.tenant_id)
            for privilege in role_privileges:
                permissions.add(privilege.name)

        return {
            **user_data,
            "roles": role_names,
            "permissions": list(permissions)
        }
    except HTTPException:
        # Preserve explicit HTTP errors raised above
        raise
    except Exception as e:
        logger.error(f"Error getting current user: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials"
        )

