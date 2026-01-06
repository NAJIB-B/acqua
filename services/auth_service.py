from typing import Optional, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException, status
from shared_logging import get_service_logger
logger = get_service_logger("auth-service")

from controllers.user_controller import UserController
from controllers.tenant_controller import TenantController
from controllers.audit_controller import AuditController
from utils.security import verify_password, create_access_token, create_refresh_token, verify_token
from utils.encryption import encryption_service
from config import settings

class AuthService:
    """Service for authentication operations"""
    
    @staticmethod
    async def authenticate_user(
        db: AsyncSession,
        email: str,
        password: str,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ) -> Dict[str, Any]:
        """Authenticate user and return tokens"""
        try:
            # Get user by email and tenant
            user = await UserController.get_by_email(db, email)
            if not user:
                logger.warning(f"Login attempt with invalid email: {email}")
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid credentials"
                )
            
            # Check if user is active
            if user.status != 1:
                logger.warning(f"Login attempt for inactive user: {user.id}")
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Account is inactive"
                )
            
            # Verify password
            stored_password = await UserController.get_user_password(db, user.id)
            if not stored_password or not verify_password(password, stored_password):
                logger.warning(f"Invalid password for user: {user.id}")
                # Log failed login attempt (non-blocking)
                try:
                    await AuditController.log_action(
                        db=db,
                        user_id=user.id,
                        tenant_id=user.tenant_id,
                        action="LOGIN_FAILED",
                        resource="AUTH",
                        ip_address=ip_address,
                        user_agent=user_agent
                    )
                except Exception as audit_error:
                    logger.warning(f"Failed to log audit action: {audit_error}")
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid credentials"
                )
            
            # Get user roles and permissions
            roles_perms = await UserController.get_user_roles_and_permissions(db, user.id)
            tenant = await TenantController.get_by_id(db, user.tenant_id)
            
            # Decrypt user data for response
            user_data = {
                "id": user.id,
                "email": email,  # Use original email
                "firstname": user.firstname,
                "lastname": user.lastname,
                "name": user.name,
                "is_active_user": user.is_active_user,
                "tenant_id": user.tenant_id,
                "tenant_name": tenant.name,
                "status": user.status,
                "lastlogindate": user.lastlogindate
            }
            # decrypted_user_data = encryption_service.decrypt_dict(user_data)
            
            # Create tokens
            token_data = {
                "sub": str(user.id),
                "email": email,
                "tenant_id": user.tenant_id,
                "roles": [role["name"] for role in roles_perms["roles"]],
                "permissions": [perm["name"] for perm in roles_perms["permissions"]]
            }
            
            access_token = create_access_token(token_data)
            refresh_token = create_refresh_token({"sub": str(user.id), "tenant_id": user.tenant_id})
            
            # Update last login
            await UserController.update_last_login(db, user.id)

            # Log successful login (non-blocking)
            try:
                await AuditController.log_action(
                    db=db,
                    user_id=user.id,
                    tenant_id=user.tenant_id,
                    action="LOGIN_SUCCESS",
                    resource="AUTH",
                    ip_address=ip_address,
                    user_agent=user_agent
                )
            except Exception as audit_error:
                logger.warning(f"Failed to log audit action: {audit_error}")

            logger.info(f"User {user.id} logged in successfully")
            
            return {
                "access_token": access_token,
                "refresh_token": refresh_token,
                "token_type": "bearer",
                "expires_in": settings.access_token_expire_minutes * 60,
                "user": {
                    **user_data,
                    "roles": roles_perms["roles"],
                    "permissions": roles_perms["permissions"]
                }
            }
            
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error during authentication: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Authentication failed"
            )

    
    @staticmethod
    async def refresh_access_token(
        db: AsyncSession,
        refresh_token: str
    ) -> Dict[str, Any]:
        """Refresh access token using refresh token"""
        try:
            # Verify refresh token
            payload = verify_token(refresh_token, "refresh")
            user_id = int(payload.get("sub"))
            tenant_id = payload.get("tenant_id")
            
            # Get user to ensure they still exist and are active
            user = await UserController.get_by_id(db, user_id)
            if not user or user.status != 1:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="User not found or inactive"
                )
            
            # Get user roles and permissions
            roles_perms = await UserController.get_user_roles_and_permissions(db, user.id)
            
            # Decrypt email for token
            # decrypted_email = encryption_service.decrypt(user.email)
            
            # Create new access token
            token_data = {
                "sub": str(user.id),
                "email": user.email,
                "tenant_id": tenant_id,
                "roles": [role["name"] for role in roles_perms["roles"]],
                "permissions": [perm["name"] for perm in roles_perms["permissions"]]
            }
            
            access_token = create_access_token(token_data)
            
            logger.info(f"Access token refreshed for user {user.id}")
            
            return {
                "access_token": access_token,
                "token_type": "bearer",
                "expires_in": settings.access_token_expire_minutes * 60
            }
            
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error refreshing token: {e}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Could not refresh token"
            )
    
    @staticmethod
    async def logout_user(
        db: AsyncSession,
        user_id: int,
        tenant_id: str,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ) -> bool:
        """Log user logout action"""
        try:
            await AuditController.log_action(
                db=db,
                user_id=user_id,
                tenant_id=tenant_id,
                action="LOGOUT",
                resource="AUTH",
                ip_address=ip_address,
                user_agent=user_agent
            )
            
            logger.info(f"User {user_id} logged out")
            return True
            
        except Exception as e:
            logger.error(f"Error during logout: {e}")
            return False
