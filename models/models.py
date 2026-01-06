from sqlalchemy import NUMERIC, Column, BIGINT, BOOLEAN, INTEGER, TIMESTAMP, VARCHAR, Text, LargeBinary, Enum as SQLAlchemyEnum, Index

from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime
import enum

class SystemPrivileges(enum.Enum):
    """
    Enum representing all predefined system privileges for Credtheon.
    These privileges define what actions different roles (System Admin, HR, Recruiter, Evaluator) can perform.
    """

    # -----------------------------
    # General Privileges
    # -----------------------------
    VIEW_DASHBOARD = "VIEW_DASHBOARD"
    VIEW_REPORTS_AND_ANALYTICS = "VIEW_REPORTS_AND_ANALYTICS"

    # -----------------------------
    # User & Role Management
    # -----------------------------
    MANAGE_USERS_AND_ROLES = "MANAGE_USERS_AND_ROLES"
    INVITE_TEAM_MEMBERS = "INVITE_TEAM_MEMBERS"
    ASSIGN_ROLES = "ASSIGN_ROLES"

    # -----------------------------
    # Interview Template Management
    # -----------------------------
    CREATE_INTERVIEW_TEMPLATE = "CREATE_INTERVIEW_TEMPLATE"
    EDIT_INTERVIEW_TEMPLATE = "EDIT_INTERVIEW_TEMPLATE"
    DELETE_INTERVIEW_TEMPLATE = "DELETE_INTERVIEW_TEMPLATE"
    VIEW_ALL_INTERVIEW_TEMPLATES = "VIEW_ALL_INTERVIEW_TEMPLATES"

    # -----------------------------
    # Interview Operations
    # -----------------------------
    ASSIGN_EVALUATOR = "ASSIGN_EVALUATOR"
    INITIATE_AI_INTERVIEW = "INITIATE_AI_INTERVIEW"
    VIEW_AI_INTERVIEW_RESULT = "VIEW_AI_INTERVIEW_RESULT"
    VIEW_HUMAN_EVALUATION_RESULT = "VIEW_HUMAN_EVALUATION_RESULT"

    # -----------------------------
    # Evaluation Privileges
    # -----------------------------
    SUBMIT_EVALUATION = "SUBMIT_EVALUATION"
    VIEW_OTHER_EVALUATOR_FEEDBACK = "VIEW_OTHER_EVALUATOR_FEEDBACK"
    APPROVE_FINAL_ASSESSMENT = "APPROVE_FINAL_ASSESSMENT"

    # -----------------------------
    # Communication & Notifications
    # -----------------------------
    SEND_INVITATION_EMAIL = "SEND_INVITATION_EMAIL"
    SEND_FEEDBACK_TO_CANDIDATE = "SEND_FEEDBACK_TO_CANDIDATE"
    ACCESS_NOTIFICATION_SYSTEM = "ACCESS_NOTIFICATION_SYSTEM"

    # -----------------------------
    # System Administration
    # -----------------------------
    VIEW_SYSTEM_SETTINGS = "VIEW_SYSTEM_SETTINGS"
    UPDATE_SYSTEM_SETTINGS = "UPDATE_SYSTEM_SETTINGS"
    VIEW_AUDIT_LOGS = "VIEW_AUDIT_LOGS"
    MANAGE_TENANTS = "MANAGE_TENANTS"




Base = declarative_base()

class BaseModelMixin:
    """Base mixin for common model functionality"""
    pass

class Privilege(Base, BaseModelMixin):
    __tablename__ = 'privilege'
    __table_args__ = {'schema': 'intaris'}

    id = Column(BIGINT(), primary_key=True, nullable=False)
    name = Column(VARCHAR(), nullable=False)
    createdby = Column(VARCHAR())
    createddate = Column(TIMESTAMP(timezone=True), default=datetime.now)
    lastupdateddate = Column(TIMESTAMP(timezone=True), default=datetime.now, onupdate=datetime.now)
    status = Column(INTEGER(), default=1)
    updatedby = Column(VARCHAR())
    version = Column(INTEGER(), default=1)
    description = Column(VARCHAR())
    type = Column(VARCHAR())

