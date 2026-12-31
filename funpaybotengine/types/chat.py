from __future__ import annotations


__all__ = ('PrivateChatPreview', 'Chat', 'PrivateChatInfo')


from pydantic import BaseModel
from funpayparsers.parsers.utils import parse_date_string

from funpaybotengine.types.base import FunPayObject
from funpaybotengine.types.common import UserPreview, CurrentlyViewingOfferInfo
from funpaybotengine.types.messages import Message


class PrivateChatPreview(FunPayObject, BaseModel):
    """Private chat preview."""

    id: int
    """Chat ID."""

    name: str
    """Chat name."""

    is_unread: bool
    """Whether the chat has unread messages."""

    username: str
    """Username of the interlocutor."""

    avatar_url: str
    """URL of the interlocutor avatar."""

    last_message_id: int
    """ID of the last message."""

    last_read_message_id: int
    """ID of the last message read by the current user."""

    last_message_preview: str
    """
    Text of the last message, truncated to 250 characters.

    An image is replaced with a word in the page language, such as ``Image``.
    """

    last_message_time_text: str
    """
    Time of the last message.

    It is ``HH:MM`` for today, a word in the page language, such as ``Yesterday``, for yesterday
    and ``DD.MM`` for earlier days.
    """

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, PrivateChatPreview):
            return False
        return self.last_message_id == other.last_message_id


class Chat(FunPayObject, BaseModel):
    """Chat."""

    id: int | None
    """Chat ID. ``None`` if the request was anonymous."""

    name: str | None
    """Chat name. ``None`` only if the request was anonymous."""

    interlocutor: UserPreview | None
    """Interlocutor preview. Available only in private chats."""

    is_notifications_enabled: bool | None
    """Whether notifications are enabled. Available only in private chats."""

    is_blocked: bool | None
    """Whether the chat is blocked. Available only in private chats."""

    history: tuple[Message, ...]
    """Last messages of the chat, up to 50 in a private chat and up to 25 in a public one."""


class PrivateChatInfo(FunPayObject, BaseModel):
    """Information about the interlocutor in a private chat."""

    registration_date_text: str
    """Registration date of the interlocutor (as human-readable text)."""

    language: str | None
    """Language of the interlocutor. ``None`` unless the language is English."""

    currently_viewing_offer: CurrentlyViewingOfferInfo | None
    """Offer that the interlocutor is currently viewing."""

    @property
    def registration_timestamp(self) -> int:
        """Registration timestamp of the interlocutor. ``0`` if the date cannot be parsed."""
        try:
            return parse_date_string(self.registration_date_text)
        except ValueError:
            return 0
