from __future__ import annotations


__all__ = ('MyChipsPage',)


from funpaybotengine.types.offers import OfferFields
from funpaybotengine.types.pages.base import FunPayPage


class MyChipsPage(FunPayPage):
    """
    Page with the currency offers of the account in a subcategory
    (``https://funpay.com/chips/<subcategory_id>/trade``).
    """

    category_id: int | None
    """Category ID, if the page has it."""

    subcategory_id: int
    """Subcategory ID."""

    fields: OfferFields
    """Fields of the offers."""