class Password(Base, BaseModelMixin):
    __tablename__ = 'password'
    __table_args__ = {'schema': 'intaris'}

    id = Column(BIGINT(), primary_key=True, nullable=False)
    lastupdateddate = Column(TIMESTAMP(timezone=True), default=datetime.now, onupdate=datetime.now)
    password = Column(VARCHAR(), nullable=False)
    userid = Column(BIGINT(), nullable=False)

class Users(Base, BaseModelMixin):
    __tablename__ = 'users'
    __table_args__ = {'schema': 'intaris'}

    id = Column(BIGINT(), primary_key=True, nullable=False)
    name = Column(VARCHAR())
    createdby = Column(VARCHAR())
    status = Column(INTEGER(), default=1)
    updatedby = Column(VARCHAR())
    addressline = Column(VARCHAR())
    city = Column(VARCHAR())
    is_super_admin = Column(BOOLEAN, nullable=False, default=False)
    is_active_user = Column(BOOLEAN, nullable=False, default=False)
    country = Column(VARCHAR())
    email = Column(VARCHAR(), nullable=False, unique=True)
    firstname = Column(VARCHAR())
    language = Column(VARCHAR())
    lastlogindate = Column(TIMESTAMP(timezone=True))
    lastname = Column(VARCHAR())
    pagecount = Column(VARCHAR())
    postcode = Column(VARCHAR())
    primaryphoneno = Column(VARCHAR())
    state = Column(VARCHAR())
    supervisor = Column(VARCHAR())
    type = Column(INTEGER())
    tenant_id = Column(VARCHAR(), nullable=False)
    password_reset_token = Column(VARCHAR(256))
    password_reset_expires = Column(TIMESTAMP(timezone=True))
    profile_picture_data = Column(LargeBinary) 
    profile_picture_content_type = Column(VARCHAR(50))
    created_at = Column(TIMESTAMP(timezone=True), default=datetime.now, nullable=False)
    updated_at = Column(TIMESTAMP(timezone=True), default=datetime.now, onupdate=datetime.now, nullable=False)
    

class RolePrivileges(Base, BaseModelMixin):
    __tablename__ = 'role_privileges'
    __table_args__ = {'schema': 'intaris'}

    id = Column(BIGINT(), primary_key=True, nullable=False)
    privilege_id = Column(BIGINT(), nullable=False)
    role_id = Column(BIGINT(), nullable=False)
    tenant_id = Column(VARCHAR())

class Roles(Base, BaseModelMixin):
    __tablename__ = 'roles'
    __table_args__ = {'schema': 'intaris'}

    id = Column(BIGINT(), primary_key=True, nullable=False)
    name = Column(VARCHAR(255), nullable=False)
    createdby = Column(VARCHAR())
    createddate = Column(TIMESTAMP(timezone=True), default=datetime.now)
    lastupdateddate = Column(TIMESTAMP(timezone=True), default=datetime.now, onupdate=datetime.now)
    status = Column(INTEGER(), default=1)
    updatedby = Column(VARCHAR())
    version = Column(INTEGER(), default=1)
    description = Column(VARCHAR())
    tenant_id = Column(VARCHAR())

class UserRoles(Base, BaseModelMixin):
    __tablename__ = 'user_roles'
    __table_args__ = {'schema': 'intaris'}

    user_id = Column(BIGINT(), primary_key=True, nullable=False)
    role_id = Column(BIGINT(), primary_key=True, nullable=False)
    tenant_id = Column(VARCHAR())

