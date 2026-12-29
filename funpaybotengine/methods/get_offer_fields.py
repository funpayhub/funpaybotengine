from __future__ import annotations


__all__ = ['GetOfferFields']


from typing import Any

from funpayparsers.parsers import OfferFieldsParser

from funpaybotengine.types.enums import SubcategoryType
from funpaybotengine.methods.base import FunPayMethod
from funpaybotengine.types.offers import OfferFields
from funpaybotengine.client.session import HTTPMethod


def gen_data(m: GetOfferFields, *_: Any) -> dict[str, Any]:
    if m.subcategory_type is SubcategoryType.OFFERS:
        return {'offer': m.offer_id} if m.offer_id is not None else {'node': m.subcategory_id}
    return {}


class GetOfferFields(FunPayMethod[OfferFields]):
    """
    Get the fields of an existing offer or of a new one.

    :param subcategory_type: Subcategory type.
    :param subcategory_id: Subcategory ID.
    :param offer_id: ID of an existing common (``lots``) offer. If ``None``, the fields of a
        new offer are returned. It has no effect for currency (``chips``) subcategories.
        Defaults to ``None``.
    :return: :class:`~funpaybotengine.types.offers.OfferFields` object.
    """

    path = lambda m, *_: (
        'lots/offerEdit'
        if m.subcategory_type is SubcategoryType.OFFERS
        else f'chips/{m.subcategory_id}/trade'
    )
    method = HTTPMethod.GET
    data = gen_data
    parser_cls = OfferFieldsParser
    model_to_build = OfferFields

    subcategory_type: SubcategoryType
    subcategory_id: int
    offer_id: int | None = None
