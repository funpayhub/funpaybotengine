from __future__ import annotations


__all__ = ['GetOrderPage']


from funpayparsers.parsers.page_parsers import OrderPageParser

from funpaybotengine.types.pages import OrderPage
from funpaybotengine.methods.base import FunPayMethod
from funpaybotengine.client.session import HTTPMethod


class GetOrderPage(FunPayMethod[OrderPage]):
    """
    Get the order page.

    :param order_id: Order ID.
    :return: :class:`~funpaybotengine.types.pages.order_page.OrderPage` object.
    """

    path = lambda m, *_: f'orders/{m.order_id}/'
    method = HTTPMethod.GET
    parser_cls = OrderPageParser
    model_to_build = OrderPage

    order_id: str
