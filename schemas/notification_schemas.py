from datetime import datetime
from typing import Any, Dict, Optional
from pydantic import BaseModel

from models.models import NotificationType, NotificationStatus, EmailTemplateType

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

    

class NotificationQueueResponse(BaseModel):
    id: int
    subject: str
    body: str
    status: NotificationStatus
    notification_type: NotificationType
    tenant_id: str
    user_id: int
    tenant_id: str
    
    to_email: Optional[str] = None

    priority: int
    attempts: int
    max_attempts: int
    error_message: Optional[str] = None
    created_at: datetime
    scheduled_at: Optional[datetime] = None
    sent_at: Optional[datetime] = None
    
    
    class Config:
  
        from_attributes = True
        
class SavePushSubscriptionRequest(BaseModel):
    endpoint: str
    p256dh: str
    auth: str
    user_id: int
    
class SavePushSubscriptionResponse(BaseModel):
    id: int
    endpoint: str
    p256dh: str
    auth: str
    user_id: int
    created_at: datetime
    
    class Config:
        from_attributes = True


class ProposalReceivedRequest(BaseModel):
    to_email: str
    tenant_id: str
    user_id: int
    company_name: str
    solicitation_id: str


class ProposalProcessedRequest(BaseModel):
    to_email: str
    tenant_id: str
    user_id: int
    company_name: str
    solicitation_id: str
    is_successful: bool


class SendTemplatedEmailRequest(BaseModel):
    to_email: str
    tenant_id: str
    user_id: int
    email_template_type: EmailTemplateType
    data: Dict[str, Any]