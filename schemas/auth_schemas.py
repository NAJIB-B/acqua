from uuid import UUID
from pydantic import BaseModel, EmailStr, validator, Field
from typing import Any, Dict, Optional, List
from datetime import datetime
from uuid import UUID
import enum
import re
from utils.input_validation import validate_name, validate_phone

class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class LoginResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: dict

class RefreshTokenRequest(BaseModel):
    refresh_token: str


class RefreshTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    
class ForgotPasswordRequest(BaseModel):
    email: str
    
class ResetPasswordRequest(BaseModel):
    token: str
    password: str

    @validator('password')
    def validate_password(cls, v):
        """Validate password strength"""
        if len(v) < 12:
            raise ValueError('Password must be at least 12 characters long')

        if not re.search(r'[A-Z]', v):
            raise ValueError('Password must contain at least one uppercase letter')

        if not re.search(r'[a-z]', v):
            raise ValueError('Password must contain at least one lowercase letter')

        if not re.search(r'[0-9]', v):
            raise ValueError('Password must contain at least one digit')

        if not re.search(r'[!@#$%^&*()_+\-=\[\]{};:\'",.<>?/\\|`~]', v):
            raise ValueError('Password must contain at least one special character (!@#$%^&*)')

        return v

class UpdatePasswordRequest(BaseModel):
    old_password: str
    new_password: str

    @validator('new_password')
    def validate_new_password(cls, v):
        """Validate password strength"""
        if len(v) < 12:
            raise ValueError('Password must be at least 12 characters long')

        if not re.search(r'[A-Z]', v):
            raise ValueError('Password must contain at least one uppercase letter')

        if not re.search(r'[a-z]', v):
            raise ValueError('Password must contain at least one lowercase letter')

        if not re.search(r'[0-9]', v):
            raise ValueError('Password must contain at least one digit')

        if not re.search(r'[!@#$%^&*()_+\-=\[\]{};:\'",.<>?/\\|`~]', v):
            raise ValueError('Password must contain at least one special character (!@#$%^&*)')

        return v

class UserCreate(BaseModel):
    email: EmailStr
    password: Optional[str] = ''
    firstname: str
    lastname: str
    # name: Optional[str] = None
    primaryphoneno: Optional[str] = None
    tenant_id: str
    role_ids: Optional[List[int]] = []

    @validator('password')
    def validate_password(cls, v):
        """Validate password strength"""
        if not v:  # Allow empty for now, but enforce on update
            return v

        if len(v) < 12:
            raise ValueError('Password must be at least 12 characters long')

        if not re.search(r'[A-Z]', v):
            raise ValueError('Password must contain at least one uppercase letter')

        if not re.search(r'[a-z]', v):
            raise ValueError('Password must contain at least one lowercase letter')

        if not re.search(r'[0-9]', v):
            raise ValueError('Password must contain at least one digit')

        if not re.search(r'[!@#$%^&*()_+\-=\[\]{};:\'",.<>?/\\|`~]', v):
            raise ValueError('Password must contain at least one special character (!@#$%^&*)')

        return v

    @validator('firstname', 'lastname')
    def validate_names(cls, v):
        """Sanitize and validate names"""
        if not v:
            return v

        # Use centralized validation
        return validate_name(v)

class UserUpdate(BaseModel):
    firstname: Optional[str] = None
    lastname: Optional[str] = None
    name: Optional[str] = None
    primaryphoneno: Optional[str] = None
    addressline: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    country: Optional[str] = None
    postcode: Optional[str] = None
    language: Optional[str] = None
    status: Optional[int] = None


class UserResponse(BaseModel):
    id: int
    email: str
    firstname: Optional[str] = None
    lastname: Optional[str] = None
    name: Optional[str] = None
    primaryphoneno: Optional[str] = None
    is_active_user: bool
    tenant_id: str
    status: int
    created_at: Optional[datetime] = None
    lastlogindate: Optional[datetime] = None
    roles: List[dict] = []
    permissions: List[dict] = []


class RoleCreate(BaseModel):
    name: str
    description: Optional[str] = None
    tenant_id: str
    privilege_ids: Optional[List[int]] = []

class RoleUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    status: Optional[int] = None
    privilege_ids: Optional[List[int]] = None

