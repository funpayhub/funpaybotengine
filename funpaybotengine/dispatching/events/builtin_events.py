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

import warnings
from typing import Any

from pydantic import PrivateAttr

from funpaybotengine.types.chat import PrivateChatPreview
from funpaybotengine.types.orders import OrderPreview
from funpaybotengine.types.new_api import OrderInfo
from funpaybotengine.types.reviews import Review
from funpaybotengine.types.messages import Message
from funpaybotengine.types.pages.order_page import OrderPage

from .base import RunnerEvent, BotEngineEvent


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


class OrderRelatedEvent(NewMessage, event_name='__order_related_event__'):
    _order_info: OrderInfo | None = PrivateAttr(default=None)

    async def get_order_info(self, update: bool = False) -> OrderInfo:
        """
        Get info about the related order.

        Usually it is already fetched by the runner, so no request is made.

        :param update: Whether to fetch order info again, even if it is already fetched.
        """
        if self._order_info is None or update:
            order_id = self.object.meta.order_id or ''
            response = await self.get_bound_bot().new_api_get_orders(order_id)
            self._order_info = response.data[order_id]

        return self._order_info


class OrderEvent(OrderRelatedEvent, event_name='__order_event__'):
    _order_preview: OrderPreview | None = PrivateAttr(default=None)

    async def get_order_preview(self, update: bool = False) -> OrderPreview:
        """
        Get preview of the related order from sales / purchases page.

        Makes a request on the first call. Prefer ``get_order_info``.

        :param update: Whether to fetch order preview again, even if it is already fetched.
        """
        warnings.warn(
            '`OrderEvent.get_order_preview` is deprecated.'
            ' Use `OrderEvent.get_order_info` instead.',
            DeprecationWarning,
            stacklevel=2,
        )
        if self._order_preview is None or update:
            self._order_preview = await self._fetch_order_preview()

        return self._order_preview

    async def _fetch_order_preview(self) -> OrderPreview:
        raise NotImplementedError


class SaleEvent(OrderEvent, event_name='__sale_event__'):
    async def _fetch_order_preview(self) -> OrderPreview:
        orders = await self.get_bound_bot().get_sales(order_id_filter=self.object.meta.order_id)
        return orders.orders[0]


class PurchaseEvent(OrderEvent, event_name='__purchase_event__'):
    async def _fetch_order_preview(self) -> OrderPreview:
        orders = await self.get_bound_bot().get_purchases(
            order_id_filter=self.object.meta.order_id,
        )
        return orders.orders[0]


class NewSale(SaleEvent, event_name='new_sale'): ...


class SaleStatusChanged(SaleEvent, event_name='sale_status_changed'):
    previous: OrderPreview | None = None


class SaleClosed(SaleStatusChanged, event_name='sale_closed'): ...


class SaleClosedByAdmin(SaleClosed, event_name='sale_closed_by_admin'): ...


class SaleRefunded(SaleStatusChanged, event_name='sale_refunded'): ...


class SalePartiallyRefunded(SaleRefunded, event_name='sale_partially_refunded'): ...


class SaleReopened(SaleStatusChanged, event_name='sale_reopened'): ...


class NewPurchase(PurchaseEvent, event_name='new_purchase'): ...


class PurchaseStatusChanged(PurchaseEvent, event_name='purchase_status_changed'):
    previous: OrderPreview | None = None


class PurchaseClosed(PurchaseStatusChanged, event_name='purchase_closed'): ...


class PurchaseClosedByAdmin(PurchaseClosed, event_name='purchase_closed_by_admin'): ...


class PurchaseRefunded(PurchaseStatusChanged, event_name='purchase_refunded'): ...


class PurchasePartiallyRefunded(PurchaseRefunded, event_name='purchase_partially_refunded'): ...


class PurchaseReopened(PurchaseStatusChanged, event_name='purchase_reopened'): ...


class ReviewEvent(OrderRelatedEvent, event_name='__review_event__'):
    _order_page: OrderPage | None = PrivateAttr(default=None)

    async def get_order_page(self, update: bool = False) -> OrderPage:
        if self._order_page is None or update:
            bot = self.get_bound_bot()
            self._order_page = await bot.get_order_page(self.object.meta.order_id or '')

        return self._order_page

    async def get_review(self, update: bool = False) -> Review | None:
        order_page = await self.get_order_page(update)
        return order_page.review


class NewReview(ReviewEvent, event_name='new_review'): ...


class ReviewChanged(ReviewEvent, event_name='review_changed'): ...


class ReviewDeleted(ReviewEvent, event_name='review_deleted'): ...


class NewReviewReply(ReviewEvent, event_name='new_review_reply'): ...


class ReviewReplyChanged(ReviewEvent, event_name='review_reply_changed'): ...


class ReviewReplyDeleted(ReviewEvent, event_name='review_reply_deleted'): ...