class NotificationPreferences(Base, BaseModelMixin):
    __tablename__ = 'notification_preferences'
    __table_args__ = {'schema': 'intaris'}
    
    id = Column(BIGINT(), primary_key=True, nullable=False)
    email = Column(BOOLEAN, default=True)
    push = Column(BOOLEAN, default=True)
    daily_deadline_remainder = Column(BOOLEAN, default=True)
    weekly_summary_report = Column(BOOLEAN, default=True)
    user_id = user_id = Column(BIGINT(), nullable=False)
    createddate = Column(TIMESTAMP(timezone=True), default=datetime.now)
    lastupdateddate = Column(TIMESTAMP(timezone=True), default=datetime.now, onupdate=datetime.now)
    
class Tenants(Base, BaseModelMixin):
    __tablename__ = 'tenants'
    __table_args__ = {'schema': 'intaris'}

    id = Column(UUID(as_uuid=True), primary_key=True, nullable=False)
    name = Column(VARCHAR(), nullable=False)
    email = Column(VARCHAR(), nullable=False)
    industry = Column(VARCHAR(), nullable=True)
    created_at = Column(TIMESTAMP(timezone=True), default=datetime.now, nullable=False)
    updated_at = Column(TIMESTAMP(timezone=True), default=datetime.now, onupdate=datetime.now, nullable=False)
    
    
class Notifications(Base):
    __tablename__ = 'notifications'
    __table_args__ = {'schema': 'intaris'}
    
    id = Column(BIGINT(), primary_key=True, nullable=False)
    user_id = Column(BIGINT(), nullable=False)
    tenant_id = Column(VARCHAR(255), nullable=False)
    title = Column(VARCHAR(255), nullable=False)
    message = Column(VARCHAR(255), nullable=False)
    is_read = Column(BOOLEAN, nullable=False)
    created_at = Column(TIMESTAMP(timezone=True), default=datetime.now, nullable=False)
    updated_at = Column(TIMESTAMP(timezone=True), default=datetime.now, onupdate=datetime.now, nullable=False)
    link = Column(VARCHAR(255), nullable=True)
    
class AuditLogs(Base, BaseModelMixin):
    __tablename__ = 'audit_logs'
    __table_args__ = {'schema': 'intaris'}

    id = Column(BIGINT(), primary_key=True, autoincrement=True, nullable=False)
    user_id = Column(BIGINT())
    tenant_id = Column(VARCHAR(255))
    action = Column(VARCHAR(100), nullable=False)
    resource = Column(VARCHAR(100), nullable=False)
    resource_id = Column(VARCHAR(255))
    old_values = Column(Text)
    new_values = Column(Text)
    ip_address = Column(VARCHAR(45))
    user_agent = Column(Text)
    timestamp = Column(TIMESTAMP(timezone=True), default=datetime.now, nullable=False)

class PushSubscription(Base):
    __tablename__ = 'push_subscription'
    __table_args__ = {'schema': 'intaris'}

    id = Column(BIGINT(), primary_key=True, autoincrement=True, nullable=False)
    endpoint = Column(VARCHAR(255), nullable=False)
    p256dh = Column(VARCHAR(255), nullable=False)
    auth = Column(VARCHAR(255), nullable=False)
    user_id = Column(BIGINT(), nullable=False)
    created_at = Column(TIMESTAMP(timezone=True), default=datetime.now, nullable=False)


class UserSession(Base):
    """User session tracking for session management and timeout"""
    __tablename__ = 'user_sessions'
    __table_args__ = {'schema': 'intaris'}

    id = Column(BIGINT(), primary_key=True, autoincrement=True, nullable=False)
    user_id = Column(BIGINT(), nullable=False, index=True)
    token = Column(VARCHAR(512), nullable=False, unique=True, index=True)
    ip_address = Column(VARCHAR(45), nullable=False)  # IPv6 compatible
    user_agent = Column(VARCHAR(500), nullable=True)
    created_at = Column(TIMESTAMP(timezone=True), default=datetime.now, nullable=False)
    last_activity = Column(TIMESTAMP(timezone=True), default=datetime.now, nullable=False)
    session_timeout = Column(TIMESTAMP(timezone=True), nullable=False)  # Inactivity timeout
    absolute_timeout = Column(TIMESTAMP(timezone=True), nullable=False)  # Absolute session timeout
    is_active = Column(BOOLEAN(), default=True, nullable=False, index=True)
    
    

