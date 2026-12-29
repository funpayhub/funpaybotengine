from __future__ import annotations


__all__ = ['GetSubcategoryPage']


from funpayparsers.parsers.page_parsers import SubcategoryPageParser

from funpaybotengine.types.enums import SubcategoryType
from funpaybotengine.types.pages import SubcategoryPage
from funpaybotengine.methods.base import FunPayMethod
from funpaybotengine.client.session import HTTPMethod


class GetSubcategoryPage(FunPayMethod[SubcategoryPage]):
    """
    Get the subcategory page.

    :param type: Subcategory type.
    :param subcategory_id: Subcategory ID.
    :return: :class:`~funpaybotengine.types.pages.subcategory_page.SubcategoryPage` object.
    """

    path = lambda m, *_: f'{m.type.url_alias}/{m.subcategory_id}'
    method = HTTPMethod.GET
    allow_anonymous = True
    allow_uninitialized = True
    parser_cls = SubcategoryPageParser
    model_to_build = SubcategoryPage

    type: SubcategoryType
    subcategory_id: int
