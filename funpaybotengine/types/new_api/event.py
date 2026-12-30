from __future__ import annotations


__all__ = [
    'FeedEventOrder',
    'FeedEvent',
    'FeedEventsBatch',
    'GetEventsAPIResponse',
]

from typing import Literal, Annotated
from datetime import datetime

from pydantic import BeforeValidator, PlainSerializer

from funpaybotengine.types.base import FunPayObject

from ._utils import deserialize_date, serialize_datetime


class FeedEventOrder(FunPayObject):
    """Order of a :class:`~funpaybotengine.types.new_api.event.FeedEvent`."""

    order_uid: str
    """Order ID."""

    role: Literal['buyer', 'seller']
    """Role of the account in the order."""


class FeedEvent(FunPayObject):
    """Event of the event feed."""

    cursor: str
    """Position of the event in the feed."""

    type: str
    """
    Event type. Known values are ``'order.paid'``, ``'order.closed'``, ``'order.refunded'``,
    ``'order.partially_refunded'`` and ``'order.reopened'``.
    """

    created_at: Annotated[
        datetime, BeforeValidator(deserialize_date), PlainSerializer(serialize_datetime)
    ]
    """Time when the event was created."""

    order: FeedEventOrder | None = None
    """Order of the event, if any."""


class FeedEventsBatch(FunPayObject):
    """Batch of events from the event feed."""

    events: tuple[FeedEvent, ...]
    """Events of the batch, from the oldest to the newest."""

    next_cursor: str
    """Cursor to get the next batch with."""

    has_more: bool
    """Whether there are more events after this batch."""

    cursor_expired: bool
    """Whether the cursor of the request is too old to read from."""


class GetEventsAPIResponse(FunPayObject):
    """Result of :class:`~funpaybotengine.methods.new_api.GetEvents`."""

    status: str
    """Response status."""

    data: FeedEventsBatch
    """Batch of events from the event feed."""
