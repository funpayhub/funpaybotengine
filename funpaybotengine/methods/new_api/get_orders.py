from __future__ import annotations


__all__ = ['GetOrders']

import json
from typing import TYPE_CHECKING, Any

from funpaybotengine.methods.base import FunPayMethod
from funpaybotengine.types.new_api import GetOrdersAPIResponse
from funpaybotengine.client.session import HTTPMethod


if TYPE_CHECKING:
    from funpaybotengine.client import RawResponse


class GetOrders(FunPayMethod[GetOrdersAPIResponse]):
    path = 'api/orders/get'
    method = HTTPMethod.POST
    data = lambda m, *_: {'order_uids': m.order_ids, 'include': ['users', 'review', 'details']}
    headers = {'Content-Type': 'application/json'}
    model_to_build = GetOrdersAPIResponse
    send_data_as_json = True

    order_ids: tuple[str, ...]
    """Up to 100 order IDs to fetch."""

    async def parse_result(self, response: RawResponse[GetOrdersAPIResponse]) -> dict[str, Any]:
        return json.loads(response.raw_response)  # type: ignore # always dict
