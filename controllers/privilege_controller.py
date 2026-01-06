from datetime import datetime, timezone
from typing import List, Optional, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from shared_logging import get_service_logger
logger = get_service_logger("auth-service")

from seed_data import ROLE_PRIVILEGE_MAP
from models.models import Privilege, RolePrivileges, Roles

class PrivilegeController:
    """Controller for privilege operations"""
    
    @staticmethod
    async def get_by_id(db: AsyncSession, privilege_id: int) -> Optional[Privilege]:
        """Get privilege by ID"""
        try:
            query = select(Privilege).where(Privilege.id == privilege_id)
            result = await db.execute(query)
            return result.scalar_one_or_none()
        except Exception as e:
            logger.error(f"Error getting privilege {privilege_id}: {e}")
            return None
    
    @staticmethod
    async def get_by_name(db: AsyncSession, name: str) -> Optional[Privilege]:
        """Get privilege by name"""
        try:
            query = select(Privilege).where(Privilege.name == name)
            result = await db.execute(query)
            return result.scalar_one_or_none()
        except Exception as e:
            logger.error(f"Error getting privilege by name {name}: {e}")
            return None
    
    @staticmethod
    async def get_all(db: AsyncSession, privilege_type: Optional[str] = None) -> List[Privilege]:
        """Get all privileges, optionally filtered by type"""
        try:
            query = select(Privilege).where(Privilege.status == 1)
            if privilege_type:
                query = query.where(Privilege.type == privilege_type)
            
            result = await db.execute(query)
            return list(result.scalars().all())
        except Exception as e:
            logger.error(f"Error getting privileges: {e}")
            return []
    
    @staticmethod
    async def get_privileges_as_dict(db: AsyncSession) -> Dict[str, Privilege]:
        """
        Fetches all privileges from the database and returns them as a
        dictionary for easy lookup.

        """
         # Execute the query to get a list of all Privilege objects
        all_privileges_result = await db.execute(select(Privilege))
        all_privileges_list = all_privileges_result.scalars().all()
        
           # Use a dictionary comprehension to convert the list to the required dictionary format
        privileges_dict = {
        priv.name: priv for priv in all_privileges_list}
        
        return privileges_dict
    

    
    @staticmethod
    async def assign_all_global_privileges_to_role(db: AsyncSession, role_id: int, tenant_id: str):
        """
        Fetches all global privileges and assigns them to a specific role
        within a given tenant's context, if not already assigned.
        """
        logger.info(f"Attempting to assign all global privileges to Role ID: {role_id} for Tenant ID: {tenant_id}")

        all_privileges_result = await db.execute(select(Privilege))
        all_privileges = all_privileges_result.scalars().all()

        if not all_privileges:
            logger.warning(f"No global privileges found in the database to assign for Role ID: {role_id}.")
            return

        for priv in all_privileges:
            existing_role_privilege = await db.execute(
                select(RolePrivileges).filter(
                    RolePrivileges.role_id == role_id,
                    RolePrivileges.privilege_id == priv.id,
                    RolePrivileges.tenant_id == tenant_id
                )
            )
            if not existing_role_privilege.scalars().first(): # Keep scalars().first() here
                role_privilege_entry = RolePrivileges(
                    role_id=role_id,
                    privilege_id=priv.id,
                    tenant_id=tenant_id
                )
                db.add(role_privilege_entry)
                logger.debug(f"Assigned Privilege '{priv.name}' (ID: {priv.id}) to Role ID: {role_id} for Tenant ID: {tenant_id}")
            else:
                logger.debug(f"Privilege '{priv.name}' (ID: {priv.id}) already assigned to Role ID: {role_id}. Skipping.")
        
        logger.info(f"Finished processing global privilege assignments for Role ID: {role_id}.")

    
    @staticmethod
    async def create_privilege(
        db: AsyncSession,
        name: str,
        description: Optional[str] = None,
        privilege_type: Optional[str] = None,
        created_by: Optional[str] = None
    ) -> Optional[Privilege]:
        """Create new privilege"""
        try:
            new_privilege = Privilege(
                name=name,
                description=description,
                type=privilege_type,
                createdby=created_by,
                createddate=datetime.now(timezone.utc),
                status=1
            )
            
            db.add(new_privilege)
            await db.commit()
            await db.refresh(new_privilege)
            
            logger.info(f"Created new privilege {new_privilege.id}")
            return new_privilege
        except Exception as e:
            logger.error(f"Error creating privilege: {e}")
            await db.rollback()
            return None
    
    @staticmethod
    async def update_privilege(
        db: AsyncSession,
        privilege_id: int,
        update_data: Dict[str, Any],
        updated_by: Optional[str] = None
    ) -> bool:
        """Update privilege"""
        try:
            privilege = await PrivilegeController.get_by_id(db, privilege_id)
            if not privilege:
                return False
            
            for field, value in update_data.items():
                if hasattr(privilege, field) and value is not None:
                    setattr(privilege, field, value)
            
            privilege.updatedby = updated_by
            privilege.lastupdateddate = datetime.now(timezone.utc)
            
            await db.commit()
            logger.info(f"Updated privilege {privilege_id}")
            return True
        except Exception as e:
            logger.error(f"Error updating privilege {privilege_id}: {e}")
            await db.rollback()
            return False
    
    @staticmethod
    async def delete_privilege(db: AsyncSession, privilege_id: int) -> bool:
        """Soft delete privilege"""
        try:
            privilege = await PrivilegeController.get_by_id(db, privilege_id)
            if not privilege:
                return False

            privilege.status = 0
            privilege.lastupdateddate = datetime.now(timezone.utc)

            await db.commit()
            logger.info(f"Deleted privilege {privilege_id}")
            return True
        except Exception as e:
            logger.error(f"Error deleting privilege {privilege_id}: {e}")
            await db.rollback()
            return False

    @staticmethod
    async def create_default_privileges(db: AsyncSession) -> List[Privilege]:
        """
        Create default system privileges if they don't exist.
        Returns list of created privileges.
        """
        from seed_data import ROLE_PRIVILEGE_MAP
        from models.models import SystemPrivileges

        # Define all default privileges based on SystemPrivileges enum
        default_privileges = [
            {"name": "VIEW_DASHBOARD", "description": "View the main system dashboard.", "type": "GENERAL"},
            {"name": "VIEW_REPORTS_AND_ANALYTICS", "description": "View system-wide reports and analytics for interviews and evaluations.", "type": "GENERAL"},
            {"name": "MANAGE_USERS_AND_ROLES", "description": "Create, edit, and remove users and roles within a tenant.", "type": "USER_MANAGEMENT"},
            {"name": "INVITE_TEAM_MEMBERS", "description": "Invite new team members to join the tenant and assign them roles.", "type": "USER_MANAGEMENT"},
            {"name": "ASSIGN_ROLES", "description": "Assign roles and privileges to users.", "type": "USER_MANAGEMENT"},
            {"name": "CREATE_INTERVIEW_TEMPLATE", "description": "Create a new interview template for evaluating candidates.", "type": "INTERVIEW_MANAGEMENT"},
            {"name": "EDIT_INTERVIEW_TEMPLATE", "description": "Edit existing interview templates.", "type": "INTERVIEW_MANAGEMENT"},
            {"name": "DELETE_INTERVIEW_TEMPLATE", "description": "Delete existing interview templates.", "type": "INTERVIEW_MANAGEMENT"},
            {"name": "VIEW_ALL_INTERVIEW_TEMPLATES", "description": "View all interview templates available for the tenant.", "type": "INTERVIEW_MANAGEMENT"},
            {"name": "ASSIGN_EVALUATOR", "description": "Assign evaluators to interviews based on templates.", "type": "INTERVIEW_OPERATIONS"},
            {"name": "INITIATE_AI_INTERVIEW", "description": "Initiate an AI-based interview session for a candidate.", "type": "INTERVIEW_OPERATIONS"},
            {"name": "VIEW_AI_INTERVIEW_RESULT", "description": "View AI-generated evaluation results for candidates.", "type": "INTERVIEW_OPERATIONS"},
            {"name": "VIEW_HUMAN_EVALUATION_RESULT", "description": "View human evaluator assessment results for candidates.", "type": "INTERVIEW_OPERATIONS"},
            {"name": "SUBMIT_EVALUATION", "description": "Submit evaluation scores and feedback for assigned interviews.", "type": "EVALUATION"},
            {"name": "VIEW_OTHER_EVALUATOR_FEEDBACK", "description": "View feedback or scores submitted by other evaluators.", "type": "EVALUATION"},
            {"name": "APPROVE_FINAL_ASSESSMENT", "description": "Approve and finalize the overall assessment results of an interview.", "type": "EVALUATION"},
            {"name": "SEND_INVITATION_EMAIL", "description": "Send AI interview or evaluation invitation emails to candidates.", "type": "COMMUNICATION"},
            {"name": "SEND_FEEDBACK_TO_CANDIDATE", "description": "Send feedback or interview results to candidates.", "type": "COMMUNICATION"},
            {"name": "ACCESS_NOTIFICATION_SYSTEM", "description": "Access and manage system notifications for interview activities.", "type": "COMMUNICATION"},
            {"name": "VIEW_SYSTEM_SETTINGS", "description": "View system configuration and tenant-level settings.", "type": "SYSTEM_ADMINISTRATION"},
            {"name": "UPDATE_SYSTEM_SETTINGS", "description": "Update or modify tenant system settings.", "type": "SYSTEM_ADMINISTRATION"},
            {"name": "VIEW_AUDIT_LOGS", "description": "View all system and tenant-level audit logs.", "type": "SYSTEM_ADMINISTRATION"},
            {"name": "MANAGE_TENANTS", "description": "Create, edit, or deactivate tenants (companies) using the platform.", "type": "SYSTEM_ADMINISTRATION"},
        ]

        created_privileges = []

        try:
            for priv_data in default_privileges:
                # Check if privilege already exists
                result = await db.execute(
                    select(Privilege).filter_by(name=priv_data["name"])
                )
                existing_priv = result.scalars().first()

                if not existing_priv:
                    new_privilege = Privilege(
                        name=priv_data["name"],
                        description=priv_data["description"],
                        type=priv_data["type"],
                        createdby="system",
                        createddate=datetime.now(timezone.utc),
                        status=1
                    )
                    db.add(new_privilege)
                    created_privileges.append(new_privilege)
                    logger.info(f"Created default privilege: {priv_data['name']}")

            if created_privileges:
                await db.commit()
                logger.info(f"Created {len(created_privileges)} default privileges")
            else:
                logger.info("All default privileges already exist")

            return created_privileges

        except Exception as e:
            logger.error(f"Error creating default privileges: {e}")
            await db.rollback()
            return []


    @staticmethod
    async def assign_privileges_to_roles(
        db: AsyncSession,
        roles: List[Roles],
        privileges: Dict[str, Privilege]
    ):
        """
        Assigns predefined privileges to roles based on the ROLE_PRIVILEGE_MAP
        in a single, optimized database transaction.
        """
        logger.info("Starting to assign privileges to all roles...")
        
        privilege_assignments_to_create = []
        
        # Iterate through all the roles that were just created or fetched
        for role in roles:
            role_name = role.name
            
            # Get the list of privilege Enums for this role from the map
            privilege_enums = ROLE_PRIVILEGE_MAP.get(role_name, [])
            
            logger.info(f"Processing '{role_name}' with {len(privilege_enums)} privileges...")
            
            for priv_enum in privilege_enums:
                # Get the actual Privilege object from the seeded privileges dictionary
                priv_obj = privileges.get(priv_enum.value)
                
                if priv_obj:
                    # Check if the role privilege association already exists
                    existing_role_priv = await db.execute(
                        select(RolePrivileges).filter_by(
                            role_id=role.id,
                            privilege_id=priv_obj.id,
                            tenant_id=role.tenant_id
                        )
                    )
                    
                    if not existing_role_priv.scalars().first():
                        rp = RolePrivileges(
                            role_id=role.id,
                            privilege_id=priv_obj.id,
                            tenant_id=role.tenant_id
                        )
                        privilege_assignments_to_create.append(rp)
                        logger.debug(f"  Will assign Privilege '{priv_obj.name}' to Role '{role_name}'")
                    else:
                        logger.debug(f"  RolePrivilege '{role_name}' -> '{priv_obj.name}' already exists. Skipping.")
                else:
                    logger.warning(f"  Warning: Privilege '{priv_enum.value}' not found in seeded privileges. Skipping.")
        
        # Perform a single bulk insertion
        if privilege_assignments_to_create:
            db.add_all(privilege_assignments_to_create)
            await db.flush()
            logger.success(f"Successfully assigned {len(privilege_assignments_to_create)} privileges.")
        else:
            logger.info("No new privilege assignments to create.")