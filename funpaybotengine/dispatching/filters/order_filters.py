from __future__ import annotations


__all__ = ('FinalOrderStatusFilter',)


from typing import TYPE_CHECKING, Any

from funpaybotengine.types.enums import OrderStatus
from funpaybotengine.dispatching.events.builtin_events import OrderEvent

from .base import Filter


if TYPE_CHECKING:
    from funpaybotengine.runner.runner import EventsPack
    from funpaybotengine.dispatching.events.builtin_events import OrderRelatedEvent


_feed_event_type_to_order_status_mapping = {
    'order.paid': OrderStatus.PAID,
    'order.closed': OrderStatus.COMPLETED,
    'order.refunded': OrderStatus.REFUNDED,
    'order.partially_refunded': OrderStatus.REFUNDED,
    'order.reopened': OrderStatus.PAID,
}


class FinalOrderStatusFilter(Filter):
    def __init__(self, status: OrderStatus, /):
        super().__init__()
        self.order_status = status

    async def __call__(self, event: OrderRelatedEvent[Any], events_pack: EventsPack) -> bool:
        curr_status: OrderStatus | None = None

        for i in events_pack.events:
            if isinstance(i, OrderEvent) and i.order_id == event.order_id:
                curr_status = _feed_event_type_to_order_status_mapping.get(i.feed_event.type)

        return curr_status is not None and curr_status == self.order_status
