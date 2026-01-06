from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession
import secrets
import hashlib
from datetime import datetime, timezone, timedelta
import httpx

from database import get_intaris_db
from dependencies import extract_user_from_token
from dependencies import get_current_user
from services.auth_service import AuthService
from models.models import Users
from controllers.user_controller import UserController
from controllers.role_controller import RoleController
from config import settings
from schemas.auth_schemas import (
    LoginRequest,
    LoginResponse,
    RefreshTokenRequest,
    RefreshTokenResponse,
    ForgotPasswordRequest,
    UserResponse,
    NotificationQueueRequest,
    NotificationType,
    EmailTemplateType,
    ResetPasswordRequest,
    UpdatePasswordRequest,
)
from utils.rate_limiter import limiter, LOGIN_RATE_LIMIT, PASSWORD_RESET_RATE_LIMIT, TOKEN_REFRESH_RATE_LIMIT
from utils.error_handler import get_error_response, safe_database_error
from utils.security_logger import SecurityLogger, SecurityEventType
from shared_logging import get_service_logger
logger = get_service_logger("auth-service")

router = APIRouter(prefix="/auth", tags=["authentication"])


@router.get("/")
async def auth_root():
    """Get available authentication endpoints (no authentication required)"""
    return {
        "message": "Authentication Service",
        "available_endpoints": {
            "login": "POST /auth/login - Authenticate user",
            "refresh": "POST /auth/refresh - Refresh access token",
            "logout": "POST /auth/logout - Logout user (requires auth)",
            "verify_token": "GET /auth/verify-token/{token} - Verify token",
            "forgot_password": "POST /auth/forgot-password - Request password reset",
            "reset_password": "POST /auth/reset-password - Reset password with token",
            "update_password": "POST /auth/update-password - Update password (requires auth)",
            "me": "GET /auth/me - Get current user info (requires auth)"
        }
    }


@router.post("/login", response_model=LoginResponse)
@limiter.limit(LOGIN_RATE_LIMIT)
async def login(
    request: Request, login_data: LoginRequest, db: AsyncSession = Depends(get_intaris_db)
):
    """User login - Rate limited to 5 attempts per minute"""
    try:
        client_ip = request.client.host
        user_agent = request.headers.get("user-agent")

        result = await AuthService.authenticate_user(
            db=db,
            email=login_data.email,
            password=login_data.password,
            ip_address=client_ip,
            user_agent=user_agent,
        )

        # Log successful login
        SecurityLogger.log_login_success(
            user_id=result.get("user", {}).get("id"),
            email=login_data.email,
            ip_address=client_ip,
            user_agent=user_agent
        )

        return LoginResponse(**result)
    except HTTPException:
        # Log failed login attempt
        SecurityLogger.log_login_failure(
            email=login_data.email,
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent", ""),
            reason="Invalid credentials or user not found"
        )
        raise
    except Exception as e:
        SecurityLogger.log_login_failure(
            email=login_data.email,
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent", ""),
            reason=str(e)
        )
        error_response = get_error_response(e, status.HTTP_500_INTERNAL_SERVER_ERROR, "login")
        raise HTTPException(
            status_code=error_response["status_code"],
            detail=error_response["error"]
        )

@router.post("/refresh", response_model=RefreshTokenResponse)
@limiter.limit(TOKEN_REFRESH_RATE_LIMIT)
async def refresh_token(
    request: Request, refresh_data: RefreshTokenRequest, db: AsyncSession = Depends(get_intaris_db)
):
    """Refresh access token - Rate limited to 10 attempts per minute"""
    try:
        result = await AuthService.refresh_access_token(
            db=db, refresh_token=refresh_data.refresh_token
        )

        return RefreshTokenResponse(**result)
    except HTTPException:
        raise
    except Exception as e:
        error_response = get_error_response(e, status.HTTP_500_INTERNAL_SERVER_ERROR, "token refresh")
        raise HTTPException(
            status_code=error_response["status_code"],
            detail=error_response["error"]
        )


@router.post("/logout")
async def logout(
    request: Request,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_intaris_db),
):
    """User logout"""
    try:
        client_ip = request.client.host
        user_agent = request.headers.get("user-agent")

        await AuthService.logout_user(
            db=db,
            user_id=current_user["id"],
            tenant_id=current_user["tenant_id"],
            ip_address=client_ip,
            user_agent=user_agent,
        )

        return {"message": "Logged out successfully"}
    except Exception as e:
        logger.error(f"Logout error: {e}")
        raise HTTPException(status_code=500, detail="Logout failed")


@router.get("/verify-token/{token}")
async def verify_token(token: str, db: AsyncSession = Depends(get_intaris_db)):
    """Verify user token"""
    try:
        user_info = extract_user_from_token(token)
        user = await UserController.get_by_id(db, int(user_info["user_id"]))
        if not user or user.status != 1:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found or inactive",
            )

        user_data = {
            "id": user.id,
            "email": user.email,
            "firstname": user.firstname,
            "lastname": user.lastname,
            "name": user.name,
            "tenant_id": user.tenant_id,
            "status": user.status,
        }

        # Get user roles and permissions from database
        user_roles = await RoleController.get_user_roles(db, user.id, user.tenant_id)
        role_names = [role.name for role in user_roles]

        # Get all permissions from user's roles
        permissions = set()
        for role in user_roles:
            role_privileges = await RoleController.get_role_privileges(
                db, role.id, user.tenant_id
            )
            for privilege in role_privileges:
                permissions.add(privilege.name)

        return {**user_data, "roles": role_names, "permissions": list(permissions)}
    except Exception as e:
        logger.error(f"Error getting current user: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
        )


