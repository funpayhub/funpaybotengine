from __future__ import annotations


__all__ = ('MyOffersPage',)


from funpaybotengine.types.offers import OfferPreview
from funpaybotengine.types.pages.base import FunPayPage


class MyOffersPage(FunPayPage):
    """
    Page with the common offers of the account in a subcategory
    (``https://funpay.com/lots/<subcategory_id>/trade``).
    """

    category_id: int | None
    """Category ID, if the page has it."""

    subcategory_id: int
    """Subcategory ID."""

    offers: dict[int | str, OfferPreview]
    """Offers of the account by offer ID."""
