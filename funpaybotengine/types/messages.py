from __future__ import annotations


__all__ = ('Message',)


from typing import TYPE_CHECKING, Any, Literal, overload
from io import BytesIO

from pydantic import BaseModel, PrivateAttr, ValidationInfo, field_validator
from funpayparsers.parsers.utils import parse_date_string

from funpaybotengine.types.base import FunPayObject
from funpaybotengine.types.enums import MessageType
from funpaybotengine.types.common import UserBadge


if TYPE_CHECKING:
    from funpaybotengine.client.bot import Bot
    from funpaybotengine.types.chat import Chat
    from funpaybotengine.types.pages.chat_page import ChatPage
    from funpaybotengine.types.pages.profile_page import ProfilePage


class MessageMeta(FunPayObject, BaseModel):
    """Message type and data mentioned in a system message."""

    type: MessageType = MessageType.NON_SYSTEM
    """Message type."""

    order_id: str | None = None
    """ID of the mentioned order."""

    order_desc: str | None = None
    """Description of the mentioned order."""

    seller_id: int | None = None
    """ID of the mentioned seller."""

    seller_username: str | None = None
    """Username of the mentioned seller."""

    buyer_id: int | None = None
    """ID of the mentioned buyer."""

    buyer_username: str | None = None
    """Username of the mentioned buyer."""

    admin_id: int | None = None
    """ID of the mentioned admin."""

    admin_username: str | None = None
    """Username of the mentioned admin."""


class Message(FunPayObject, BaseModel):
    """Message of a private or public chat."""

    id: int
    """Message ID."""

    is_heading: bool
    """
    Whether this is a heading message.

    FunPay shows the sender only in heading messages. The sender of any other message is the sender
    of the closest heading message before it.
    """

    sender_id: int | None
    """Sender ID."""

    sender_username: str | None
    """Sender username."""

    badge: UserBadge | None
    """Sender badge."""

    send_date_text: str | None
    """Message date (as human-readable text)."""

    text: str | None
    """Message text. ``None`` if the message contains an image."""

    image_url: str | None
    """URL of the image in the message. ``None`` if the message contains text."""

    chat_id: int | str | None
    """ID of the chat the message was sent to, if known."""

    chat_name: str | None
    """Name of the chat the message was sent to, if known."""

    meta: MessageMeta
    """Message type and mentioned data."""

    _chat_page: ChatPage | None = PrivateAttr(default=None)
    _sender_profile: ProfilePage | None = PrivateAttr(default=None)

    @property
    def chat_identifier(self) -> int | str | None:
        """Chat ID or, if it is unknown, the chat name."""
        return self.chat_id or self.chat_name

    @property
    def from_me(self) -> bool:
        """Whether the message was sent from the account of the bound bot."""
        if not self.bot:
            return False
        return self.bot.userid == self.sender_id

    @property
    def timestamp(self) -> int:  # todo: remove
        """Same as :attr:`~funpaybotengine.types.messages.Message.ts`."""
        return self.ts

    @property
    def ts(self) -> int:
        """Message timestamp. ``0`` if the date is unknown."""
        if not self.send_date_text:
            return 0
        return parse_date_string(self.send_date_text)

    @overload
    async def reply(
        self,
        text: str | None = None,
        image: str | BytesIO | int | None = None,
        enforce_whitespaces: bool = True,
        keep_chat_unread: Literal[False] = False,
    ) -> Message: ...

    @overload
    async def reply(
        self,
        text: str | None = None,
        image: str | BytesIO | int | None = None,
        enforce_whitespaces: bool = True,
        keep_chat_unread: Literal[True] = True,
    ) -> None: ...

    async def reply(
        self,
        text: str | None = None,
        image: str | BytesIO | int | None = None,
        enforce_whitespaces: bool = True,
        keep_chat_unread: Literal[True] | Literal[False] = False,
    ) -> Message | None:
        """
        Send a message to the chat of this message.

        Exactly one of ``text`` and ``image`` must be passed.

        :param text: Text of the message. Defaults to ``None``.
        :param image: Path to the image, :class:`~io.BytesIO` object with the image or image ID.
            Defaults to ``None``.
        :param enforce_whitespaces: Whether to keep the whitespaces that FunPay would remove.
            Defaults to ``True``.
        :param keep_chat_unread: Whether to keep the chat unread. Defaults to ``False``.
        :return: Sent message as a :class:`~funpaybotengine.types.messages.Message` object.
            ``None`` if ``keep_chat_unread`` is ``True``.
        """
        assert self.chat_identifier is not None, 'Unable to resolve chat identifier.'

        return await self.get_bound_bot().send_message(
            chat_id=self.chat_identifier,
            text=text,
            image=image,
            enforce_whitespaces=enforce_whitespaces,
            keep_chat_unread=keep_chat_unread,
        )

    async def chat(self, update: bool = False) -> Chat:
        """
        Get the chat of this message.

        :param update: Whether to request the chat page again if it is already saved. Defaults to
            ``False``.
        :return: :class:`~funpaybotengine.types.chat.Chat` object.
        """
        return (await self.chat_page(update=update)).chat  # type: ignore  # will have chat

    async def chat_page(self, update: bool = False) -> ChatPage:
        """
        Get the page of the chat of this message.

        :param update: Whether to request the chat page again if it is already saved. Defaults to
            ``False``.
        :return: :class:`~funpaybotengine.types.pages.chat_page.ChatPage` object.
        """
        assert self.chat_identifier is not None, 'Unable to resolve chat identifier.'

        if self._chat_page is not None and not update:
            return self._chat_page

        return await self.get_bound_bot().get_chat_page(
            chat_id=self.chat_identifier,
        )

    async def sender_profile_page(self, update: bool = False) -> ProfilePage:
        """
        Get the profile page of the sender.

        :param update: Whether to request the profile page again if it is already saved. Defaults
            to ``False``.
        :return: :class:`~funpaybotengine.types.pages.profile_page.ProfilePage` object.
        """
        assert self.sender_id is not None, 'Unable to resolve sender ID.'

        if self._sender_profile is not None and not update:
            return self._sender_profile

        return await self.get_bound_bot().get_profile_page(id=self.sender_id)

    async def is_sent_by_bot(self) -> bool:
        """
        Check whether the message was sent by the bound bot.

        Uses :meth:`~funpaybotengine.Bot.is_message_sent_by_bot`.

        :return: ``True`` if the message was sent by the bot, otherwise ``False``.
        """
        return await self.get_bound_bot().is_message_sent_by_bot(self)

    async def mark_as_sent_by_bot(self, bot: Bot | None = None, by_bot: bool = True) -> None:
        """
        Mark the message as sent or not sent by a bot.

        :param bot: Bot to save the mark in the storage of. If ``None``, the bound bot is used.
            Defaults to ``None``.
        :param by_bot: Whether the message was sent by the bot. Defaults to ``True``.
        """
        bot = bot or self.get_bound_bot()
        await bot.storage.mark_message_as_sent_by_bot(self.id, by_bot=by_bot)

    @field_validator('chat_id', mode='before')
    @classmethod
    def _get_chat_id_from_context(cls, value: Any, info: ValidationInfo) -> Any:
        if value is not None:
            return value

        return info.context.get('chat_id') if info.context else None

    @field_validator('chat_name', mode='before')
    @classmethod
    def _get_chat_name_from_context(cls, value: Any, info: ValidationInfo) -> Any:
        if value is not None:
            return value

        return info.context.get('chat_name') if info.context else None
