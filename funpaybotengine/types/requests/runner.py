from __future__ import annotations


__all__ = (
    'RequestableObject',
    'OrdersCountersRequestObject',
    'ChatCounterRequestObject',
    'ChatBookmarksRequestObject',
    'EventsRequestObject',
    'CPURequestObject',
    'RequestNodeInfo',
    'NodeRequestObject',
    'Action',
    'SendingMessageData',
    'SendMessageAction',
)
from typing import TYPE_CHECKING, Any, Literal
from abc import ABC, abstractmethod

from pydantic import Field, BaseModel, AliasChoices, computed_field

from funpaybotengine.utils import tag


if TYPE_CHECKING:
    from funpaybotengine.client.bot import Bot


class RequestableObject(ABC, BaseModel):
    """
    Base class for all objects that can be requested from the runner with
    :class:`~funpaybotengine.methods.RunnerRequest`.
    """

    @computed_field
    @abstractmethod
    def type(self) -> str:
        """Object type."""
        ...

    async def as_data_dict(self, bot: Bot) -> dict[str, Any]:
        """
        Get the request data for FunPay.

        :param bot: Bot that makes the request.
        :return: Dictionary with the request data.
        """
        return self.model_dump(exclude_none=True, by_alias=True)


class OrdersCountersRequestObject(RequestableObject, BaseModel):
    """Request for the numbers of active orders of the account."""

    runner_tag: str = Field(
        serialization_alias='tag',
        validation_alias=AliasChoices('runner_tag', 'tag'),
        default_factory=tag,
    )
    """Runner tag. Defaults to a random one."""

    @computed_field
    def type(self) -> str:
        return 'orders_counters'

    @computed_field
    def data(self) -> bool:
        """Request data."""
        return False

    async def as_data_dict(self, bot: Bot) -> dict[str, Any]:
        result = await super().as_data_dict(bot)
        return result | {'id': bot.userid}


class ChatCounterRequestObject(RequestableObject, BaseModel):
    """Request for the number of unread chats of the account."""

    runner_tag: str = Field(
        serialization_alias='tag',
        validation_alias=AliasChoices('runner_tag', 'tag'),
        default_factory=tag,
    )
    """Runner tag. Defaults to a random one."""

    @computed_field
    def type(self) -> str:
        return 'chat_counter'

    @computed_field
    def data(self) -> bool:
        """Request data."""
        return False

    async def as_data_dict(self, bot: Bot) -> dict[str, Any]:
        result = await super().as_data_dict(bot)
        return result | {'id': bot.userid}


class CPURequestObject(RequestableObject, BaseModel):
    """Request for the offer that the specified user is currently viewing."""

    id: int
    """User ID."""

    runner_tag: str = Field(
        serialization_alias='tag',
        validation_alias=AliasChoices('runner_tag', 'tag'),
        default_factory=tag,
    )
    """Runner tag. Defaults to a random one."""

    @computed_field
    def type(self) -> str:
        return 'c-p-u'

    @computed_field
    def data(self) -> bool:
        """Request data."""
        return False


class ChatBookmarksRequestObject(RequestableObject, BaseModel):
    """Request for the list of recent private chats of the account."""

    runner_tag: str = Field(
        serialization_alias='tag',
        validation_alias=AliasChoices('runner_tag', 'tag'),
        default_factory=tag,
    )
    """Runner tag. Defaults to a random one."""

    data: list[tuple[int, int]] | Literal[False] = False
    """Pairs of a chat ID and the ID of its last message. It should be ``False``."""

    @computed_field
    def type(self) -> str:
        return 'chat_bookmarks'

    async def as_data_dict(self, bot: Bot) -> dict[str, Any]:
        result = await super().as_data_dict(bot)
        return result | {'id': bot.userid}


class EventsRequestObject(RequestableObject, BaseModel):
    """Request for the state of the event feed of the account."""

    runner_tag: str = Field(
        serialization_alias='tag',
        validation_alias=AliasChoices('runner_tag', 'tag'),
        default='',
    )
    """Runner tag from the previous response. It should be empty in the first request."""

    @computed_field
    def type(self) -> str:
        return 'events'

    async def as_data_dict(self, bot: Bot) -> dict[str, Any]:
        result = await super().as_data_dict(bot)
        return result | {'id': bot.userid}


class RequestNodeInfo(BaseModel):
    """
    Message history parameters of a
    :class:`~funpaybotengine.types.requests.runner.NodeRequestObject`.
    """

    chat_id: int | str = Field(
        serialization_alias='node',
        validation_alias=AliasChoices('chat_id', 'node'),
    )
    """Chat ID or name."""

    after_message_id: int = Field(
        default=0,
        serialization_alias='last_message',
        validation_alias=AliasChoices('after_message_id', 'last_message '),
    )
    """
    ID of the message after which messages are returned. If ``0``, the last messages of the chat
    are returned.
    """

    show_avatar: Literal[0, 1] = 1
    """Whether the returned HTML includes user avatars. Applies to public chats only."""

    @computed_field
    def content(self) -> str:
        """Message text. Always empty."""
        return ''


class NodeRequestObject(RequestableObject, BaseModel):
    """Request for the messages of the specified chat."""

    chat_id: int | str = Field(
        serialization_alias='id',
        validation_alias=AliasChoices('chat_id', 'id'),
    )
    """Chat ID or name."""

    runner_tag: str = Field(
        serialization_alias='tag',
        validation_alias=AliasChoices('runner_tag', 'tag'),
        default_factory=tag,
    )
    """Runner tag. Defaults to a random one."""

    data: RequestNodeInfo | Literal[False] = False
    """Message history parameters. If ``False``, the last 50 messages of the chat are returned."""

    @computed_field
    def type(self) -> str:
        return 'chat_node'


class Action(ABC, BaseModel):
    """
    Base class for all actions that the runner can execute with
    :class:`~funpaybotengine.methods.RunnerRequest`.
    """

    @computed_field
    @abstractmethod
    def action(self) -> str:
        """Action type."""
        ...


class SendingMessageData(BaseModel):
    """Message of a :class:`~funpaybotengine.types.requests.runner.SendMessageAction`."""

    chat_id: int | str = Field(
        serialization_alias='node',
        validation_alias=AliasChoices('chat_id', 'node'),
    )
    """ID or name of the chat to send the message to."""

    after_message_id: int = Field(
        default=-1,
        serialization_alias='last_message',
        validation_alias=AliasChoices('after_message_id', 'last_message'),
    )
    """Has no effect."""

    message_text: str = Field(
        default='',
        serialization_alias='content',
        validation_alias=AliasChoices('message_text', 'content'),
    )
    """Text of the message. It should be empty when an image is sent."""

    image_id: int | None = None
    """ID of the image. It should be ``None`` when a text is sent."""


class SendMessageAction(Action, BaseModel):
    """Action that sends a message to a chat."""

    message_data: SendingMessageData = Field(
        serialization_alias='data',
        validation_alias=AliasChoices('message_data', 'data'),
    )
    """Message to send."""

    @computed_field
    def action(self) -> str:
        return 'chat_message'
