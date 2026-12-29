from __future__ import annotations


__all__ = ('OfferPage',)


from funpaybotengine.types.chat import Chat
from funpaybotengine.types.common import PaymentOption, DetailedUserBalance
from funpaybotengine.types.pages.base import FunPayPage


class OfferPage(FunPayPage):
    """Offer page (``https://funpay.com/<lots/chips>/offer?id=<offer_id>``)."""

    subcategory_full_name: str
    """Full name of the subcategory."""

    auto_delivery: bool
    """Whether auto delivery is enabled."""

    fields: dict[str, str]
    """Values of the offer parameters by parameter name."""

    chat: Chat
    """Chat with the seller."""

    payment_options: dict[str, PaymentOption]
    """Payment options by ID."""

    user_balance: DetailedUserBalance  # user_balance available even on anonymous pages
    """Balance of the current user."""
