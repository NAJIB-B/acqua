from datetime import datetime
from typing import List, Optional, Dict, Any
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from models.models import Users, UserRoles, Roles
from sqlalchemy import select, or_
from shared_logging import get_service_logger
logger = get_service_logger("auth-service")

from models.models import Tenants
from utils.encryption import encryption_service

class TenantController:
    """Controller for tenant operations"""
    
    @staticmethod
    async def get_by_id(db: AsyncSession, tenant_id: int) -> Optional[Tenants]:
        """Get tenant by ID"""
        try:
            query = select(Tenants).where(Tenants.id == tenant_id)
            result = await db.execute(query)
            return result.scalar_one_or_none()
        except Exception as e:
            logger.error(f"Error getting tenant {tenant_id}: {e}")
            return None
    @staticmethod
    async def get_tenant_tep_team(db: AsyncSession, tenant_id: str) -> List[Dict[str, Any]]:
        """Get TEP team members for a tenant"""
        try:
            # Define the role names to filter by
            target_roles = [
                "TEP Chair",
                "TEP Member",
                "Cost Analyst",
                "Legal Advisor",
                "Small Business Specialist"
            ]
            
            # Query to get distinct users who have any of the target roles in the tenant
            query = select(Users).distinct().join(
                UserRoles, Users.id == UserRoles.user_id
            ).join(
                Roles, UserRoles.role_id == Roles.id
            ).where(
                UserRoles.tenant_id == tenant_id,
                Roles.name.in_(target_roles)
            )
            
            result = await db.execute(query)
            users = result.scalars().all()
                # Get user IDs for role fetching
            user_ids = [user.id for user in users]
        
            if user_ids:
                # Query to get roles for these users in the tenant
                role_query = select(UserRoles.user_id, Roles.name).join(
                    Roles, UserRoles.role_id == Roles.id
                ).where(
                    UserRoles.user_id.in_(user_ids),
                    UserRoles.tenant_id == tenant_id,
                    Roles.name.in_(target_roles)
                )
                
                role_result = await db.execute(role_query)
                role_rows = role_result.all()
                
                # Map user_id to list of role names
                role_dict = {}
                for row in role_rows:
                    user_id, role_name = row
                    if user_id not in role_dict:
                        role_dict[user_id] = []
                    role_dict[user_id].append(role_name)
                
                # Convert users to dicts, adding roles
                return [
                    {
                        **{k: v for k, v in user.__dict__.items() if not k.startswith('_')},
                        'roles': role_dict.get(user.id, [])
                    }
                    for user in users
                ]
            else:
                return []
        except Exception as e:
            logger.error(f"Error getting TEP team for tenant {tenant_id}: {e}")
            return []
            


    @staticmethod
    async def get_by_tenant_id(db: AsyncSession, tenant_id: str) -> Optional[Tenants]:
        """Get tenant by ID (UUID)"""
        try:
            query = select(Tenants).where(Tenants.id == tenant_id)
            result = await db.execute(query)
            return result.scalar_one_or_none()
        except Exception as e:
            logger.error(f"Error getting tenant by ID {tenant_id}: {e}")
            return None
    
    @staticmethod
    async def get_all(db: AsyncSession, active_only: bool = True) -> List[Tenants]:
        """Get all tenants"""
        try:
            query = select(Tenants)
            # if active_only:
            #     query = query.where(Tenants.status == 1)
            
            result = await db.execute(query)
            return result.scalars().all()
        except Exception as e:
            logger.error(f"Error getting tenants: {e}")
            return []
    
    @staticmethod
    async def create_tenant(
        db: AsyncSession,
        tenant_data: Dict[str, Any],
    ) -> Optional[Tenants]:
        """Create new tenant"""
        try:
            import uuid
            new_tenant = Tenants(
                id=uuid.uuid4(),
                name=tenant_data["name"],
                email=tenant_data["email"],
                industry=tenant_data.get("industry"),
            )

            db.add(new_tenant)
            await db.flush()

            logger.info(f"Created new tenant {new_tenant.id}")
            return new_tenant
        except Exception as e:
            logger.error(f"Error creating tenant: {e}")
            await db.rollback()
            return None
    
    @staticmethod
    async def update_tenant(
        db: AsyncSession,
        tenant_id: str,
        update_data: Dict[str, Any],
    ) -> Optional[Tenants]:
        """Update tenant"""
        try:
            tenant = await TenantController.get_by_tenant_id(db, tenant_id)
            if not tenant:
                raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found"
            )
            
            for field, value in update_data.items():
                if hasattr(tenant, field) and value is not None and field not in ['id', 'created_at', 'updated_at']:
                    setattr(tenant, field, value)
            
            
            await db.flush()
            await db.refresh(tenant)
            logger.info(f"Updated tenant {tenant_id}")
            return tenant
        except Exception as e:
            logger.error(f"Error updating tenant {tenant_id}: {e}")
            await db.rollback()
            return None
    
    # @staticmethod
    # async def delete_tenant(db: AsyncSession, tenant_id: str) -> bool:
    #     """Delete tenant"""
    #     try:
    #         tenant = await TenantController.get_by_tenant_id(db, tenant_id)
    #         if not tenant:
    #             return False

    #         await db.delete(tenant)
    #         await db.commit()
    #         logger.info(f"Deleted tenant {tenant_id}")
    #         return True
    #     except Exception as e:
    #         logger.error(f"Error deleting tenant {tenant_id}: {e}")
    #         await db.rollback()
    #         return False

   