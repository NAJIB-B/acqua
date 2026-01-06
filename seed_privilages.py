from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from datetime import datetime, timedelta
from config import settings


from models.models import (
    Base,
    Privilege,
)


DATABASE_URL = f"postgresql+psycopg2://{settings.intaris_db_user}:{settings.intaris_db_password}@{settings.intaris_db_host}:{settings.intaris_db_port}/{settings.intaris_db_name}"


engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def seed_database():
    session = SessionLocal()
    try:
        print("Starting database seeding (V2 - No Data Encryption)...")

        # 1. Seed Global Privileges (These are NOT tenant-specific)
        print("\nSeeding Global Privileges...")

        privileges_to_seed = [
    # ---------------------------------------
    # General Privileges
    # ---------------------------------------
    {
        "name": "VIEW_DASHBOARD",
        "description": "View the main system dashboard.",
        "type": "GENERAL",
    },
    {
        "name": "VIEW_REPORTS_AND_ANALYTICS",
        "description": "View system-wide reports and analytics for interviews and evaluations.",
        "type": "GENERAL",
    },

    # ---------------------------------------
    # User & Role Management
    # ---------------------------------------
    {
        "name": "MANAGE_USERS_AND_ROLES",
        "description": "Create, edit, and remove users and roles within a tenant.",
        "type": "USER_MANAGEMENT",
    },
    {
        "name": "INVITE_TEAM_MEMBERS",
        "description": "Invite new team members to join the tenant and assign them roles.",
        "type": "USER_MANAGEMENT",
    },
    {
        "name": "ASSIGN_ROLES",
        "description": "Assign roles and privileges to users.",
        "type": "USER_MANAGEMENT",
    },

    # ---------------------------------------
    # Interview Template Management
    # ---------------------------------------
    {
        "name": "CREATE_INTERVIEW_TEMPLATE",
        "description": "Create a new interview template for evaluating candidates.",
        "type": "INTERVIEW_MANAGEMENT",
    },
    {
        "name": "EDIT_INTERVIEW_TEMPLATE",
        "description": "Edit existing interview templates.",
        "type": "INTERVIEW_MANAGEMENT",
    },
    {
        "name": "DELETE_INTERVIEW_TEMPLATE",
        "description": "Delete existing interview templates.",
        "type": "INTERVIEW_MANAGEMENT",
    },
    {
        "name": "VIEW_ALL_INTERVIEW_TEMPLATES",
        "description": "View all interview templates available for the tenant.",
        "type": "INTERVIEW_MANAGEMENT",
    },

    # ---------------------------------------
    # Interview Operations
    # ---------------------------------------
    {
        "name": "ASSIGN_EVALUATOR",
        "description": "Assign evaluators to interviews based on templates.",
        "type": "INTERVIEW_OPERATIONS",
    },
    {
        "name": "INITIATE_AI_INTERVIEW",
        "description": "Initiate an AI-based interview session for a candidate.",
        "type": "INTERVIEW_OPERATIONS",
    },
    {
        "name": "VIEW_AI_INTERVIEW_RESULT",
        "description": "View AI-generated evaluation results for candidates.",
        "type": "INTERVIEW_OPERATIONS",
    },
    {
        "name": "VIEW_HUMAN_EVALUATION_RESULT",
        "description": "View human evaluator assessment results for candidates.",
        "type": "INTERVIEW_OPERATIONS",
    },

    # ---------------------------------------
    # Evaluation Privileges
    # ---------------------------------------
    {
        "name": "SUBMIT_EVALUATION",
        "description": "Submit evaluation scores and feedback for assigned interviews.",
        "type": "EVALUATION",
    },
    {
        "name": "VIEW_OTHER_EVALUATOR_FEEDBACK",
        "description": "View feedback or scores submitted by other evaluators.",
        "type": "EVALUATION",
    },
    {
        "name": "APPROVE_FINAL_ASSESSMENT",
        "description": "Approve and finalize the overall assessment results of an interview.",
        "type": "EVALUATION",
    },

    # ---------------------------------------
    # Communication & Notifications
    # ---------------------------------------
    {
        "name": "SEND_INVITATION_EMAIL",
        "description": "Send AI interview or evaluation invitation emails to candidates.",
        "type": "COMMUNICATION",
    },
    {
        "name": "SEND_FEEDBACK_TO_CANDIDATE",
        "description": "Send feedback or interview results to candidates.",
        "type": "COMMUNICATION",
    },
    {
        "name": "ACCESS_NOTIFICATION_SYSTEM",
        "description": "Access and manage system notifications for interview activities.",
        "type": "COMMUNICATION",
    },

    # ---------------------------------------
    # System Administration & Security
    # ---------------------------------------
    {
        "name": "VIEW_SYSTEM_SETTINGS",
        "description": "View system configuration and tenant-level settings.",
        "type": "SYSTEM_ADMINISTRATION",
    },
    {
        "name": "UPDATE_SYSTEM_SETTINGS",
        "description": "Update or modify tenant system settings.",
        "type": "SYSTEM_ADMINISTRATION",
    },
    {
        "name": "VIEW_AUDIT_LOGS",
        "description": "View all system and tenant-level audit logs.",
        "type": "SYSTEM_ADMINISTRATION",
    },
    {
        "name": "MANAGE_TENANTS",
        "description": "Create, edit, or deactivate tenants (companies) using the platform.",
        "type": "SYSTEM_ADMINISTRATION",
    },
]

        seeded_privileges = {}
        # Check if privileges already exist to avoid duplicates
        for p_data in privileges_to_seed:
            priv_name = p_data["name"]
            existing_priv = session.query(Privilege).filter_by(name=priv_name).first()
            if not existing_priv:
                priv = Privilege(
                    name=priv_name,
                    description=p_data["description"],
                    type=p_data["type"],
                    createdby="seed_script_v2",
                )
                session.add(priv)
                session.flush()
                seeded_privileges[priv_name] = priv
                print(f"Added Privilege: {priv.name} (ID: {priv.id})")
            else:
                seeded_privileges[priv_name] = existing_priv
                print(f"Privilege '{priv_name}' already exists. Skipping.")

        session.commit()
        print("Global Privileges seeding completed.")

        print("\nDatabase seeding completed successfully!")

    except Exception as e:
        session.rollback()
        print(f"An error occurred during seeding: {e}")
        raise  # Re-raise to see full traceback in development
    finally:
        session.close()


if __name__ == "__main__":
    seed_database()
