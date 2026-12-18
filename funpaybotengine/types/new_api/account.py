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
    small_url: str
    large_url: str


class AccountSession(FunPayObject):
    csrf_token: str
    logout_url: str


class AccountBan(FunPayObject):
    reason: str | None = None
    comment: str | None = None
    expires_at: Annotated[
        datetime | None, BeforeValidator(deserialize_date), PlainSerializer(serialize_datetime)
    ] = None
    """``None`` means a permanent ban."""


class AccountBalance(FunPayObject):
    amount: float


class AccountDeal(FunPayObject):
    balances: dict[str, AccountBalance] = Field(default_factory=dict)
    """Deals balance, by currency code. Only RUB has been seen."""


class Account(FunPayObject):
    user_id: int
    username: str
    avatar: AccountAvatar | None = None
    locale: str
    created_at: Annotated[
        datetime, BeforeValidator(deserialize_date), PlainSerializer(serialize_datetime)
    ]
    rating: int | None = None
    review_count: int
    currency: str
    is_seller: bool
    balances: dict[str, AccountBalance] = Field(default_factory=dict)
    deal: AccountDeal
    banned: bool
    ban: AccountBan | None = None
    session: AccountSession

    @property
    def currency_enum(self) -> Currency:
        try:
            return Currency[self.currency.upper()]
        except KeyError:
            return Currency.UNKNOWN


class GetAccountAPIResponse(FunPayObject):
    status: str
    data: Account
