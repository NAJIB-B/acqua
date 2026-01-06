from datetime import datetime, timezone
from typing import List, Optional, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, delete
from shared_logging import get_service_logger
logger = get_service_logger("auth-service")

from models.models import Roles, RolePrivileges, Privilege, UserRoles

class RoleController:
    """Controller for role operations"""
    
    @staticmethod
    async def get_by_id(db: AsyncSession, role_id: int) -> Optional[Roles]:
        """Get role by ID"""
        try:
            query = select(Roles).where(Roles.id == role_id)
            result = await db.execute(query)
            return result.scalar_one_or_none()
        except Exception as e:
            logger.error(f"Error getting role {role_id}: {e}")
            return None
    
    @staticmethod
    async def get_by_name(db: AsyncSession, name: str, tenant_id: str) -> Optional[Roles]:
        """Get role by name and tenant"""
        try:
            query = select(Roles).where(
                and_(Roles.name == name, Roles.tenant_id == tenant_id)
            )
            result = await db.execute(query)
            return result.scalar_one_or_none()
        except Exception as e:
            logger.error(f"Error getting role by name {name}: {e}")
            return None
    
    @staticmethod
    async def get_all_by_tenant(db: AsyncSession, tenant_id: str) -> List[Roles]:
        """Get all roles for a tenant"""
        try:
            query = select(Roles).where(Roles.tenant_id == tenant_id)
            result = await db.execute(query)
            return list(result.scalars().all())
        except Exception as e:
            logger.error(f"Error getting roles for tenant {tenant_id}: {e}")
            return []
    
    @staticmethod
    async def get_role_privileges(db: AsyncSession, role_id: int) -> List[Privilege]:
        """Get privileges for a role"""
        try:
            query = select(Privilege).join(
                RolePrivileges, Privilege.id == RolePrivileges.privilege_id
            ).where(RolePrivileges.role_id == role_id)
            result = await db.execute(query)
            return list(result.scalars().all())
        except Exception as e:
            logger.error(f"Error getting privileges for role {role_id}: {e}")
            return []
    
    @staticmethod
    async def create_role(
        db: AsyncSession,
        name: str,
        tenant_id: str,
        description: Optional[str] = None,
        created_by: Optional[str] = None
    ) -> Optional[Roles]:
        """Create new role"""
        try:
            new_role = Roles(
                name=name,
                description=description,
                tenant_id=tenant_id,
                createdby=created_by,
                createddate=datetime.now(timezone.utc),
                status=1
            )
            
            db.add(new_role)
            await db.commit()
            await db.refresh(new_role)
            
            logger.info(f"Created new role {new_role.id}")
            return new_role
        except Exception as e:
            logger.error(f"Error creating role: {e}")
            await db.rollback()
            return None
    
    @staticmethod
    async def create_roles_bulk(
        db: AsyncSession,
        roles_to_create: List[dict],
        tenant_id: str,
        created_by: Optional[str] = None
    ) -> List[Roles]:
        """Create multiple roles in a single database transaction."""
        new_roles = []
        try:
            for role_data in roles_to_create:
                new_role = Roles(
                    name=role_data.get("name"),
                    description=role_data.get("description"),
                    tenant_id=tenant_id,
                    createdby=created_by,
                    createddate=datetime.now(timezone.utc),
                    status=1
                )
                new_roles.append(new_role)
            
            db.add_all(new_roles)
            await db.flush()

            logger.info(f"Created {len(new_roles)} roles for tenant {tenant_id}")
            
            return new_roles
        
        except Exception as e:
            logger.error(f"Error creating roles in bulk: {e}")
            await db.rollback()
            return []

    
    @staticmethod
    async def update_role(
        db: AsyncSession,
        role_id: int,
        update_data: Dict[str, Any],
        updated_by: Optional[str] = None
    ) -> bool:
        """Update role"""
        try:
            role = await RoleController.get_by_id(db, role_id)
            if not role:
                return False
            
            for field, value in update_data.items():
                if hasattr(role, field) and value is not None:
                    setattr(role, field, value)
            
            role.updatedby = updated_by
            role.lastupdateddate = datetime.now(timezone.utc)
            
            await db.commit()
            logger.info(f"Updated role {role_id}")
            return True
        except Exception as e:
            logger.error(f"Error updating role {role_id}: {e}")
            await db.rollback()
            return False
    
    @staticmethod
    async def assign_privileges(
        db: AsyncSession,
        role_id: int,
        privilege_ids: List[int],
        tenant_id: str
    ) -> bool:
        """Assign privileges to role"""
        try:
            # Remove existing privileges
            await db.execute(
                delete(RolePrivileges).where(RolePrivileges.role_id == role_id)
            )
            
            # Add new privileges
            for privilege_id in privilege_ids:
                role_privilege = RolePrivileges(
                    role_id=role_id,
                    privilege_id=privilege_id,
                    tenant_id=tenant_id
                )
                db.add(role_privilege)
            
            await db.commit()
            logger.info(f"Assigned privileges {privilege_ids} to role {role_id}")
            return True
        except Exception as e:
            logger.error(f"Error assigning privileges to role {role_id}: {e}")
            await db.rollback()
            return False
    
    @staticmethod
    async def delete_role(db: AsyncSession, role_id: int) -> bool:
        """Soft delete role"""
        try:
            role = await RoleController.get_by_id(db, role_id)
            if not role:
                return False

            role.status = 0
            role.lastupdateddate = datetime.now(timezone.utc)

            await db.commit()
            logger.info(f"Deleted role {role_id}")
            return True
        except Exception as e:
            logger.error(f"Error deleting role {role_id}: {e}")
            await db.rollback()
            return False

    @staticmethod
    async def assign_role_to_user(
        db: AsyncSession,
        user_id: int,
        role_id: int,
        tenant_id: str
    ) -> bool:
        """Assign role to user"""
        try:
            # Check if assignment already exists
            existing_query = select(UserRoles).where(
                and_(
                    UserRoles.user_id == user_id,
                    UserRoles.role_id == role_id,
                    UserRoles.tenant_id == tenant_id
                )
            )
            existing = await db.execute(existing_query)
            if existing.scalar_one_or_none():
                return True  # Already assigned

            new_assignment = UserRoles(
                user_id=user_id,
                role_id=role_id,
                tenant_id=tenant_id
            )

            db.add(new_assignment)
            await db.commit()

            logger.info(f"Assigned role {role_id} to user {user_id}")
            return True
        except Exception as e:
            logger.error(f"Error assigning role {role_id} to user {user_id}: {e}")
            await db.rollback()
            return False

    @staticmethod
    async def get_user_roles(db: AsyncSession, user_id: int, tenant_id: str) -> List[Roles]:
        """Get all roles for a user"""
        try:
            query = select(Roles).join(
                UserRoles, Roles.id == UserRoles.role_id
            ).where(
                and_(
                    UserRoles.user_id == user_id,
                    UserRoles.tenant_id == tenant_id,
                    Roles.status == 1
                )
            )

            result = await db.execute(query)
            return list(result.scalars().all())
        except Exception as e:
            logger.error(f"Error getting roles for user {user_id}: {e}")
            return []

    @staticmethod
    async def get_role_privileges(db: AsyncSession, role_id: int, tenant_id: str) -> List[Privilege]:
        """Get all privileges for a role"""
        try:
            query = select(Privilege).join(
                RolePrivileges, Privilege.id == RolePrivileges.privilege_id
            ).where(
                and_(
                    RolePrivileges.role_id == role_id,
                    RolePrivileges.tenant_id == tenant_id,
                    Privilege.status == 1
                )
            )

            result = await db.execute(query)
            return list(result.scalars().all())
        except Exception as e:
            logger.error(f"Error getting privileges for role {role_id}: {e}")
            return []

    @staticmethod
    async def assign_privilege_to_role(
        db: AsyncSession,
        role_id: int,
        privilege_id: int,
        tenant_id: str
    ) -> bool:
        """Assign privilege to role"""
        try:
            # Check if assignment already exists
            existing_query = select(RolePrivileges).where(
                and_(
                    RolePrivileges.role_id == role_id,
                    RolePrivileges.privilege_id == privilege_id,
                    RolePrivileges.tenant_id == tenant_id
                )
            )
            existing = await db.execute(existing_query)
            if existing.scalar_one_or_none():
                return True  # Already assigned

            new_assignment = RolePrivileges(
                role_id=role_id,
                privilege_id=privilege_id,
                tenant_id=tenant_id
            )

            db.add(new_assignment)
            await db.commit()

            logger.info(f"Assigned privilege {privilege_id} to role {role_id}")
            return True
        except Exception as e:
            logger.error(f"Error assigning privilege {privilege_id} to role {role_id}: {e}")
            await db.rollback()
            return False
