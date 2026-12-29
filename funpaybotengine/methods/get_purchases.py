from __future__ import annotations


__all__ = ['GetPurchases']

from typing import Any

from funpayparsers.parsers import OrderPreviewsParser

from funpaybotengine.types import OrderPreviewsBatch
from funpaybotengine.types.enums import OrderType, OrderStatus
from funpaybotengine.methods.base import FunPayMethod
from funpaybotengine.client.session.http_methods import HTTPMethod


STATE_FILTERS = {
    OrderStatus.COMPLETED: 'closed',
    OrderStatus.PAID: 'paid',
    OrderStatus.REFUNDED: 'refunded',
}


def _construct_url(m: GetPurchases, *_: Any) -> str:
    url = 'orders/'

    queries = []
    if m.order_id_filter is not None:
        queries.append(f'id={m.order_id_filter}')
    if m.seller_username_filter is not None:
        queries.append(f'buyer={m.seller_username_filter}')
    if m.status_filter is not None:
        if isinstance(m.status_filter, str):
            queries.append(f'state={m.status_filter}')
        else:
            queries.append(f'state={STATE_FILTERS[m.status_filter]}')
    if m.game_id_filter is not None:
        queries.append(f'game_id={m.game_id_filter}')

    if m.other_filters:
        for k, v in m.other_filters.items():
            queries.append(f'{k}={v}')

    if not queries:
        return url

    return url + '?' + '&'.join(queries)


class GetPurchases(FunPayMethod[OrderPreviewsBatch]):
    """
    Get up to 100 purchases of the account.

    :param from_order_id: ID of the order to start from, such as
        :attr:`~funpaybotengine.types.orders.OrderPreviewsBatch.next_order_id`. If ``None``,
        starts from the latest order. Defaults to ``None``.
    :param order_id_filter: Only the order with this ID is returned. Defaults to ``None``.
    :param seller_username_filter: Only orders with this seller are returned. Defaults to
        ``None``.
    :param status_filter: Only orders with this status are returned. It may be an
        :class:`~funpaybotengine.types.enums.OrderStatus` object or a FunPay value, such as
        ``'paid'``. Defaults to ``None``.
    :param game_id_filter: Only orders of the category (game) with this ID are returned.
        Defaults to ``None``.
    :param other_filters: Additional query parameters. Defaults to ``None``.
    :return: :class:`~funpaybotengine.types.orders.OrderPreviewsBatch` object with orders from
        the newest to the oldest.
    """

    path = _construct_url
    method = HTTPMethod.POST
    data = lambda m, *_: {'continue': m.from_order_id} if m.from_order_id is not None else {}
    context = {'order_preview_type': OrderType.PURCHASE}
    parser_cls = OrderPreviewsParser
    model_to_build = OrderPreviewsBatch

    from_order_id: str | None = None
    order_id_filter: str | None = None
    seller_username_filter: str | None = None
    status_filter: OrderStatus | str | None = None
    game_id_filter: int | None = None
    other_filters: dict[str, str] | None = None
