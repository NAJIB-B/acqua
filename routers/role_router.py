from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List
from shared_logging import get_service_logger
logger = get_service_logger("auth-service")

from database import get_intaris_db
from dependencies import get_current_user
from controllers.role_controller import RoleController
from controllers.privilege_controller import PrivilegeController
from schemas.auth_schemas import RoleCreate, RoleUpdate, RoleResponse, UserRoleAssignment, RolePrivilegeAssignment


router = APIRouter(prefix="/auth/roles", tags=["role management"])


@router.post("", response_model=RoleResponse)
async def create_role(
    role_data: RoleCreate,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_intaris_db)
):
    """Create a new role"""
    try:
        
        required_privileges = ["MANAGE_USERS_AND_ROLES"]

        # Check if the user has AT LEAST ONE of the required privileges
        has_permission = any(privilege in current_user.get("permissions", []) for privilege in required_privileges)
        
        if not has_permission:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions to create role"
            )


        
        # Check if role already exists in this tenant
        existing_role = await RoleController.get_by_name(db, role_data.name, current_user["tenant_id"])
        if existing_role:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Role with this name already exists in your tenant"
            )
        
        # Create role
        new_role = await RoleController.create_role(
            db=db,
            name=role_data.name,
            description=role_data.description,
            tenant_id=current_user["tenant_id"],
            created_by=current_user["email"]
        )
        
        if not new_role:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to create role"
            )
        
        # Assign privileges to role if provided
        if role_data.privilege_ids:
            for privilege_id in role_data.privilege_ids:
                await RoleController.assign_privilege_to_role(
                    db=db,
                    role_id=new_role.id,
                    privilege_id=privilege_id,
                    tenant_id=current_user["tenant_id"]
                )
        
        # Get role with privileges for response
        privileges = await RoleController.get_role_privileges(db, new_role.id, current_user["tenant_id"])
        privilege_list = [{"id": p.id, "name": p.name, "description": p.description} for p in privileges]
        
        role_response = RoleResponse(
            id=new_role.id,
            name=new_role.name,
            description=new_role.description,
            tenant_id=new_role.tenant_id,
            status=new_role.status,
            createddate=new_role.createddate,
            lastupdateddate=new_role.lastupdateddate,
            privileges=privilege_list
        )
        
        logger.info(f"Role created: {new_role.name} by {current_user['email']}")
        return role_response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating role: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create role"
        )

@router.get("", response_model=List[RoleResponse])
async def get_roles(
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_intaris_db)
):
    """Get all roles for current tenant"""
    try:

        roles = await RoleController.get_all_by_tenant(db, current_user["tenant_id"])
        
        # Get privileges for each role
        role_responses = []
        for role in roles:
            privileges = await RoleController.get_role_privileges(db, role.id, current_user["tenant_id"])
            privilege_list = [{"id": p.id, "name": p.name, "description": p.description} for p in privileges]
            
            role_response = RoleResponse(
                id=role.id,
                name=role.name,
                description=role.description,
                tenant_id=role.tenant_id,
                status=role.status,
                createddate=role.createddate,
                lastupdateddate=role.lastupdateddate,
                privileges=privilege_list
            )
            role_responses.append(role_response)
        
        return role_responses
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting roles: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve roles"
        )

@router.get("/{role_id}", response_model=RoleResponse)
async def get_role(
    role_id: int,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_intaris_db)
):
    """Get role by ID"""
    try:

        
        role = await RoleController.get_by_id(db, role_id)
        if not role or role.tenant_id != current_user["tenant_id"]:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Role not found"
            )
        
        # Get privileges for the role
        privileges = await RoleController.get_role_privileges(db, role.id, current_user["tenant_id"])
        privilege_list = [{"id": p.id, "name": p.name, "description": p.description} for p in privileges]
        
        role_response = RoleResponse(
            id=role.id,
            name=role.name,
            description=role.description,
            tenant_id=role.tenant_id,
            status=role.status,
            createddate=role.createddate,
            lastupdateddate=role.lastupdateddate,
            privileges=privilege_list
        )
        
        return role_response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting role {role_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve role"
        )

