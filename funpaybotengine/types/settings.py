from __future__ import annotations


__all__ = ('Settings',)


from funpaybotengine.types.base import FunPayObject


class Settings(FunPayObject):
    """Account settings."""

    telegram_username: str | None
    """Username of the connected Telegram account."""

    telegram_notifications: bool
    """Whether Telegram notifications are enabled."""

    push_notifications: bool
    """Whether push notifications are enabled."""

    email_notifications: bool
    """Whether email notifications are enabled."""

    offers_hidden: bool | None
    """Whether the offers are hidden. Available only for sellers."""
