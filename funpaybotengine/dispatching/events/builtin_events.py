from __future__ import annotations


__all__ = [
    'NewEventsPack',
    'ChatChanged',
    'NewMessage',
    'OrderRelatedEvent',
    'OrderEvent',
    'NewSale',
    'SaleStatusChanged',
    'SaleClosed',
    'SaleClosedByAdmin',
    'SaleRefunded',
    'SalePartiallyRefunded',
    'SaleReopened',
    'SaleStatusChanged',
    'NewPurchase',
    'PurchaseStatusChanged',
    'PurchaseClosed',
    'PurchaseClosedByAdmin',
    'PurchaseRefunded',
    'PurchasePartiallyRefunded',
    'PurchaseReopened',
    'ReviewEvent',
    'NewReview',
    'NewReviewReply',
    'ReviewChanged',
    'ReviewReplyChanged',
    'ReviewDeleted',
    'ReviewReplyDeleted',
]

from typing import Any
from abc import abstractmethod

from pydantic import PrivateAttr

from funpaybotengine.types.chat import PrivateChatPreview
from funpaybotengine.types.new_api import FeedEvent, OrderInfo
from funpaybotengine.types.messages import Message

from .base import EventObject, RunnerEvent, BotEngineEvent


class NewEventsPack(BotEngineEvent[int], event_name='new_events_pack'): ...


class ChatChanged(RunnerEvent[PrivateChatPreview], event_name='chat_changed'):
    old: PrivateChatPreview | None = None

    @property
    def chat_preview(self) -> PrivateChatPreview:
        return self.object

    def context_injection(self) -> dict[str, Any]:
        return super().context_injection() | {'chat_preview': self.chat_preview}


class NewMessage(RunnerEvent[Message], event_name='new_message'):
    @property
    def message(self) -> Message:
        return self.object

    def context_injection(self) -> dict[str, Any]:
        return super().context_injection() | {'message': self.message}


class OrderRelatedEvent(RunnerEvent[EventObject], event_name='__order_related_event__'):
    """Base class for all events that are related to an order."""

    _order_info: OrderInfo | None = PrivateAttr(default=None)

    @property
    @abstractmethod
    def order_id(self) -> str:
        """ID of the related order."""
        ...

    async def get_order_info(self, update: bool = False) -> OrderInfo:
        """
        Get info about the related order.

        Usually it is already fetched by the runner, so no request is made.

        :param update: Whether to fetch order info again, even if it is already fetched.
        """
        if self._order_info is None or update:
            orders = await self.get_bound_bot().new_api_get_orders(self.order_id)
            self._order_info = orders[self.order_id]

        return self._order_info


class OrderEvent(OrderRelatedEvent[FeedEvent], event_name='__order_event__'):
    """Base class for sale and purchase events. They come from the event feed."""

    @property
    def feed_event(self) -> FeedEvent:
        return self.object

    @property
    def order_id(self) -> str:
        return self.object.order.order_uid if self.object.order else ''

    def context_injection(self) -> dict[str, Any]:
        return super().context_injection() | {'feed_event': self.feed_event}


class SaleEvent(OrderEvent, event_name='__sale_event__'): ...


class PurchaseEvent(OrderEvent, event_name='__purchase_event__'): ...


class NewSale(SaleEvent, event_name='new_sale'): ...


class SaleStatusChanged(SaleEvent, event_name='sale_status_changed'): ...


class SaleClosed(SaleStatusChanged, event_name='sale_closed'): ...


class SaleClosedByAdmin(SaleStatusChanged, event_name='sale_closed_by_admin'): ...


class SaleRefunded(SaleStatusChanged, event_name='sale_refunded'): ...


class SalePartiallyRefunded(SaleStatusChanged, event_name='sale_partially_refunded'): ...


class SaleReopened(SaleStatusChanged, event_name='sale_reopened'): ...


class NewPurchase(PurchaseEvent, event_name='new_purchase'): ...


class PurchaseStatusChanged(PurchaseEvent, event_name='purchase_status_changed'): ...


class PurchaseClosed(PurchaseStatusChanged, event_name='purchase_closed'): ...


class PurchaseClosedByAdmin(PurchaseStatusChanged, event_name='purchase_closed_by_admin'): ...


class PurchaseRefunded(PurchaseStatusChanged, event_name='purchase_refunded'): ...


class PurchasePartiallyRefunded(
    PurchaseStatusChanged, event_name='purchase_partially_refunded'
): ...


class PurchaseReopened(PurchaseStatusChanged, event_name='purchase_reopened'): ...


class ReviewEvent(NewMessage, OrderRelatedEvent[Message], event_name='__review_event__'):
    """Base class for review events. They come from chat messages."""

    @property
    def order_id(self) -> str:
        return self.object.meta.order_id or ''


class NewReview(ReviewEvent, event_name='new_review'): ...


class ReviewChanged(ReviewEvent, event_name='review_changed'): ...


class ReviewDeleted(ReviewEvent, event_name='review_deleted'): ...


class NewReviewReply(ReviewEvent, event_name='new_review_reply'): ...


class ReviewReplyChanged(ReviewEvent, event_name='review_reply_changed'): ...


class ReviewReplyDeleted(ReviewEvent, event_name='review_reply_deleted'): ...
