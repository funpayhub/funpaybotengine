from __future__ import annotations


__all__ = [
    'NewEventsPack',
    'ChatChanged',
    'NewMessage',
    'OrderRelatedEvent',
    'OrderEvent',
    'SaleEvent',
    'NewSale',
    'SaleStatusChanged',
    'SaleClosed',
    'SaleClosedByAdmin',
    'SaleRefunded',
    'SalePartiallyRefunded',
    'SaleReopened',
    'SaleStatusChanged',
    'PurchaseEvent',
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


class NewEventsPack(BotEngineEvent[int], event_name='new_events_pack'):
    """
    Occurs every time updates are received from FunPay, even if there is nothing new.

    It comes before the other events of the same update. Its object is the ID of the events pack.

    :attr:`Router.on_new_events_pack <funpaybotengine.Router.on_new_events_pack>` listens to this
    event.
    """


class ChatChanged(RunnerEvent[PrivateChatPreview], event_name='chat_changed'):
    """
    Occurs when a private chat gets new messages.

    :attr:`Router.on_chat_changed <funpaybotengine.Router.on_chat_changed>` listens to this event.
    """

    old: PrivateChatPreview | None = None
    """Chat preview before the change, if known."""

    @property
    def chat_preview(self) -> PrivateChatPreview:
        """Current chat preview."""
        return self.object

    def context_injection(self) -> dict[str, Any]:
        return super().context_injection() | {'chat_preview': self.chat_preview}


class NewMessage(RunnerEvent[Message], event_name='new_message'):
    """
    Occurs when there is a new message in a private chat.

    :attr:`Router.on_new_message <funpaybotengine.Router.on_new_message>` listens to this event.
    """

    @property
    def message(self) -> Message:
        """New message."""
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
        """Event of the event feed."""
        return self.object

    @property
    def order_id(self) -> str:
        return self.object.order.order_uid if self.object.order else ''

    def context_injection(self) -> dict[str, Any]:
        return super().context_injection() | {'feed_event': self.feed_event}


class SaleEvent(OrderEvent, event_name='__sale_event__'):
    """Base class for sale events. The account is the seller of the order."""


class PurchaseEvent(OrderEvent, event_name='__purchase_event__'):
    """Base class for purchase events. The account is the buyer of the order."""


class NewSale(SaleEvent, event_name='new_sale'):
    """
    Occurs when there is a new sale.

    :attr:`Router.on_new_sale <funpaybotengine.Router.on_new_sale>` listens to this event.
    """


class SaleStatusChanged(SaleEvent, event_name='sale_status_changed'):
    """
    Occurs when the status of a sale changes.

    The runner does not create events of this class. It is used only to logically group events.

    :attr:`Router.on_sale_status_changed <funpaybotengine.Router.on_sale_status_changed>` listens
    to this event.
    """


class SaleClosed(SaleStatusChanged, event_name='sale_closed'):
    """
    Occurs when a sale is closed.

    :attr:`Router.on_sale_closed <funpaybotengine.Router.on_sale_closed>` and
    :attr:`Router.on_sale_status_changed <funpaybotengine.Router.on_sale_status_changed>` listen to
    this event.
    """


class SaleClosedByAdmin(SaleStatusChanged, event_name='sale_closed_by_admin'):
    """
    Sale closed by a FunPay administrator.

    The runner does not create this event now.

    :attr:`Router.on_sale_closed_by_admin <funpaybotengine.Router.on_sale_closed_by_admin>` and
    :attr:`Router.on_sale_status_changed <funpaybotengine.Router.on_sale_status_changed>` listen to
    this event.
    """


class SaleRefunded(SaleStatusChanged, event_name='sale_refunded'):
    """
    Occurs when a sale is refunded.

    :attr:`Router.on_sale_refunded <funpaybotengine.Router.on_sale_refunded>` and
    :attr:`Router.on_sale_status_changed <funpaybotengine.Router.on_sale_status_changed>` listen to
    this event.
    """


class SalePartiallyRefunded(SaleStatusChanged, event_name='sale_partially_refunded'):
    """
    Occurs when a sale is partially refunded.

    :attr:`Router.on_sale_partially_refunded <funpaybotengine.Router.on_sale_partially_refunded>`
    and :attr:`Router.on_sale_status_changed <funpaybotengine.Router.on_sale_status_changed>`
    listen to this event.
    """


class SaleReopened(SaleStatusChanged, event_name='sale_reopened'):
    """
    Occurs when a sale is reopened.

    :attr:`Router.on_sale_reopened <funpaybotengine.Router.on_sale_reopened>` and
    :attr:`Router.on_sale_status_changed <funpaybotengine.Router.on_sale_status_changed>` listen to
    this event.
    """


class NewPurchase(PurchaseEvent, event_name='new_purchase'):
    """
    Occurs when there is a new purchase.

    :attr:`Router.on_new_purchase <funpaybotengine.Router.on_new_purchase>` listens to this event.
    """


class PurchaseStatusChanged(PurchaseEvent, event_name='purchase_status_changed'):
    """
    Occurs when the status of a purchase changes.

    The runner does not create events of this class. It is used only to logically group events.

    :attr:`Router.on_purchase_status_changed <funpaybotengine.Router.on_purchase_status_changed>`
    listens to this event.
    """


class PurchaseClosed(PurchaseStatusChanged, event_name='purchase_closed'):
    """
    Occurs when a purchase is closed.

    :attr:`Router.on_purchase_closed <funpaybotengine.Router.on_purchase_closed>` and
    :attr:`Router.on_purchase_status_changed <funpaybotengine.Router.on_purchase_status_changed>`
    listen to this event.
    """


class PurchaseClosedByAdmin(PurchaseStatusChanged, event_name='purchase_closed_by_admin'):
    """
    Purchase closed by a FunPay administrator.

    The runner does not create this event now.

    :attr:`Router.on_purchase_closed_by_admin <funpaybotengine.Router.on_purchase_closed_by_admin>`
    and :attr:`Router.on_purchase_status_changed
    <funpaybotengine.Router.on_purchase_status_changed>` listen to this event.
    """


class PurchaseRefunded(PurchaseStatusChanged, event_name='purchase_refunded'):
    """
    Occurs when a purchase is refunded.

    :attr:`Router.on_purchase_refunded <funpaybotengine.Router.on_purchase_refunded>` and
    :attr:`Router.on_purchase_status_changed <funpaybotengine.Router.on_purchase_status_changed>`
    listen to this event.
    """


class PurchasePartiallyRefunded(PurchaseStatusChanged, event_name='purchase_partially_refunded'):
    """
    Occurs when a purchase is partially refunded.

    :attr:`Router.on_purchase_partially_refunded
    <funpaybotengine.Router.on_purchase_partially_refunded>` and
    :attr:`Router.on_purchase_status_changed <funpaybotengine.Router.on_purchase_status_changed>`
    listen to this event.
    """


class PurchaseReopened(PurchaseStatusChanged, event_name='purchase_reopened'):
    """
    Occurs when a purchase is reopened.

    :attr:`Router.on_purchase_reopened <funpaybotengine.Router.on_purchase_reopened>` and
    :attr:`Router.on_purchase_status_changed <funpaybotengine.Router.on_purchase_status_changed>`
    listen to this event.
    """


class ReviewEvent(NewMessage, OrderRelatedEvent[Message], event_name='__review_event__'):
    """
    Base class for review events.

    This event inherits from :class:`~funpaybotengine.dispatching.events.NewMessage` because
    funpaybotengine determines review events from system messages that FunPay sends to the chat,
    for example when a buyer leaves a review.

    :attr:`Router.on_new_message <funpaybotengine.Router.on_new_message>` listens to all of them.
    """

    @property
    def order_id(self) -> str:
        return self.object.meta.order_id or ''


class NewReview(ReviewEvent, event_name='new_review'):
    """
    Occurs when a buyer leaves a review.

    :attr:`Router.on_new_review <funpaybotengine.Router.on_new_review>` and
    :attr:`Router.on_new_message <funpaybotengine.Router.on_new_message>` listen to this event.
    """


class ReviewChanged(ReviewEvent, event_name='review_changed'):
    """
    Occurs when a review is changed.

    :attr:`Router.on_review_changed <funpaybotengine.Router.on_review_changed>` and
    :attr:`Router.on_new_message <funpaybotengine.Router.on_new_message>` listen to this event.
    """


class ReviewDeleted(ReviewEvent, event_name='review_deleted'):
    """
    Occurs when a review is deleted.

    :attr:`Router.on_review_deleted <funpaybotengine.Router.on_review_deleted>` and
    :attr:`Router.on_new_message <funpaybotengine.Router.on_new_message>` listen to this event.
    """


class NewReviewReply(ReviewEvent, event_name='new_review_reply'):
    """
    Occurs when a seller replies to a review.

    :attr:`Router.on_new_review_response <funpaybotengine.Router.on_new_review_response>` and
    :attr:`Router.on_new_message <funpaybotengine.Router.on_new_message>` listen to this event.
    """


class ReviewReplyChanged(ReviewEvent, event_name='review_reply_changed'):
    """
    Occurs when a reply to a review is changed.

    :attr:`Router.on_review_response_changed <funpaybotengine.Router.on_review_response_changed>`
    and :attr:`Router.on_new_message <funpaybotengine.Router.on_new_message>` listen to this event.
    """


class ReviewReplyDeleted(ReviewEvent, event_name='review_reply_deleted'):
    """
    Occurs when a reply to a review is deleted.

    :attr:`Router.on_review_response_deleted <funpaybotengine.Router.on_review_response_deleted>`
    and :attr:`Router.on_new_message <funpaybotengine.Router.on_new_message>` listen to this event.
    """
