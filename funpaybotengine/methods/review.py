from __future__ import annotations


__all__ = ['Review']


from typing import TYPE_CHECKING, Any, Literal

from funpaybotengine.methods.base import FunPayMethod
from funpaybotengine.client.session.http_methods import HTTPMethod


if TYPE_CHECKING:
    from funpaybotengine.client.bot import Bot
    from funpaybotengine.client.session.base import RawResponse


async def make_data(method: Review, bot: Bot) -> dict[str, Any]:
    return {
        'orderId': method.order_id,
        'rating': method.rating or '',
        'text': method.text,
        'authorId': bot.userid,
    }


class Review(FunPayMethod[bool]):
    """
    Leave or edit a review or a review reply on an order.

    :param order_id: Order ID.
    :param text: Text of the review or the reply.
    :param rating: Number of stars, from ``1`` to ``5``. ``0`` means no rating.
    :return: ``True``.
    """

    path = 'orders/review'
    method = HTTPMethod.POST
    data = make_data
    headers = {'X-Requested-With': 'XMLHttpRequest'}

    order_id: str
    text: str
    rating: Literal[0, 1, 2, 3, 4, 5]

    async def parse_result(self, response: RawResponse[Any]) -> bool:
        return True

    async def transform_result(self, parsing_result: Any, response: RawResponse[Any]) -> bool:
        return True
