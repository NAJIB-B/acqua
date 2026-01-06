from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Any, Dict, List

from controllers.privilege_controller import PrivilegeController
from controllers.role_controller import RoleController
from database import get_intaris_db
from dependencies import get_current_user
from controllers.tenant_controller import TenantController
from controllers.user_controller import UserController
from schemas.auth_schemas import TenantCreate, TenantUpdate, TenantResponse
from seed_data import DEFAULT_ROLES
from shared_logging import get_service_logger
logger = get_service_logger("auth-service")


router = APIRouter(prefix="/auth/tenants", tags=["tenant management"])



@router.post("", response_model=TenantResponse)
async def create_tenant(
    tenant_data: TenantCreate, db: AsyncSession = Depends(get_intaris_db)
):
    """Create a new tenant"""
    try:
        tenant_data_dict = {
            "name": tenant_data.name,
            "email": tenant_data.email,
            "industry": tenant_data.industry,
        }
        # Create tenant
        new_tenant = await TenantController.create_tenant(
            db=db,
            tenant_data=tenant_data_dict,
        )

        if not new_tenant:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to create tenant",
            )

        # Create admin user for the tenant
        new_admin_user = await UserController.create_user(
            db=db,
            email=tenant_data.admin_email,
            password=tenant_data.admin_password,
            tenant_id=str(new_tenant.id),
            firstname=tenant_data.admin_firstname,
            lastname=tenant_data.admin_lastname,
            is_super_admin=True,
            primaryphoneno=tenant_data.admin_phone,
            is_active_user=True,
            created_by="system",
        )

        if not new_admin_user:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to create admin user",
            )

        # Create default roles for tenant
        new_roles = await RoleController.create_roles_bulk(
            db=db,
            roles_to_create=DEFAULT_ROLES,
            tenant_id=str(new_tenant.id),
            created_by="system",
        )

        system_admin_role = next(
            (role for role in new_roles if role.name == "System Administrator"), None
        )

        if system_admin_role:
            logger.info(
                f"Returning System Administrator role with ID: {system_admin_role.id}"
            )
        else:
            logger.warning("System Administrator role not found after creation.")

        # Ensure default privileges exist before assigning them
        await PrivilegeController.create_default_privileges(db)

        # Assign Privileges to newly created roles
        privilages = await PrivilegeController.get_privileges_as_dict(db)

        await PrivilegeController.assign_privileges_to_roles(
            db=db, roles=new_roles, privileges=privilages
        )

        # Assign System Admin Role to the New Admin User
        await UserController.assign_a_role(
            db=db,
            user_id=new_admin_user.id,
            role_id=system_admin_role.id,
            tenant_id=str(new_tenant.id),
        )

        await db.commit()

        logger.info(f"Tenant created: {new_tenant.id} by system")
        return new_tenant

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating tenant: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create tenant",
        )


@router.get("", response_model=List[TenantResponse])
async def get_tenants(
    db: AsyncSession = Depends(get_intaris_db),
    current_user: dict = Depends(get_current_user),
):
    """Get all tenants"""
    try:
        tenants = await TenantController.get_all(db, active_only=True)
        if not tenants:
                raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to retrieve tenants due to an internal error.",
            )

        return tenants

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting tenants: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve tenants",
        )


@router.get("/{tenant_id}", response_model=TenantResponse)
async def get_tenant(
    tenant_id: str,
    db: AsyncSession = Depends(get_intaris_db),
    current_user: dict = Depends(get_current_user),
):
    """Get tenant by ID"""
    try:
        tenant = await TenantController.get_by_tenant_id(db, tenant_id)
        if not tenant:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found"
            )

        return tenant

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting tenant {tenant_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve tenant",
        )


@router.put("/{tenant_id}", response_model=TenantResponse)
async def update_tenant(
    tenant_id: str,
    tenant_data: TenantUpdate,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_intaris_db),
):
    """Update tenant information"""
    try:
        # Check permissions
        if str(current_user.get("tenant_id")) != tenant_id and "MANAGE_USERS_AND_ROLES" not in current_user.get("permissions", []):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions to update this tenant",
            )

        # Prepare update data
        update_data = tenant_data.model_dump(exclude_unset=True)

        updated_tenant = await TenantController.update_tenant(
            db=db,
            tenant_id=tenant_id,
            update_data=update_data,
        )

        if not updated_tenant:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error updating tenant due to internal server error"
            )
        await db.commit()
        logger.info(f"Tenant updated: {tenant_id} by {current_user['email']}")
        return updated_tenant

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating tenant {tenant_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update tenant",
        )


# @router.delete("/{tenant_id}")
# async def delete_tenant(
#     tenant_id: str,
#     current_user: dict = Depends(get_current_user),
#     db: AsyncSession = Depends(get_intaris_db),
# ):
#     """Delete (deactivate) tenant"""
#     try:
#         # Check permissions
#         if "DELETE_TENANT" not in current_user.get("permissions", []):
#             raise HTTPException(
#                 status_code=status.HTTP_403_FORBIDDEN,
#                 detail="Insufficient permissions to delete tenants",
#             )

#         success = await TenantController.delete_tenant(db, tenant_id)

#         if not success:
#             raise HTTPException(
#                 status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found"
#             )

#         logger.info(f"Tenant deleted: {tenant_id} by {current_user['email']}")
#         return {"message": "Tenant deleted successfully"}

#     except HTTPException:
#         raise
#     except Exception as e:
#         logger.error(f"Error deleting tenant {tenant_id}: {e}")
#         raise HTTPException(
#             status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
#             detail="Failed to delete tenant",
#         )
        
