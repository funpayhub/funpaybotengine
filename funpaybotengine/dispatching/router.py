from __future__ import annotations


__all__ = ['Router']

from typing import Any
from collections.abc import Callable

from eventry.asyncio import MiddlewareStorage
from eventry.asyncio.config import Context, FromContext, RouterConfig
from eventry.asyncio.router import Router as BaseRouter

from funpaybotengine.dispatching import events
from funpaybotengine.dispatching.handler_manager import HandlerManager


class Router(BaseRouter[Callable[..., Any]]):
    def __init__(self, name: str = '') -> None:
        super().__init__(name=name or f'Router{id(self)}')
        self._config = RouterConfig(
            outer_mdw_args=(FromContext('next_call'), Context),
            inner_mdw_args=(FromContext('next_call'), Context),
        )

        self.middleware['router.outer'] = MiddlewareStorage()
        self.middleware['router.inner'] = MiddlewareStorage()

        self.on_chat_changed = self._mgr(events.ChatChanged)
        self.on_new_message = self._mgr(events.NewMessage)
        self.on_new_sale = self._mgr(events.NewSale)
        self.on_sale_status_changed = self._mgr(events.SaleStatusChanged)
        self.on_sale_closed = self._mgr(events.SaleClosed)
        self.on_sale_closed_by_admin = self._mgr(events.SaleClosedByAdmin)
        self.on_sale_refunded = self._mgr(events.SaleRefunded)
        self.on_sale_partially_refunded = self._mgr(events.SalePartiallyRefunded)
        self.on_sale_reopened = self._mgr(events.SaleReopened)
        self.on_new_purchase = self._mgr(events.NewPurchase)
        self.on_purchase_status_changed = self._mgr(events.PurchaseStatusChanged)
        self.on_purchase_closed = self._mgr(events.PurchaseClosed)
        self.on_purchase_closed_by_admin = self._mgr(events.PurchaseClosedByAdmin)
        self.on_purchase_refunded = self._mgr(events.PurchaseRefunded)
        self.on_purchase_partially_refunded = self._mgr(events.PurchasePartiallyRefunded)
        self.on_purchase_reopened = self._mgr(events.PurchaseReopened)
        self.on_new_review = self._mgr(events.NewReview)
        self.on_review_changed = self._mgr(events.ReviewChanged)
        self.on_review_deleted = self._mgr(events.ReviewDeleted)
        self.on_new_review_response = self._mgr(events.NewReviewReply)
        self.on_review_response_changed = self._mgr(events.ReviewReplyChanged)
        self.on_review_response_deleted = self._mgr(events.ReviewReplyDeleted)
        self.on_error = self._mgr(events.ExceptionEvent)
        self.on_unauthenticated = self._mgr(events.BotUnauthenticatedEvent)
        self.on_authenticated = self._mgr(events.BotAuthenticatedEvent)
        self.on_new_events_pack = self._mgr(events.NewEventsPack)

    def _mgr(self, event: type[events.Event[Any]]) -> HandlerManager:
        manager = HandlerManager(f'on_{event.__event_name__}', lambda e: isinstance(e, event))
        return self.add_handler_manager(manager)

    @property
    def outer_middleware(self) -> MiddlewareStorage:
        return self.middleware['router.outer']

    @property
    def inner_middleware(self) -> MiddlewareStorage:
        return self.middleware['router.inner']
