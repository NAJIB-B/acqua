"""
Payment and Subscription Schemas for Stripe Integration
"""
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


# ============================================================================
# Checkout Session Schemas
# ============================================================================

class CreateCheckoutSessionRequest(BaseModel):
    """Request schema for creating a Stripe checkout session"""
    lookup_key: str = Field(..., description="Price lookup key to identify the subscription plan")
    success_url: str = Field(..., description="URL to redirect to after successful payment")
    cancel_url: str = Field(..., description="URL to redirect to if payment is cancelled")



class CreateCheckoutSessionResponse(BaseModel):
    """Response schema for checkout session creation"""
    session_id: str = Field(..., description="Stripe checkout session ID")
    url: str = Field(..., description="URL to redirect user to Stripe checkout")


# ============================================================================
# Customer Portal Schemas
# ============================================================================


class CreateCustomerPortalResponse(BaseModel):
    """Response schema for customer portal session creation"""
    url: str = Field(..., description="URL to redirect user to Stripe customer portal")


# ============================================================================
# Webhook Schemas
# ============================================================================

class StripeWebhookEvent(BaseModel):
    """Schema for Stripe webhook events"""
    id: str
    type: str
    data: dict


# ============================================================================
# Subscription Info Schemas
# ============================================================================

class SubscriptionInfo(BaseModel):
    """Schema for subscription information"""
    user_id: int
    stripe_customer_id: str
    subscription_id: Optional[str] = None
    subscription_status: Optional[str] = None
    price_id: Optional[str] = None
    current_period_start: Optional[datetime] = None
    current_period_end: Optional[datetime] = None
    cancel_at_period_end: bool = False
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class SubscriptionStatusResponse(BaseModel):
    """Response schema for subscription status"""
    has_subscription: bool
    subscription_info: Optional[SubscriptionInfo] = None


# ============================================================================
# Payment Verification Schemas
# ============================================================================

class SubscriptionDetails(BaseModel):
    """Schema for subscription details in payment verification"""
    id: str
    status: str
    current_period_start: int
    current_period_end: int
    cancel_at_period_end: bool


class VerifyPaymentResponse(BaseModel):
    """Response schema for payment verification"""
    session_id: str
    payment_status: str  # 'paid', 'unpaid', 'no_payment_required'
    status: str  # 'complete', 'expired', 'open'
    customer_email: Optional[str] = None
    customer_id: Optional[str] = None
    subscription: Optional[SubscriptionDetails] = None
    amount_total: Optional[int] = None  # Amount in cents
    currency: Optional[str] = None
    client_reference_id: Optional[str] = None  # The user_id we passed