@router.put("/{role_id}", response_model=RoleResponse)
async def update_role(
    role_id: int,
    role_data: RoleUpdate,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_intaris_db)
):
    """Update role information"""
    try:
        
        required_privileges = ["MANAGE_USERS_AND_ROLES"]

        # Check if the user has AT LEAST ONE of the required privileges
        has_permission = any(privilege in current_user.get("permissions", []) for privilege in required_privileges)
        
        if not has_permission:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions to update role"
            )

        # Check if role exists and belongs to current tenant
        role = await RoleController.get_by_id(db, role_id)
        if not role or role.tenant_id != current_user["tenant_id"]:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Role not found"
            )
        
        # Prepare update data
        update_data = role_data.dict(exclude_unset=True)
        
        success = await RoleController.update_role(
            db=db,
            role_id=role_id,
            update_data=update_data,
            updated_by=current_user["email"]
        )
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to update role"
            )
        
        # Get updated role with privileges
        updated_role = await RoleController.get_by_id(db, role_id)
        privileges = await RoleController.get_role_privileges(db, role_id, current_user["tenant_id"])
        privilege_list = [{"id": p.id, "name": p.name, "description": p.description} for p in privileges]
        
        role_response = RoleResponse(
            id=updated_role.id,
            name=updated_role.name,
            description=updated_role.description,
            tenant_id=updated_role.tenant_id,
            status=updated_role.status,
            createddate=updated_role.createddate,
            lastupdateddate=updated_role.lastupdateddate,
            privileges=privilege_list
        )
        
        logger.info(f"Role updated: {role_id} by {current_user['email']}")
        return role_response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating role {role_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update role"
        )

@router.delete("/{role_id}")
async def delete_role(
    role_id: int,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_intaris_db)
):
    """Delete (deactivate) role"""
    try:
        
        required_privileges = ["MANAGE_USERS_AND_ROLES"]

        # Check if the user has AT LEAST ONE of the required privileges
        has_permission = any(privilege in current_user.get("permissions", []) for privilege in required_privileges)
        
        if not has_permission:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions to delete role"
            )

        
        # Check if role exists and belongs to current tenant
        role = await RoleController.get_by_id(db, role_id)
        if not role or role.tenant_id != current_user["tenant_id"]:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Role not found"
            )
        
        success = await RoleController.delete_role(db, role_id)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to delete role"
            )
        
        logger.info(f"Role deleted: {role_id} by {current_user['email']}")
        return {"message": "Role deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting role {role_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete role"
        )

@router.post("/{role_id}/privileges")
async def assign_privileges_to_role(
    role_id: int,
    assignment: RolePrivilegeAssignment,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_intaris_db)
):
    """Assign privileges to role"""
    try:
        required_privileges = ["MANAGE_USERS_AND_ROLES"]

        # Check if the user has AT LEAST ONE of the required privileges
        has_permission = any(privilege in current_user.get("permissions", []) for privilege in required_privileges)
        
        if not has_permission:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions to assign privileges to role"
            )
            
        # Check permissions
        if "ASSIGN_PRIVILEGES" not in current_user.get("permissions", []):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions to assign privileges"
            )
        
        # Check if role exists and belongs to current tenant
        role = await RoleController.get_by_id(db, role_id)
        if not role or role.tenant_id != current_user["tenant_id"]:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Role not found"
            )
        
        # Assign privileges
        for privilege_id in assignment.privilege_ids:
            await RoleController.assign_privilege_to_role(
                db=db,
                role_id=role_id,
                privilege_id=privilege_id,
                tenant_id=current_user["tenant_id"]
            )
        
        logger.info(f"Privileges assigned to role {role_id} by {current_user['email']}")
        return {"message": "Privileges assigned successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error assigning privileges to role {role_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to assign privileges"
        )