class NotificationStatus(enum.Enum):
    PENDING = "PENDING"
    SENT = "SENT"
    FAILED = "FAILED"
    RETRY = "RETRY"
    EMAIL_RETRY = "EMAIL_RETRY"
    PUSH_RETRY = "PUSH_RETRY"
    EMAIL_SENT = "EMAIL_SENT"
    PUSH_SENT = "PUSH_SENT"


class NotificationType(enum.Enum):
    EMAIL = "EMAIL"
    PUSH = "PUSH"
    BOTH = "BOTH"
    
class EmailTemplateType(enum.Enum):
    WELCOME_EMAIL = "WELCOME_EMAIL"
    RESET_PASSWORD = "RESET_PASSWORD"
    PROPOSAL_RECEIVED = "PROPOSAL_RECEIVED"
    PROPOSAL_PROCESSED = "PROPOSAL_PROCESSED"


class NotificationQueue(Base):
    __tablename__ = 'notification_queue'
    __table_args__ = {'schema': 'intaris'}

    id = Column(BIGINT(), primary_key=True, nullable=False)
    subject = Column(VARCHAR(500), nullable=False)
    body = Column(Text, nullable=False)
    to_email = Column(VARCHAR())
    status = Column(SQLAlchemyEnum(NotificationStatus), nullable=False, default=NotificationStatus.PENDING)
    notification_type = Column(SQLAlchemyEnum(NotificationType), nullable=False)
    email_template_type = Column(SQLAlchemyEnum(EmailTemplateType))
    priority = Column(INTEGER(), default=5)
    attempts = Column(INTEGER(), default=0)
    max_attempts = Column(INTEGER(), default=3)
    error_message = Column(Text)
    created_at = Column(TIMESTAMP(timezone=True), default=datetime.now, nullable=False)
    scheduled_at = Column(TIMESTAMP(timezone=True))
    sent_at = Column(TIMESTAMP(timezone=True))
    user_id = Column(BIGINT(), nullable=False)
    tenant_id = Column(VARCHAR(255), nullable=False)
    data = Column(JSONB())
    





SCHEMA_NAME = "kontratar_global"

class Country(Base):

    __tablename__ = "countries"
    __table_args__ = {"schema": SCHEMA_NAME}

    id = Column(INTEGER(), primary_key=True, nullable=False)
    name = Column(VARCHAR(), nullable=False)
    iso3 = Column(VARCHAR(3))
    iso2 = Column(VARCHAR(2))
    numericCode = Column(VARCHAR(3))
    phoneCode = Column(VARCHAR())
    capital = Column(VARCHAR())
    currency = Column(VARCHAR())
    currencyName = Column(VARCHAR())
    currencySymbol = Column(VARCHAR())
    tld = Column(VARCHAR())
    native = Column(VARCHAR())
    region = Column(VARCHAR())
    subregion = Column(VARCHAR())
    latitude = Column(NUMERIC())
    longitude = Column(NUMERIC())
    emoji = Column(VARCHAR())
    emojiU = Column(VARCHAR())
    timezones = Column(JSONB())
    translations = Column(JSONB())
    wikiDataId = Column(VARCHAR())
    createdAt = Column(TIMESTAMP(timezone=True), default=datetime.now)
    updatedAt = Column(TIMESTAMP(timezone=True), default=datetime.now, onupdate=datetime.now)
    regionId = Column(INTEGER())
    subregionId = Column(INTEGER())


