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
    """
    Routes events to the handler managers attached to it, and then to its sub-routers.

    :param name: Router name. Sub-routers of one router must have unique names. If empty, a unique
        name is generated.
    """

    def __init__(self, name: str = '') -> None:
        super().__init__(name=name or f'Router{id(self)}')
        self._config = RouterConfig(
            outer_mdw_args=(FromContext('next_call'), Context),
            inner_mdw_args=(FromContext('next_call'), Context),
        )

        self.middleware['router.outer'] = MiddlewareStorage()
        self.middleware['router.inner'] = MiddlewareStorage()

        self.on_chat_changed = self._mgr(events.ChatChanged)
        """
        Handler manager that listens to :class:`~funpaybotengine.dispatching.events.ChatChanged`
        and all its subclasses.
        """

        self.on_new_message = self._mgr(events.NewMessage)
        """
        Handler manager that listens to :class:`~funpaybotengine.dispatching.events.NewMessage` and
        all its subclasses.

        It also gets review events, because they are subclasses of
        :class:`~funpaybotengine.dispatching.events.NewMessage`.
        """

        self.on_new_sale = self._mgr(events.NewSale)
        """
        Handler manager that listens to :class:`~funpaybotengine.dispatching.events.NewSale` and
        all its subclasses.
        """

        self.on_sale_status_changed = self._mgr(events.SaleStatusChanged)
        """
        Handler manager that listens to
        :class:`~funpaybotengine.dispatching.events.SaleStatusChanged` and all its subclasses.
        """

        self.on_sale_closed = self._mgr(events.SaleClosed)
        """
        Handler manager that listens to :class:`~funpaybotengine.dispatching.events.SaleClosed` and
        all its subclasses.
        """

        self.on_sale_closed_by_admin = self._mgr(events.SaleClosedByAdmin)
        """
        Handler manager that listens to
        :class:`~funpaybotengine.dispatching.events.SaleClosedByAdmin` and all its subclasses.

        The runner does not create this event now.
        """

        self.on_sale_refunded = self._mgr(events.SaleRefunded)
        """
        Handler manager that listens to :class:`~funpaybotengine.dispatching.events.SaleRefunded`
        and all its subclasses.
        """

        self.on_sale_partially_refunded = self._mgr(events.SalePartiallyRefunded)
        """
        Handler manager that listens to
        :class:`~funpaybotengine.dispatching.events.SalePartiallyRefunded` and all its subclasses.
        """

        self.on_sale_reopened = self._mgr(events.SaleReopened)
        """
        Handler manager that listens to :class:`~funpaybotengine.dispatching.events.SaleReopened`
        and all its subclasses.
        """

        self.on_new_purchase = self._mgr(events.NewPurchase)
        """
        Handler manager that listens to :class:`~funpaybotengine.dispatching.events.NewPurchase`
        and all its subclasses.
        """

        self.on_purchase_status_changed = self._mgr(events.PurchaseStatusChanged)
        """
        Handler manager that listens to
        :class:`~funpaybotengine.dispatching.events.PurchaseStatusChanged` and all its subclasses.
        """

        self.on_purchase_closed = self._mgr(events.PurchaseClosed)
        """
        Handler manager that listens to :class:`~funpaybotengine.dispatching.events.PurchaseClosed`
        and all its subclasses.
        """

        self.on_purchase_closed_by_admin = self._mgr(events.PurchaseClosedByAdmin)
        """
        Handler manager that listens to
        :class:`~funpaybotengine.dispatching.events.PurchaseClosedByAdmin` and all its subclasses.

        The runner does not create this event now.
        """

        self.on_purchase_refunded = self._mgr(events.PurchaseRefunded)
        """
        Handler manager that listens to
        :class:`~funpaybotengine.dispatching.events.PurchaseRefunded` and all its subclasses.
        """

        self.on_purchase_partially_refunded = self._mgr(events.PurchasePartiallyRefunded)
        """
        Handler manager that listens to
        :class:`~funpaybotengine.dispatching.events.PurchasePartiallyRefunded` and all its
        subclasses.
        """

        self.on_purchase_reopened = self._mgr(events.PurchaseReopened)
        """
        Handler manager that listens to
        :class:`~funpaybotengine.dispatching.events.PurchaseReopened` and all its subclasses.
        """

        self.on_new_review = self._mgr(events.NewReview)
        """
        Handler manager that listens to :class:`~funpaybotengine.dispatching.events.NewReview` and
        all its subclasses.
        """

        self.on_review_changed = self._mgr(events.ReviewChanged)
        """
        Handler manager that listens to :class:`~funpaybotengine.dispatching.events.ReviewChanged`
        and all its subclasses.
        """

        self.on_review_deleted = self._mgr(events.ReviewDeleted)
        """
        Handler manager that listens to :class:`~funpaybotengine.dispatching.events.ReviewDeleted`
        and all its subclasses.
        """

        self.on_new_review_response = self._mgr(events.NewReviewReply)
        """
        Handler manager that listens to :class:`~funpaybotengine.dispatching.events.NewReviewReply`
        and all its subclasses.
        """

        self.on_review_response_changed = self._mgr(events.ReviewReplyChanged)
        """
        Handler manager that listens to
        :class:`~funpaybotengine.dispatching.events.ReviewReplyChanged` and all its subclasses.
        """

        self.on_review_response_deleted = self._mgr(events.ReviewReplyDeleted)
        """
        Handler manager that listens to
        :class:`~funpaybotengine.dispatching.events.ReviewReplyDeleted` and all its subclasses.
        """

        self.on_error = self._mgr(events.ExceptionEvent)
        """
        Handler manager that listens to :class:`~funpaybotengine.dispatching.events.ExceptionEvent`
        and all its subclasses.
        """

        self.on_unauthenticated = self._mgr(events.BotUnauthenticatedEvent)
        """
        Handler manager that listens to
        :class:`~funpaybotengine.dispatching.events.BotUnauthenticatedEvent` and all its
        subclasses.
        """

        self.on_authenticated = self._mgr(events.BotAuthenticatedEvent)
        """
        Handler manager that listens to
        :class:`~funpaybotengine.dispatching.events.BotAuthenticatedEvent` and all its subclasses.
        """

        self.on_new_events_pack = self._mgr(events.NewEventsPack)
        """
        Handler manager that listens to :class:`~funpaybotengine.dispatching.events.NewEventsPack`
        and all its subclasses.
        """

    def _mgr(self, event: type[events.Event[Any]]) -> HandlerManager:
        manager = HandlerManager(f'on_{event.__event_name__}', lambda e: isinstance(e, event))
        return self.add_handler_manager(manager)

    @property
    def outer_middleware(self) -> MiddlewareStorage:
        """Middlewares that run before the router filter is checked."""
        return self.middleware['router.outer']

    @property
    def inner_middleware(self) -> MiddlewareStorage:
        """Middlewares that run only if the router filter passes."""
        return self.middleware['router.inner']
