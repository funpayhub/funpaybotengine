from __future__ import annotations


__all__ = ('GetSrasInfoPage',)


from funpayparsers.parsers.page_parsers import SrasInfoPageParser

from funpaybotengine.types.pages import SrasInfoPage
from funpaybotengine.methods.base import FunPayMethod
from funpaybotengine.client.session.http_methods import HTTPMethod


class GetSrasInfoPage(FunPayMethod[SrasInfoPage]):
    """
    Get the SRAS page with the limits on the seller rating shown in subcategories.

    :return: :class:`~funpaybotengine.types.pages.sras_info_page.SrasInfoPage` object.
    """

    path = 'sras/info'
    method = HTTPMethod.GET
    parser_cls = SrasInfoPageParser
    model_to_build = SrasInfoPage