class State(Base):

    __tablename__ = "states"
    __table_args__ = {"schema": SCHEMA_NAME}

    id = Column(INTEGER(), primary_key=True, nullable=False)
    name = Column(VARCHAR(), nullable=False)
    countryCode = Column(VARCHAR(2))
    fipsCode = Column(VARCHAR())
    iso2 = Column(VARCHAR())
    type = Column(VARCHAR())
    latitude = Column(NUMERIC())
    longitude = Column(NUMERIC())
    wikiDataId = Column(VARCHAR())
    createdAt = Column(TIMESTAMP(timezone=True), default=datetime.now)
    updatedAt = Column(TIMESTAMP(timezone=True), default=datetime.now, onupdate=datetime.now)
    countryId = Column(INTEGER(), nullable=False)


class City(Base):

    __tablename__ = "cities"
    __table_args__ = {"schema": SCHEMA_NAME}

    id = Column(INTEGER(), primary_key=True, nullable=False)
    name = Column(VARCHAR(), nullable=False)
    stateCode = Column(VARCHAR(), nullable=False)
    countryCode = Column(VARCHAR(2))
    latitude = Column(NUMERIC())
    longitude = Column(NUMERIC())
    wikiDataId = Column(VARCHAR())
    createdAt = Column(TIMESTAMP(timezone=True), default=datetime.now)
    updatedAt = Column(TIMESTAMP(timezone=True), default=datetime.now, onupdate=datetime.now)
    stateId = Column(INTEGER(), nullable=False)
    countryId = Column(INTEGER(), nullable=False)


class Region(Base):
    __tablename__ = "regions"
    __table_args__ = {"schema": SCHEMA_NAME}

    id = Column(INTEGER(), primary_key=True, nullable=False)
    name = Column(VARCHAR(), nullable=False)
    translations = Column(JSONB())
    wikiDataId = Column(VARCHAR())
    createdAt = Column(TIMESTAMP(timezone=True), default=datetime.now)
    updatedAt = Column(TIMESTAMP(timezone=True), default=datetime.now, onupdate=datetime.now)


class SubscriptionStatus(enum.Enum):
    """Subscription status enumeration"""
    ACTIVE = "ACTIVE"
    CANCELED = "CANCELED"
    INCOMPLETE = "INCOMPLETE"
    INCOMPLETE_EXPIRED = "INCOMPLETE_EXPIRED"
    PAST_DUE = "PAST_DUE"
    TRIALING = "TRIALING"
    UNPAID = "UNPAID"


class StripeCustomer(Base, BaseModelMixin):
    """
    Stores Stripe customer information linked to users.
    This table tracks subscription status and Stripe customer IDs.
    """
    __tablename__ = 'stripe_customers'
    __table_args__ = {'schema': 'intaris'}

    id = Column(BIGINT(), primary_key=True, nullable=False)
    user_id = Column(BIGINT(), nullable=False, unique=True, index=True)  # Reference to Users table
    stripe_customer_id = Column(VARCHAR(255), nullable=False, unique=True, index=True)  # Stripe customer ID
    subscription_id = Column(VARCHAR(255), nullable=True)  # Stripe subscription ID
    subscription_status = Column(SQLAlchemyEnum(SubscriptionStatus), nullable=True)  # Current subscription status
    price_id = Column(VARCHAR(255), nullable=True)  # Stripe price ID
    current_period_start = Column(TIMESTAMP(timezone=True), nullable=True)  # Subscription period start
    current_period_end = Column(TIMESTAMP(timezone=True), nullable=True)  # Subscription period end
    cancel_at_period_end = Column(BOOLEAN, default=False, nullable=False)  # Whether subscription will cancel at period end
    created_at = Column(TIMESTAMP(timezone=True), default=datetime.now, nullable=False)
    updated_at = Column(TIMESTAMP(timezone=True), default=datetime.now, onupdate=datetime.now, nullable=False)



