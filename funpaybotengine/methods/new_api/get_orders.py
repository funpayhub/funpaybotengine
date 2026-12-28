from __future__ import annotations


__all__ = ['GetOrders']

from funpaybotengine.methods.base import FunPayJsonMethod
from funpaybotengine.types.new_api import GetOrdersAPIResponse
from funpaybotengine.client.session import HTTPMethod


class GetOrders(FunPayJsonMethod[GetOrdersAPIResponse]):
    path = 'api/orders/get'
    method = HTTPMethod.POST
    data = lambda m, *_: {'order_uids': m.order_ids, 'include': ['users', 'review', 'details']}
    headers = {'Content-Type': 'application/json'}
    model_to_build = GetOrdersAPIResponse
    send_data_as_json = True

    order_ids: tuple[str, ...]
    """Up to 100 order IDs to fetch."""
