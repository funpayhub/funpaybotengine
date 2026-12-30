from __future__ import annotations


__all__ = ['GetOrders']

from typing import TYPE_CHECKING, Any

from pydantic import TypeAdapter

from funpaybotengine.types.new_api import OrderInfo
from funpaybotengine.client.session import HTTPMethod
from funpaybotengine.methods.new_api.base import FunPayNewApiMethod


if TYPE_CHECKING:
    from funpaybotengine.client.session.base import RawResponse


class GetOrders(FunPayNewApiMethod[dict[str, OrderInfo]]):
    """
    Get the specified orders.

    :param order_ids: Order IDs. There must be no more than 100 IDs.
    :return: :class:`~funpaybotengine.types.new_api.order.OrderInfo` objects by order ID.
    """

    path = 'api/orders/get'
    method = HTTPMethod.POST
    data = lambda m, *_: {'order_uids': m.order_ids, 'include': ['users', 'review', 'details']}
    headers = {'Content-Type': 'application/json'}
    send_data_as_json = True

    order_ids: tuple[str, ...]

    async def transform_result(
        self, parsing_result: dict[str, Any], response: RawResponse[Any]
    ) -> dict[str, OrderInfo]:
        return TypeAdapter(dict[str, OrderInfo]).validate_python(
            parsing_result,
            context=await self.get_full_context(response),
        )
