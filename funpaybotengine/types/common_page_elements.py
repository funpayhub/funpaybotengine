from __future__ import annotations


__all__ = ('AppData', 'WebPush', 'PageHeader')


from pydantic import BaseModel

from funpaybotengine.types.base import FunPayObject
from funpaybotengine.types.enums import Currency, Language
from funpaybotengine.types.common import MoneyValue


class WebPush(FunPayObject, BaseModel):
    """WebPush settings from the app data."""

    app: str
    """App ID."""

    enabled: bool | None
    """Whether WebPush is enabled."""

    hwid_required: bool | None
    """Whether HWID is required."""


class AppData(FunPayObject, BaseModel):
    """App data of a FunPay page."""

    locale: Language
    """Locale of the current user."""

    csrf_token: str
    """CSRF token."""

    user_id: int | None
    """ID of the current user."""

    webpush: WebPush | None
    """WebPush settings."""


class PageHeader(FunPayObject, BaseModel):
    """
    Header of a FunPay page.

    All fields that may be ``None`` are ``None`` if the request was anonymous.
    """

    user_id: int | None
    """ID of the current user."""

    username: str | None
    """Username of the current user."""

    avatar_url: str | None
    """URL of the current user avatar."""

    language: Language
    """Page language."""

    currency: Currency
    """Page currency."""

    purchases: int | None
    """Number of active purchases. ``None`` if the page does not show it."""

    sales: int | None
    """Number of active sales. ``None`` if the page does not show it."""

    chats: int | None
    """Number of unread chats. ``None`` if the page does not show it."""

    balance: MoneyValue | None
    """Balance of the current user."""

    sales_available: bool
    """Whether the page shows the number of active sales."""

    logout_token: str | None
    """Logout token. Used by :class:`~funpaybotengine.methods.Logout`."""