@router.post("/forgot-password")
@limiter.limit(PASSWORD_RESET_RATE_LIMIT)
async def forgot_password(
    request: Request, forgotPassword_data: ForgotPasswordRequest, db: AsyncSession = Depends(get_intaris_db)
):
    """Forgot password - Rate limited to 3 attempts per minute"""
    try:
        user = await UserController.get_by_email(db, forgotPassword_data.email)

        print("started")

        if not user:
            logger.info(
                f"Forgot password request for non-existent email: {forgotPassword_data.email}"
            )
            return {
                "message": "If an account with that email exists, a password reset link has been sent."
            }

        raw_token = secrets.token_hex(32)

        hashed_token = hashlib.sha256(raw_token.encode()).hexdigest()

        user.password_reset_token = hashed_token
        user.password_reset_expires = datetime.now(timezone.utc) + timedelta(minutes=10)

        await db.commit()
        await db.refresh(user)



        email_subject = "Credtheon Platform - Password Reset Request"
        email_body = "Password Reset Request made."

        data ={"user_name": user.name, "reset_token": raw_token}

        notification_payload = NotificationQueueRequest(
            subject=email_subject,
            body=email_body,
            notification_type=NotificationType.EMAIL,
            email_template_type=EmailTemplateType.RESET_PASSWORD,
            tenant_id=user.tenant_id,
            user_id=user.id,
            to_email=user.email,
            priority=1,
            data=data,
        )

        # Send the request to the Notification Service

        async with httpx.AsyncClient() as client:
            notification_service_url = (
                f"{settings.notification_service_base_url}/notification/"
            )
            response = await client.post(
                notification_service_url,
                json=notification_payload.model_dump(mode="json"),
            )
            response.raise_for_status()
            logger.info(
                f"Password reset email queued successfully for {user.email}. Notification ID: {response.json().get('id')}"
            )
    except httpx.HTTPStatusError as e:
        logger.error(
            f"Failed to queue password reset email via Notification Service for {user.email} - HTTP Error: {e.response.status_code} - {e.response.text}"
        )

    except httpx.RequestError as e:
        logger.error(
            f"Network error while queuing password reset email for {user.email}: {e}"
        )

    except Exception as e:
        logger.error(
            f"Unexpected error queuing password reset email for {user.email}: {e}"
        )

    return {
        "message": "If an account with that email exists, a password reset link has been sent."
    }


@router.post("/reset-password")
async def reset_password(
    resetPassword_data: ResetPasswordRequest, db: AsyncSession = Depends(get_intaris_db)
):
    """Reset user password"""
    try:
        hashed_token = hashlib.sha256(resetPassword_data.token.encode()).hexdigest()

        query = select(Users).where(
            and_(
                Users.password_reset_token == hashed_token,
                Users.password_reset_expires > datetime.now(timezone.utc),
            )
        )
        user = (await db.execute(query)).scalars().first()

        if not user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or expired token",
            )

        updated_password_success = await UserController.reset_user_password(
            db, user_id=user.id, password=resetPassword_data.password
        )

        if not updated_password_success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to update password due to an internal error.",
            )

        user.password_reset_expires = None
        user.password_reset_token = None

        await db.commit()

        logger.info(f"Password reset successfully for user {user.email}")

        return {"message": "Password has been reset successfully."}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error resetting password for user: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to reset password due to an internal error.",
        )


@router.post("/update-password")
async def update_password(
    updatePassword_data: UpdatePasswordRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_intaris_db),
):
    """Update user password"""

    try:

        updated_password_success = await UserController.update_user_password(
            db,
            old_password=updatePassword_data.old_password,
            new_password=updatePassword_data.new_password,
            user_id=current_user["id"],
        )
        if not updated_password_success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to update password due to an internal error.",
            )

        await db.commit()

        logger.info(f"Password updated successfully for user {current_user['id']}")

        return {"message": "Password has been updated successfully."}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating password for user: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to reset password due to an internal error.",
        )
        

@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_intaris_db),
):
    """Get current user information"""

    try:
        # Get full user data with roles and permissions
        user = await UserController.get_by_id(db, current_user["id"])
        if not user:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to get user due to an internal error",
            )

        # Get user roles and permissions as objects (not just names)
        roles_and_perms = await UserController.get_user_roles_and_permissions(
            db, user.id
        )
        if not roles_and_perms:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to get user roles and permissions due to an internal error",
            )

        user_data = {
            "id": user.id,
            "email": user.email,
            "firstname": user.firstname,
            "lastname": user.lastname,
            "name": user.name,
            "primaryphoneno": user.primaryphoneno,
            "tenant_id": user.tenant_id,
            "status": user.status,
            "created_at": user.created_at,
            "lastlogindate": user.lastlogindate,
            "roles": roles_and_perms.get("roles", []),
            "permissions": roles_and_perms.get("permissions", []),
            "is_active_user": user.is_active_user,
        }

        return UserResponse(**user_data)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting current user information: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get current user information due to an internal error.",
        )

