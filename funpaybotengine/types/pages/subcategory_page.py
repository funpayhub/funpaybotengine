from __future__ import annotations


__all__ = ('SubcategoryPage',)


from pydantic import BaseModel

from funpaybotengine.types.enums import SubcategoryType
from funpaybotengine.types.offers import OfferPreview
from funpaybotengine.types.categories import Subcategory
from funpaybotengine.types.pages.base import FunPayPage


class SubcategoryPage(FunPayPage, BaseModel):
    """Subcategory page (``https://funpay.com/<lots/chips>/<subcategory_id>/``)."""

    category_id: int
    """Category ID."""

    subcategory_id: int
    """Subcategory ID."""

    subcategory_type: SubcategoryType
    """Subcategory type."""

    related_subcategories: tuple[Subcategory, ...] | None
    """Subcategories of the same category, including this one, if the page has them."""

    offers: tuple[OfferPreview, ...] | None
    """Offers of the subcategory."""
