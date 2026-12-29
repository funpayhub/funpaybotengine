from __future__ import annotations


__all__ = [
    'AccountAvatar',
    'AccountSession',
    'AccountBan',
    'AccountBalance',
    'AccountDeal',
    'Account',
    'GetAccountAPIResponse',
]


from typing import Annotated
from datetime import datetime

from pydantic import Field, BeforeValidator, PlainSerializer
from funpayparsers.types import Currency

from ..base import FunPayObject
from ._utils import deserialize_date, serialize_datetime


class AccountAvatar(FunPayObject):
    """Avatar of an account."""

    small_url: str
    """URL of the small avatar."""

    large_url: str
    """URL of the large avatar."""


class AccountSession(FunPayObject):
    """Session of an account."""

    csrf_token: str
    """CSRF token."""

    logout_url: str
    """URL to log out of the account."""


class AccountBan(FunPayObject):
    """Ban of an account."""

    reason: str | None = None
    """Ban reason."""

    comment: str | None = None
    """Comment on the ban."""

    expires_at: Annotated[
        datetime | None, BeforeValidator(deserialize_date), PlainSerializer(serialize_datetime)
    ] = None
    """Time when the ban expires. ``None`` means a permanent ban."""


class AccountBalance(FunPayObject):
    """Balance in one currency."""

    amount: float
    """Amount of money."""


class AccountDeal(FunPayObject):
    """Deals balance of an account."""

    balances: dict[str, AccountBalance] = Field(default_factory=dict)
    """Balances by currency code. Only RUB has been seen."""


class Account(FunPayObject):
    """Account data."""

    user_id: int
    """User ID."""

    username: str
    """Username."""

    avatar: AccountAvatar | None = None
    """Avatar of the account, if any."""

    locale: str
    """Locale of the account."""

    created_at: Annotated[
        datetime, BeforeValidator(deserialize_date), PlainSerializer(serialize_datetime)
    ]
    """Time when the account was created."""

    rating: int | None = None
    """Rating of the account, if any."""

    review_count: int
    """Number of reviews."""

    currency: str
    """Currency code of the account."""

    is_seller: bool
    """Whether the account is a seller."""

    balances: dict[str, AccountBalance] = Field(default_factory=dict)
    """Balances by currency code."""

    deal: AccountDeal
    """Deals balance."""

    banned: bool
    """Whether the account is banned."""

    ban: AccountBan | None = None
    """Ban of the account, if any."""

    session: AccountSession
    """Session of the account."""

    @property
    def currency_enum(self) -> Currency:
        """Currency of the account as a :class:`~funpaybotengine.types.enums.Currency` object."""
        try:
            return Currency[self.currency.upper()]
        except KeyError:
            return Currency.UNKNOWN


class GetAccountAPIResponse(FunPayObject):
    """Result of :class:`~funpaybotengine.methods.new_api.GetAccount`."""

    status: str
    """Response status."""

    data: Account
    """Account data."""
