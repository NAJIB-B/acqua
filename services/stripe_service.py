"""
Stripe Service for handling payment and subscription operations
"""
import stripe
from typing import Optional, Dict, Any
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from shared_logging import get_service_logger

from models.models import StripeCustomer, Users, SubscriptionStatus
from config import settings

logger = get_service_logger("auth-service")


class StripeService:
    """Service for handling Stripe payment operations"""

    def __init__(self):
        """Initialize Stripe with API key"""
        stripe.api_key = settings.stripe_secret_key

    async def create_checkout_session(
        self,
        db: AsyncSession,
        user_id: int,
        lookup_key: str,
        success_url: str,
        cancel_url: str
    ) -> Dict[str, str]:
        """
        Create a Stripe checkout session for subscription.

        Args:
            db: Database session
            user_id: User ID to associate with the subscription
            lookup_key: Price lookup key for the subscription plan
            success_url: URL to redirect after successful payment
            cancel_url: URL to redirect if payment is cancelled

        Returns:
            Dictionary with session_id and url
        """
        try:
            # Get user information
            result = await db.execute(select(Users).where(Users.id == user_id))
            user = result.scalar_one_or_none()

            if not user:
                raise ValueError(f"User with ID {user_id} not found")

            # Get prices by lookup key
            prices = stripe.Price.list(
                lookup_keys=[lookup_key],
                expand=['data.product']
            )

            if not prices.data:
                raise ValueError(f"No price found for lookup key: {lookup_key}")

            price = prices.data[0]

            # Check if customer already exists
            result = await db.execute(
                select(StripeCustomer).where(StripeCustomer.user_id == user_id)
            )
            existing_customer = result.scalar_one_or_none()

            # Create checkout session
            session_params = {
                'mode': 'subscription',
                'line_items': [{
                    'price': price.id,
                    'quantity': 1,
                }],
                'success_url': success_url + "?session_id={CHECKOUT_SESSION_ID}",
                'cancel_url': cancel_url,
                'client_reference_id': str(user_id),  # Store user_id for webhook
                'customer_email': user.email,
            }

            # If customer already exists, use their Stripe customer ID
            if existing_customer:
                session_params['customer'] = existing_customer.stripe_customer_id
            else:
                # Let Stripe create a new customer
                session_params['customer_email'] = user.email

            session = stripe.checkout.Session.create(**session_params)

            logger.info(f"Created checkout session {session.id} for user {user_id}")

            return {
                'session_id': session.id,
                'url': session.url
            }

        except stripe.error.StripeError as e:
            logger.error(f"Stripe error creating checkout session: {str(e)}")
            raise ValueError(f"Failed to create checkout session: {str(e)}")
        except Exception as e:
            logger.error(f"Error creating checkout session: {str(e)}")
            raise

    async def create_customer_portal_session(
        self,
        db: AsyncSession,
        user_id: int,
        return_url: str
    ) -> Dict[str, str]:
        """
        Create a Stripe customer portal session.

        Args:
            db: Database session
            user_id: User ID
            return_url: URL to redirect after portal session

        Returns:
            Dictionary with portal url
        """
        try:
            # Get customer record
            result = await db.execute(
                select(StripeCustomer).where(StripeCustomer.user_id == user_id)
            )
            customer = result.scalar_one_or_none()

            if not customer:
                raise ValueError(f"No Stripe customer found for user {user_id}")

            # Create portal session
            session = stripe.billing_portal.Session.create(
                customer=customer.stripe_customer_id,
                return_url=return_url,
            )

            logger.info(f"Created customer portal session for user {user_id}")

            return {
                'url': session.url
            }

        except stripe.error.StripeError as e:
            logger.error(f"Stripe error creating portal session: {str(e)}")
            raise ValueError(f"Failed to create portal session: {str(e)}")
        except Exception as e:
            logger.error(f"Error creating portal session: {str(e)}")
            raise

    async def handle_checkout_completed(
        self,
        db: AsyncSession,
        session: Dict[str, Any]
    ) -> None:
        """
        Handle successful checkout session completion.

        Args:
            db: Database session
            session: Stripe checkout session object
        """
        try:
            # Extract data from session
            user_id = int(session.get('client_reference_id'))
            customer_id = session.get('customer')
            subscription_id = session.get('subscription')

            logger.info(f"Processing checkout completion for user {user_id}")

            # Get subscription details
            subscription = stripe.Subscription.retrieve(subscription_id)

            # Map Stripe status to our enum
            status_mapping = {
                'active': SubscriptionStatus.ACTIVE,
                'canceled': SubscriptionStatus.CANCELED,
                'incomplete': SubscriptionStatus.INCOMPLETE,
                'incomplete_expired': SubscriptionStatus.INCOMPLETE_EXPIRED,
                'past_due': SubscriptionStatus.PAST_DUE,
                'trialing': SubscriptionStatus.TRIALING,
                'unpaid': SubscriptionStatus.UNPAID,
            }

            subscription_status = status_mapping.get(
                subscription.status,
                SubscriptionStatus.ACTIVE
            )

            # Check if customer record exists
            result = await db.execute(
                select(StripeCustomer).where(StripeCustomer.user_id == user_id)
            )
            existing_customer = result.scalar_one_or_none()

            if existing_customer:
                # Update existing customer
                existing_customer.stripe_customer_id = customer_id
                existing_customer.subscription_id = subscription_id
                existing_customer.subscription_status = subscription_status
                existing_customer.price_id = subscription.items.data[0].price.id
                existing_customer.current_period_start = datetime.fromtimestamp(
                    subscription.current_period_start, tz=timezone.utc
                )
                existing_customer.current_period_end = datetime.fromtimestamp(
                    subscription.current_period_end, tz=timezone.utc
                )
                existing_customer.cancel_at_period_end = subscription.cancel_at_period_end
                existing_customer.updated_at = datetime.now(timezone.utc)

                logger.info(f"Updated existing customer record for user {user_id}")
            else:
                # Create new customer record
                new_customer = StripeCustomer(
                    user_id=user_id,
                    stripe_customer_id=customer_id,
                    subscription_id=subscription_id,
                    subscription_status=subscription_status,
                    price_id=subscription.items.data[0].price.id,
                    current_period_start=datetime.fromtimestamp(
                        subscription.current_period_start, tz=timezone.utc
                    ),
                    current_period_end=datetime.fromtimestamp(
                        subscription.current_period_end, tz=timezone.utc
                    ),
                    cancel_at_period_end=subscription.cancel_at_period_end,
                )
                db.add(new_customer)

                logger.info(f"Created new customer record for user {user_id}")

            await db.commit()

        except Exception as e:
            logger.error(f"Error handling checkout completion: {str(e)}")
            await db.rollback()
            raise

    async def handle_subscription_updated(
        self,
        db: AsyncSession,
        subscription: Dict[str, Any]
    ) -> None:
        """
        Handle subscription update events.

        Args:
            db: Database session
            subscription: Stripe subscription object
        """
        try:
            customer_id = subscription.get('customer')

            # Find customer by Stripe customer ID
            result = await db.execute(
                select(StripeCustomer).where(
                    StripeCustomer.stripe_customer_id == customer_id
                )
            )
            customer = result.scalar_one_or_none()

            if not customer:
                logger.warning(f"No customer found for Stripe customer {customer_id}")
                return

            # Map Stripe status to our enum
            status_mapping = {
                'active': SubscriptionStatus.ACTIVE,
                'canceled': SubscriptionStatus.CANCELED,
                'incomplete': SubscriptionStatus.INCOMPLETE,
                'incomplete_expired': SubscriptionStatus.INCOMPLETE_EXPIRED,
                'past_due': SubscriptionStatus.PAST_DUE,
                'trialing': SubscriptionStatus.TRIALING,
                'unpaid': SubscriptionStatus.UNPAID,
            }

            subscription_status = status_mapping.get(
                subscription.get('status'),
                SubscriptionStatus.ACTIVE
            )

            # Update customer record
            customer.subscription_id = subscription.get('id')
            customer.subscription_status = subscription_status
            customer.price_id = subscription['items']['data'][0]['price']['id']
            customer.current_period_start = datetime.fromtimestamp(
                subscription.get('current_period_start'), tz=timezone.utc
            )
            customer.current_period_end = datetime.fromtimestamp(
                subscription.get('current_period_end'), tz=timezone.utc
            )
            customer.cancel_at_period_end = subscription.get('cancel_at_period_end', False)
            customer.updated_at = datetime.now(timezone.utc)

            await db.commit()

            logger.info(f"Updated subscription for customer {customer_id}")

        except Exception as e:
            logger.error(f"Error handling subscription update: {str(e)}")
            await db.rollback()
            raise

    async def get_subscription_status(
        self,
        db: AsyncSession,
        user_id: int
    ) -> Optional[StripeCustomer]:
        """
        Get subscription status for a user.

        Args:
            db: Database session
            user_id: User ID

        Returns:
            StripeCustomer object or None
        """
        try:
            result = await db.execute(
                select(StripeCustomer).where(StripeCustomer.user_id == user_id)
            )
            return result.scalar_one_or_none()

        except Exception as e:
            logger.error(f"Error getting subscription status: {str(e)}")
            raise

    async def verify_payment(
        self,
        session_id: str
    ) -> Dict[str, Any]:
        """
        Verify a payment by retrieving the checkout session from Stripe.

        Args:
            session_id: Stripe checkout session ID

        Returns:
            Dictionary with payment verification details
        """
        try:
            # Retrieve the checkout session from Stripe
            session = stripe.checkout.Session.retrieve(session_id)

            logger.info(f"Retrieved checkout session {session_id}")

            # Map payment status
            payment_status = session.payment_status  # 'paid', 'unpaid', 'no_payment_required'

            # Get subscription details if available
            subscription_id = session.subscription
            subscription_details = None

            if subscription_id:
                subscription = stripe.Subscription.retrieve(subscription_id)
                subscription_details = {
                    'id': subscription.id,
                    'status': subscription.status,
                    'current_period_start': subscription.current_period_start,
                    'current_period_end': subscription.current_period_end,
                    'cancel_at_period_end': subscription.cancel_at_period_end,
                }

            return {
                'session_id': session.id,
                'payment_status': payment_status,
                'customer_id': session.customer,
                'customer_email': session.customer_details.email if session.customer_details else None,
                'amount_total': session.amount_total,
                'currency': session.currency,
                'subscription': subscription_details,
                'client_reference_id': session.client_reference_id,
                'status': session.status,  # 'complete', 'expired', 'open'
            }

        except stripe.error.StripeError as e:
            logger.error(f"Stripe error verifying payment: {str(e)}")
            raise ValueError(f"Failed to verify payment: {str(e)}")
        except Exception as e:
            logger.error(f"Error verifying payment: {str(e)}")
            raise


# Create singleton instance
stripe_service = StripeService()

