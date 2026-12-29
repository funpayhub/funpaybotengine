from __future__ import annotations


__all__ = (
    'MoneyValue',
    'UserBadge',
    'UserPreview',
    'UserRating',
    'Achievement',
    'CurrentlyViewingOfferInfo',
    'RaiseOffersResponse',
    'DetailedUserBalance',
    'PaymentOption',
)

from datetime import datetime

from pydantic import BaseModel

from funpaybotengine.types.base import FunPayObject
from funpaybotengine.types.enums import Currency, BadgeType


class MoneyValue(FunPayObject, BaseModel):
    """Amount of money in some currency."""

    value: int | float
    """Amount of money."""

    character: str
    """Currency character, such as ``'$'``, ``'€'``, ``'₽'`` or ``'¤'``."""

    @property
    def currency(self) -> Currency:
        """Currency of the amount."""
        return Currency.from_character(self.character)


class UserBadge(FunPayObject, BaseModel):
    """User badge, such as the badge of the support or of a banned user."""

    text: str
    """Badge text."""

    css_class: str
    """
    Full CSS class of the badge.

    It may include additional modifiers, so the badge type should be checked with
    :attr:`~funpaybotengine.types.common.UserBadge.type`.
    """

    @property
    def type(self) -> BadgeType:
        """Badge type."""
        return BadgeType.from_css_class(self.css_class)


class UserPreview(FunPayObject, BaseModel):
    """User preview."""

    id: int
    """User ID."""

    username: str
    """Username."""

    online: bool
    """Whether the user is online."""

    banned: bool
    """Whether the user is banned."""

    status_text: str
    """Status text, such as the time when the user was last online."""

    avatar_url: str
    """URL of the user avatar."""


class UserRating(FunPayObject, BaseModel):
    """Full rating of a user."""

    stars: float | None
    """Average number of stars, if available."""

    reviews_amount: int
    """Number of reviews."""

    five_star_reviews_percentage: float
    """Percentage of five-star reviews."""

    four_star_reviews_percentage: float
    """Percentage of four-star reviews."""

    three_star_reviews_percentage: float
    """Percentage of three-star reviews."""

    two_star_reviews_percentage: float
    """Percentage of two-star reviews."""

    one_star_reviews_percentage: float
    """Percentage of one-star reviews."""


class Achievement(FunPayObject, BaseModel):
    """User achievement."""

    css_class: str
    """Full CSS class of the achievement."""

    text: str
    """Achievement text."""


class CurrentlyViewingOfferInfo(FunPayObject, BaseModel):
    """Offer that a user is currently viewing."""

    id: int | str | None
    """Offer ID."""

    title: str | None
    """Offer title."""


class RaiseOffersResponse(FunPayObject, BaseModel):
    """Result of :class:`~funpaybotengine.methods.RaiseOffers`."""

    error: bool
    """Whether an error occurred while raising the offers."""

    msg: str
    """Status message."""

    wait: int
    """Number of seconds until the next raise is available."""

    unlock_at: str
    """Time when the next raise is available, in the ISO 8601 format."""

    @property
    def unlock_at_datetime(self) -> datetime:
        """Time when the next raise is available, as a :class:`~datetime.datetime` object."""
        return datetime.fromisoformat(self.unlock_at)


class PaymentOption(FunPayObject):
    """Payment option of an offer."""

    id: str
    """Payment option ID."""

    title: str
    """Payment option title."""

    price: MoneyValue
    """Offer price for this payment option."""

    factors: list[float]
    """Purpose is unknown."""


class DetailedUserBalance(FunPayObject):
    """User balance in each currency."""

    total_rub: float
    """Total RUB balance."""

    withdrawable_rub: float
    """RUB balance available for withdrawal."""

    total_usd: float
    """Total USD balance."""

    withdrawable_usd: float
    """USD balance available for withdrawal."""

    total_eur: float
    """Total EUR balance."""

    withdrawable_eur: float
    """EUR balance available for withdrawal."""
