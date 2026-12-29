from __future__ import annotations


__all__ = (
    'OrdersCounters',
    'ChatBookmarks',
    'ChatCounter',
    'NodeInfo',
    'ChatNode',
    'ActionResponse',
    'RunnerResponseObject',
    'RunnerResponse',
)

import time
from typing import Any, Generic, Literal, TypeVar
from types import MappingProxyType
from collections.abc import Mapping

from pydantic import BaseModel, ValidationInfo, field_validator

from funpaybotengine.types.base import FunPayObject
from funpaybotengine.types.chat import PrivateChatPreview
from funpaybotengine.types.enums import RunnerDataType
from funpaybotengine.types.common import CurrentlyViewingOfferInfo
from funpaybotengine.types.messages import Message


UpdateData = TypeVar('UpdateData')


# ------ Simple objects ------
class OrdersCounters(FunPayObject, BaseModel):
    """Numbers of active orders."""

    purchases: int
    """Number of active purchases."""

    sales: int
    """Number of active sales."""


class ChatBookmarks(FunPayObject, BaseModel):
    """List of recent private chats."""

    counter: int
    """Number of unread chats."""

    latest_message_id: int
    """ID of the latest unread message among all chats."""

    order: list[int]
    """IDs of the chats in the order they are listed."""

    chat_previews: list[PrivateChatPreview]
    """Chat previews."""


class ChatCounter(FunPayObject, BaseModel):
    """Number of unread chats."""

    counter: int
    """Number of unread chats."""

    latest_message_id: int
    """ID of the latest unread message among all chats."""


# ------ Nodes ------
class NodeInfo(FunPayObject, BaseModel):
    """Chat information of a :class:`~funpaybotengine.types.updates.ChatNode`."""

    id: int
    """Chat ID."""

    name: str
    """Chat name."""

    silent: bool
    """Purpose is unknown."""  # todo


class ChatNode(FunPayObject, BaseModel):
    """Chat with its messages."""

    node: NodeInfo
    """Chat information."""

    messages: list[Message]
    """Chat messages."""

    has_history: bool
    """Purpose is unknown."""  # todo


# ------ Response to action ------
class ActionResponse(FunPayObject, BaseModel):
    """Result of a runner action."""

    error: str | None
    """Error text, if the action failed."""


# ------ Update obj ------
class RunnerResponseObject(FunPayObject, BaseModel, Generic[UpdateData]):
    """One object from a :class:`~funpaybotengine.types.updates.RunnerResponse`."""

    type: RunnerDataType
    """Object type."""

    id: int | str
    """ID of the related user or chat."""

    tag: str
    """Runner tag."""

    data: UpdateData | Literal[False]
    """Object data. ``False`` if FunPay returned no data."""


class RunnerResponse(FunPayObject, BaseModel):
    """
    Result of :class:`~funpaybotengine.methods.RunnerRequest`.

    A field is ``None`` if the response does not have such data.
    """

    orders_counters: RunnerResponseObject[OrdersCounters] | None
    """Numbers of active orders."""

    chat_counter: RunnerResponseObject[ChatCounter] | None
    """Number of unread chats."""

    chat_bookmarks: RunnerResponseObject[ChatBookmarks] | None
    """List of recent private chats."""

    cpu: tuple[RunnerResponseObject[CurrentlyViewingOfferInfo], ...] | None
    """Offers that the requested users are currently viewing."""

    nodes: tuple[RunnerResponseObject[ChatNode], ...] | None
    """Requested chats."""

    unknown_objects: tuple[Mapping[str, Any], ...] | None
    """Objects of unknown types."""

    response: ActionResponse | None
    """Result of the action."""

    timestamp: int = None  # type: ignore  # before validator self.get_timestamp returns value
    """Response timestamp."""

    @field_validator('unknown_objects', mode='before')
    @classmethod
    def convert_to_immutable(cls, value: Any) -> tuple[MappingProxyType[str, Any], ...] | None:
        if value is None:
            return value

        return tuple(MappingProxyType(i) for i in value)

    @field_validator('timestamp', mode='before')
    @classmethod
    def get_timestamp(cls, value: Any, info: ValidationInfo) -> int:
        if not isinstance(info.context, dict) or 'response_timestamp' not in info.context:
            return int(time.time())
        return int(info.context['response_timestamp'])
