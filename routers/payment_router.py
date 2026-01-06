"""
Payment Router for Stripe Integration
Handles checkout sessions, customer portal, and webhooks
"""
import stripe
from fastapi import APIRouter, Depends, HTTPException, status, Request, Header
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional
from shared_logging import get_service_logger

from database import get_intaris_db
from config import settings
from dependencies import get_current_user
from services.stripe_service import stripe_service
from schemas.payment_schemas import (
    CreateCheckoutSessionRequest,
    CreateCheckoutSessionResponse,
    CreateCustomerPortalRequest,
    CreateCustomerPortalResponse,
    SubscriptionStatusResponse,
    SubscriptionInfo,
    VerifyPaymentResponse,
    SubscriptionDetails,
)
from config import settings

logger = get_service_logger("auth-service")

router = APIRouter(prefix="/auth/payments", tags=["payments"])


@router.post("/create-checkout-session", response_model=CreateCheckoutSessionResponse)
async def create_checkout_session(
    request: CreateCheckoutSessionRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_intaris_db),
):
    """
    Create a Stripe checkout session for subscription.
    
    The frontend will call this endpoint with:
    - lookup_key: The price lookup key for the subscription plan
    - success_url: URL to redirect to after successful payment
    - cancel_url: URL to redirect to if payment is cancelled
    
    Returns a session_id and url to redirect the user to Stripe checkout.
    """
    try:
        user_id = current_user["id"]
        
        logger.info(f"Creating checkout session for user {user_id} with lookup_key {request.lookup_key}")
        
        success_url = settings.payment_success_url
        cancel_url = settings.payment_cancel_url
        
        result = await stripe_service.create_checkout_session(
            db=db,
            user_id=user_id,
            lookup_key=request.lookup_key,
            success_url=success_url,
            cancel_url=cancel_url,
        )
        
        return CreateCheckoutSessionResponse(
            session_id=result['session_id'],
            url=result['url']
        )
        
    except ValueError as e:
        logger.error(f"Validation error creating checkout session: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error creating checkout session: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create checkout session"
        )


@router.post("/create-customer-portal-session", response_model=CreateCustomerPortalResponse)
async def create_customer_portal_session(
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_intaris_db),
):
    """
    Create a Stripe customer portal session.
    
    The customer portal allows users to:
    - Update payment methods
    - View billing history
    - Cancel or update subscriptions
    
    Returns a url to redirect the user to the Stripe customer portal.
    """
    try:
        user_id = current_user["id"]
        
        logger.info(f"Creating customer portal session for user {user_id}")
        
        return_url = settings.return_url
        
        
        
        result = await stripe_service.create_customer_portal_session(
            db=db,
            user_id=user_id,
            return_url=return_url,
        )
        
        return CreateCustomerPortalResponse(url=result['url'])
        
    except ValueError as e:
        logger.error(f"Validation error creating portal session: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error creating portal session: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create customer portal session"
        )


@router.post("/webhook")
async def stripe_webhook(
    request: Request,
    db: AsyncSession = Depends(get_intaris_db),
    stripe_signature: Optional[str] = Header(None, alias="stripe-signature"),
):
    """
    Stripe webhook endpoint.
    
    This endpoint receives events from Stripe when:
    - A checkout session is completed
    - A subscription is created, updated, or deleted
    - Payment succeeds or fails
    
    Stripe will send a signature in the stripe-signature header for verification.
    """
    try:
        # Get the raw body
        payload = await request.body()
        
        # Verify webhook signature
        try:
            event = stripe.Webhook.construct_event(
                payload,
                stripe_signature,
                settings.stripe_webhook_secret
            )
        except ValueError as e:
            # Invalid payload
            logger.error(f"Invalid webhook payload: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid payload"
            )
        except stripe.error.SignatureVerificationError as e:
            # Invalid signature
            logger.error(f"Invalid webhook signature: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid signature"
            )
        
        # Handle the event
        event_type = event['type']
        event_data = event['data']['object']
        
        logger.info(f"Received webhook event: {event_type}")
        
        if event_type == 'checkout.session.completed':
            # Handle successful checkout
            await stripe_service.handle_checkout_completed(db, event_data)
            logger.info(f"Processed checkout.session.completed event")
            
        elif event_type == 'customer.subscription.created':
            # Handle subscription creation
            await stripe_service.handle_subscription_updated(db, event_data)
            logger.info(f"Processed customer.subscription.created event")
            
        elif event_type == 'customer.subscription.updated':
            # Handle subscription update
            await stripe_service.handle_subscription_updated(db, event_data)
            logger.info(f"Processed customer.subscription.updated event")
            
        elif event_type == 'customer.subscription.deleted':
            # Handle subscription deletion
            await stripe_service.handle_subscription_updated(db, event_data)
            logger.info(f"Processed customer.subscription.deleted event")
            
        else:
            logger.info(f"Unhandled event type: {event_type}")
        
        return {"status": "success"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing webhook: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to process webhook"
        )


@router.get("/verify-payment", response_model=VerifyPaymentResponse)
async def verify_payment(
    session_id: str,
):
    """
    Verify a payment by retrieving the checkout session from Stripe.

    The frontend calls this endpoint with the session_id query parameter
    to verify the payment status after being redirected from Stripe checkout.

    Args:
        session_id: The Stripe checkout session ID (passed as query parameter)

    Returns:
        Payment verification details including payment status, customer info, and subscription details
    """
    try:
        logger.info(f"Verifying payment for session {session_id}")

        result = await stripe_service.verify_payment(session_id)

        # Convert subscription details to schema if present
        subscription_details = None
        if result.get('subscription'):
            subscription_details = SubscriptionDetails(**result['subscription'])

        return VerifyPaymentResponse(
            session_id=result['session_id'],
            payment_status=result['payment_status'],
            status=result['status'],
            customer_email=result.get('customer_email'),
            customer_id=result.get('customer_id'),
            subscription=subscription_details,
            amount_total=result.get('amount_total'),
            currency=result.get('currency'),
            client_reference_id=result.get('client_reference_id'),
        )

    except ValueError as e:
        logger.error(f"Validation error verifying payment: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error verifying payment: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to verify payment"
        )


@router.get("/subscription-status", response_model=SubscriptionStatusResponse)
async def get_subscription_status(
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_intaris_db),
):
    """
    Get the current user's subscription status.

    Returns information about the user's active subscription, if any.
    """
    try:
        user_id = current_user["id"]

        logger.info(f"Getting subscription status for user {user_id}")

        customer = await stripe_service.get_subscription_status(db, user_id)

        if not customer:
            return SubscriptionStatusResponse(
                has_subscription=False,
                subscription_info=None
            )

        subscription_info = SubscriptionInfo(
            user_id=customer.user_id,
            stripe_customer_id=customer.stripe_customer_id,
            subscription_id=customer.subscription_id,
            subscription_status=customer.subscription_status.value if customer.subscription_status else None,
            price_id=customer.price_id,
            current_period_start=customer.current_period_start,
            current_period_end=customer.current_period_end,
            cancel_at_period_end=customer.cancel_at_period_end,
            created_at=customer.created_at,
            updated_at=customer.updated_at,
        )

        return SubscriptionStatusResponse(
            has_subscription=True,
            subscription_info=subscription_info
        )

    except Exception as e:
        logger.error(f"Error getting subscription status: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get subscription status"
        )

