from __future__ import annotations


__all__ = ['GetOfferPage']


from funpayparsers.parsers.page_parsers import OfferPageParser

from funpaybotengine.types.pages import OfferPage
from funpaybotengine.methods.base import FunPayMethod
from funpaybotengine.client.session import HTTPMethod


class GetOfferPage(FunPayMethod[OfferPage]):
    """
    Get the offer page.

    :param offer_id: Offer ID. It must be an ``int`` for a common (``lots``) offer and a
        ``str`` for a currency (``chips``) offer.
    :return: :class:`~funpaybotengine.types.pages.offer_page.OfferPage` object.
    """

    path = lambda m, *_: ('lots' if isinstance(m.offer_id, int) else 'chips') + '/offer'
    method = HTTPMethod.GET
    data = lambda m, *_: {'id': str(m.offer_id)}
    allow_anonymous = True
    allow_uninitialized = True
    parser_cls = OfferPageParser
    model_to_build = OfferPage

    offer_id: int | str
