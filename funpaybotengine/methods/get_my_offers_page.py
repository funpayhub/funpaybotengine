from __future__ import annotations


__all__ = ['GetMyOffersPage']

from funpayparsers.parsers.page_parsers import MyOffersPageParser

from funpaybotengine.types.pages import MyOffersPage
from funpaybotengine.methods.base import FunPayMethod
from funpaybotengine.client.session.http_methods import HTTPMethod


class GetMyOffersPage(FunPayMethod[MyOffersPage]):
    """
    Get the page with the account's common (``lots``) offers of the specified subcategory.

    :param subcategory_id: Subcategory ID.
    :return: :class:`~funpaybotengine.types.pages.my_offers_page.MyOffersPage` object.
    """

    path = lambda m, *_: f'lots/{m.subcategory_id}/trade'
    method = HTTPMethod.GET
    parser_cls = MyOffersPageParser
    model_to_build = MyOffersPage

    subcategory_id: int