class RoleResponse(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    tenant_id: str
    status: int
    createddate: Optional[datetime] = None
    privileges: List[dict] = []

class PrivilegeCreate(BaseModel):
    name: str
    description: Optional[str] = None
    type: Optional[str] = None

class PrivilegeUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    type: Optional[str] = None
    status: Optional[int] = None

class PrivilegeResponse(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    type: Optional[str] = None
    status: int
    createddate: Optional[datetime] = None



class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str

    @validator('new_password')
    def validate_new_password(cls, v):
        """Validate password strength"""
        if len(v) < 12:
            raise ValueError('Password must be at least 12 characters long')

        if not re.search(r'[A-Z]', v):
            raise ValueError('Password must contain at least one uppercase letter')

        if not re.search(r'[a-z]', v):
            raise ValueError('Password must contain at least one lowercase letter')

        if not re.search(r'[0-9]', v):
            raise ValueError('Password must contain at least one digit')

        if not re.search(r'[!@#$%^&*()_+\-=\[\]{};:\'",.<>?/\\|`~]', v):
            raise ValueError('Password must contain at least one special character (!@#$%^&*)')

        return v

# Tenant Schemas
class TenantCreate(BaseModel):
    """
    Schema for creating a new Tenant and its associated primary admin user.
    """
    # --- Tenant Details ---
    name: str = Field(..., description="The name of the company/tenant organization.")
    email: EmailStr = Field(..., description="Official company email address.")
    industry: Optional[str] = Field(None, description="Industry of the company (optional).")

    # --- Primary Admin User Details (for auto-creation) ---
    admin_firstname: str = Field(..., description="First name of the primary administrator for this tenant.")
    admin_lastname: str = Field(..., description="Last name of the primary administrator for this tenant.")
    admin_email: EmailStr = Field(..., description="Email address of the primary administrator.")
    admin_password: str = Field(..., min_length=8, description="Password for the primary administrator user.")
    admin_phone: Optional[str] = Field(None, description="Primary phone number for the administrator.")


class TenantUpdate(BaseModel):
    name: Optional[str] = Field(None, description="The name of the company/tenant organization.")
    email: Optional[EmailStr] = Field(None, description="Official company email address.")
    industry: Optional[str] = Field(None, description="Industry of the company.")


class TenantResponse(BaseModel):
    id: UUID
    name: str
    email: str
    industry: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

# Role Schemas
class RoleCreate(BaseModel):
    name: str
    description: Optional[str] = None
    privilege_ids: Optional[List[int]] = []

class RoleUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None

class RoleResponse(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    tenant_id: str
    status: int
    createddate: Optional[datetime] = None
    lastupdateddate: Optional[datetime] = None
    privileges: Optional[List[dict]] = []

    class Config:
        from_attributes = True

# Privilege Schemas
class PrivilegeCreate(BaseModel):
    name: str
    description: Optional[str] = None
    type: Optional[str] = None

class PrivilegeUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    type: Optional[str] = None

class PrivilegeResponse(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    type: Optional[str] = None
    status: int
    createddate: Optional[datetime] = None
    lastupdateddate: Optional[datetime] = None

    class Config:
        from_attributes = True

# Role Assignment Schemas
class UserRoleAssignment(BaseModel):
    user_id: int
    role_ids: List[int]

class RolePrivilegeAssignment(BaseModel):
    role_id: int
    privilege_ids: List[int]
    
class CountryResponse(BaseModel):
    id: int
    name: str
    
    class Config:
        from_attributes = True
    
class StateResponse(BaseModel):
    id: int
    name: str
    
    class Config:
        from_attributes = True
    
class CityResponse(BaseModel):
    id: int
    name: str
    class Config:
        from_attributes = True

class NotificationType(enum.Enum):
    EMAIL = "EMAIL"
    PUSH = "PUSH"
    BOTH = "BOTH"
    
class EmailTemplateType(enum.Enum):
    WELCOME_EMAIL = "WELCOME_EMAIL"
    RESET_PASSWORD = "RESET_PASSWORD"
    
class NotificationQueueRequest(BaseModel):
    subject: str
    body: str
    notification_type: NotificationType
    tenant_id: str
    user_id: int

    to_email: Optional[str] = None 
    email_template_type: Optional[EmailTemplateType] = None
    priority: int = 5
    max_attempts: int = 3
    data: Optional[Dict[str, Any]] = None
    scheduled_at: Optional[datetime] = None
    
class NotificationPreferenceCreate(BaseModel):
    email: bool
    push: bool
    daily_deadline_remainder: bool
    weekly_summary_report: bool

class NotificationPreferenceUpdate(BaseModel):
    email: Optional[bool] = None
    push: Optional[bool] = None
    daily_deadline_remainder: Optional[bool] = None
    weekly_summary_report: Optional[bool] = None




class NotificationPreferenceResponse(BaseModel):
    id: int
    email: bool
    push: bool
    daily_deadline_remainder: bool
    weekly_summary_report: bool
    user_id: int
    createddate: datetime
    lastupdateddate: datetime
    
    class Config:
        from_attributes = True
        
        
class ReadNotificatonRequest(BaseModel):
    notification_id: int
    
class ReadMultipleNotificationsRequest(BaseModel):
    notification_ids: List[int]
    
class NotificationResponse(BaseModel):
    id: int
    user_id: int
    tenant_id: str
    title: str
    message: str
    is_read: bool
    link: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True
        
