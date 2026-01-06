from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional
from shared_logging import get_service_logger
logger = get_service_logger("auth-service")

from database import get_intaris_db
from dependencies import get_current_user
from controllers.privilege_controller import PrivilegeController
from schemas.auth_schemas import PrivilegeCreate, PrivilegeUpdate, PrivilegeResponse


router = APIRouter(prefix="/auth/privileges", tags=["privilege management"])


@router.post("", response_model=PrivilegeResponse)
async def create_privilege(
    privilege_data: PrivilegeCreate,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_intaris_db)
):
    """Create a new privilege (system admin only)"""
    try:
        required_privileges = ["MANAGE_USERS_AND_ROLES"]

        # Check if the user has AT LEAST ONE of the required privileges
        has_permission = any(privilege in current_user.get("permissions", []) for privilege in required_privileges)
        
        if not has_permission:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions to create privilege"
            )
        
        # Check if privilege already exists
        existing_privilege = await PrivilegeController.get_by_name(db, privilege_data.name)
        if existing_privilege:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Privilege with this name already exists"
            )
        
        # Create privilege
        new_privilege = await PrivilegeController.create_privilege(
            db=db,
            name=privilege_data.name,
            description=privilege_data.description,
            type=privilege_data.type,
            created_by=current_user["email"]
        )
        
        if not new_privilege:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to create privilege"
            )
        
        privilege_response = PrivilegeResponse(
            id=new_privilege.id,
            name=new_privilege.name,
            description=new_privilege.description,
            type=new_privilege.type,
            status=new_privilege.status,
            createddate=new_privilege.createddate,
            lastupdateddate=new_privilege.lastupdateddate
        )
        
        logger.info(f"Privilege created: {new_privilege.name} by {current_user['email']}")
        return privilege_response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating privilege: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create privilege"
        )

@router.get("", response_model=List[PrivilegeResponse])
async def get_privileges(
    privilege_type: Optional[str] = None,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_intaris_db)
):
    """Get all privileges, optionally filtered by type"""
    try:
        # Users can view privileges to understand what permissions exist
        privileges = await PrivilegeController.get_all(db, privilege_type)
        
        privilege_responses = []
        for privilege in privileges:
            privilege_response = PrivilegeResponse(
                id=privilege.id,
                name=privilege.name,
                description=privilege.description,
                type=privilege.type,
                status=privilege.status,
                createddate=privilege.createddate,
                lastupdateddate=privilege.lastupdateddate
            )
            privilege_responses.append(privilege_response)
        
        return privilege_responses
        
    except Exception as e:
        logger.error(f"Error getting privileges: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve privileges"
        )

@router.get("/{privilege_id}", response_model=PrivilegeResponse)
async def get_privilege(
    privilege_id: int,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_intaris_db)
):
    """Get privilege by ID"""
    try:
        privilege = await PrivilegeController.get_by_id(db, privilege_id)
        if not privilege:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Privilege not found"
            )
        
        privilege_response = PrivilegeResponse(
            id=privilege.id,
            name=privilege.name,
            description=privilege.description,
            type=privilege.type,
            status=privilege.status,
            createddate=privilege.createddate,
            lastupdateddate=privilege.lastupdateddate
        )
        
        return privilege_response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting privilege {privilege_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve privilege"
        )

@router.put("/{privilege_id}", response_model=PrivilegeResponse)
async def update_privilege(
    privilege_id: int,
    privilege_data: PrivilegeUpdate,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_intaris_db)
):
    """Update privilege information (system admin only)"""
    try:
        # Check permissions
        required_privileges = ["MANAGE_USERS_AND_ROLES"]

        # Check if the user has AT LEAST ONE of the required privileges
        has_permission = any(privilege in current_user.get("permissions", []) for privilege in required_privileges)
        
        if not has_permission:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions to update privilege"
            )
        
        # Check if privilege exists
        privilege = await PrivilegeController.get_by_id(db, privilege_id)
        if not privilege:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Privilege not found"
            )
        
        # Prepare update data
        update_data = privilege_data.model_dump(exclude_unset=True)
        
        success = await PrivilegeController.update_privilege(
            db=db,
            privilege_id=privilege_id,
            update_data=update_data,
            updated_by=current_user["email"]
        )
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to update privilege"
            )
        
        # Get updated privilege
        updated_privilege = await PrivilegeController.get_by_id(db, privilege_id)
        
        privilege_response = PrivilegeResponse(
            id=updated_privilege.id,
            name=updated_privilege.name,
            description=updated_privilege.description,
            type=updated_privilege.type,
            status=updated_privilege.status,
            createddate=updated_privilege.createddate,
            lastupdateddate=updated_privilege.lastupdateddate
        )
        
        logger.info(f"Privilege updated: {privilege_id} by {current_user['email']}")
        return privilege_response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating privilege {privilege_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update privilege"
        )

@router.delete("/{privilege_id}")
async def delete_privilege(
    privilege_id: int,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_intaris_db)
):
    """Delete (deactivate) privilege (system admin only)"""
    try:
        # Check permissions
        required_privileges = ["MANAGE_USERS_AND_ROLES"]

        # Check if the user has AT LEAST ONE of the required privileges
        has_permission = any(privilege in current_user.get("permissions", []) for privilege in required_privileges)
        
        if not has_permission:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions to delete privilege"
            )
        
        # Check if privilege exists
        privilege = await PrivilegeController.get_by_id(db, privilege_id)
        if not privilege:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Privilege not found"
            )
        
        success = await PrivilegeController.delete_privilege(db, privilege_id)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to delete privilege"
            )
        
        logger.info(f"Privilege deleted: {privilege_id} by {current_user['email']}")
        return {"message": "Privilege deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting privilege {privilege_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete privilege"
        )

@router.get("/types/list")
async def get_privilege_types(
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_intaris_db)
):
    """Get list of all privilege types"""
    try:
        privileges = await PrivilegeController.get_all(db)
        
        # Extract unique types
        types = list(set([p.type for p in privileges if p.type]))
        types.sort()
        
        return {"privilege_types": types}
        
    except Exception as e:
        logger.error(f"Error getting privilege types: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve privilege types"
        )

@router.post("/initialize-defaults")
async def initialize_default_privileges(
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_intaris_db)
):
    """Initialize default system privileges (system admin only)"""
    try:
        # Check permissions - only system admins can initialize defaults
        if "MANAGE_PRIVILEGES" not in current_user.get("permissions", []):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions to initialize default privileges"
            )
        
        created_privileges = await PrivilegeController.create_default_privileges(db)
        
        logger.info(f"Default privileges initialized by {current_user['email']}: {len(created_privileges)} privileges created")
        return {
            "message": f"Successfully initialized {len(created_privileges)} default privileges",
            "created_count": len(created_privileges)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error initializing default privileges: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to initialize default privileges"
        )
