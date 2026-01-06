from models.models import SystemPrivileges

DEFAULT_ROLES = [
    {
        "name": "System Administrator",
        "description": "Manages the overall Credtheon platform, oversees all tenant accounts, manages users, roles, permissions, and system-wide configurations.",
    },
    {
        "name": "HR",
        "description": "Represents the company’s human resources team. Creates job positions, defines required skills, sets up interview templates, and manages recruiters and evaluators within their company.",
    },
    {
        "name": "Recruiter",
        "description": "Handles the candidate pipeline — invites candidates, schedules interviews, assigns evaluators or AI sessions, and reviews AI-generated interview results.",
    },
    {
        "name": "Evaluator",
        "description": "Reviews AI interview transcripts and scoring. Provides human validation or overrides of AI evaluations and gives final candidate assessments.",
    },
]


ROLE_PRIVILEGE_MAP = {
    # ---------------------------------------
    # System Administrator
    # ---------------------------------------
    "System Administrator": [
        SystemPrivileges.VIEW_DASHBOARD,
        SystemPrivileges.VIEW_REPORTS_AND_ANALYTICS,
        SystemPrivileges.MANAGE_USERS_AND_ROLES,
        SystemPrivileges.INVITE_TEAM_MEMBERS,
        SystemPrivileges.ASSIGN_ROLES,
        SystemPrivileges.VIEW_ALL_INTERVIEW_TEMPLATES,
        SystemPrivileges.VIEW_AI_INTERVIEW_RESULT,
        SystemPrivileges.VIEW_HUMAN_EVALUATION_RESULT,
        SystemPrivileges.VIEW_OTHER_EVALUATOR_FEEDBACK,
        SystemPrivileges.APPROVE_FINAL_ASSESSMENT,
        SystemPrivileges.ACCESS_NOTIFICATION_SYSTEM,
        SystemPrivileges.VIEW_SYSTEM_SETTINGS,
        SystemPrivileges.UPDATE_SYSTEM_SETTINGS,
        SystemPrivileges.VIEW_AUDIT_LOGS,
        SystemPrivileges.MANAGE_TENANTS,
    ],

    # ---------------------------------------
    # HR
    # ---------------------------------------
    "HR": [
        SystemPrivileges.VIEW_DASHBOARD,
        SystemPrivileges.CREATE_INTERVIEW_TEMPLATE,
        SystemPrivileges.EDIT_INTERVIEW_TEMPLATE,
        SystemPrivileges.DELETE_INTERVIEW_TEMPLATE,
        SystemPrivileges.VIEW_ALL_INTERVIEW_TEMPLATES,
        SystemPrivileges.ASSIGN_EVALUATOR,
        SystemPrivileges.INITIATE_AI_INTERVIEW,
        SystemPrivileges.VIEW_AI_INTERVIEW_RESULT,
        SystemPrivileges.VIEW_HUMAN_EVALUATION_RESULT,
        SystemPrivileges.SEND_INVITATION_EMAIL,
        SystemPrivileges.SEND_FEEDBACK_TO_CANDIDATE,
        SystemPrivileges.ACCESS_NOTIFICATION_SYSTEM,
    ],

    # ---------------------------------------
    # Recruiter
    # ---------------------------------------
    "Recruiter": [
        SystemPrivileges.VIEW_DASHBOARD,
        SystemPrivileges.VIEW_ALL_INTERVIEW_TEMPLATES,
        SystemPrivileges.INITIATE_AI_INTERVIEW,
        SystemPrivileges.VIEW_AI_INTERVIEW_RESULT,
        SystemPrivileges.SEND_INVITATION_EMAIL,
        SystemPrivileges.SEND_FEEDBACK_TO_CANDIDATE,
        SystemPrivileges.ACCESS_NOTIFICATION_SYSTEM,
    ],

    # ---------------------------------------
    # Evaluator
    # ---------------------------------------
    "Evaluator": [
        SystemPrivileges.VIEW_DASHBOARD,
        SystemPrivileges.SUBMIT_EVALUATION,
        SystemPrivileges.VIEW_OTHER_EVALUATOR_FEEDBACK,
        SystemPrivileges.APPROVE_FINAL_ASSESSMENT,
        SystemPrivileges.ACCESS_NOTIFICATION_SYSTEM,
    ],
}
