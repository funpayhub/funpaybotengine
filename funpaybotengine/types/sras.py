from __future__ import annotations


__all__ = ('SrasSectionRestriction',)


from funpaybotengine.types.base import FunPayObject
from funpaybotengine.types.enums import SubcategoryType


class SrasSectionRestriction(FunPayObject):
    """Limit on the seller rating shown in a subcategory."""

    subcategory_id: int
    """Subcategory ID."""

    subcategory_type: SubcategoryType
    """Subcategory type."""

    max_rating: int
    """
    Maximum number of stars that FunPay shows for the seller in this subcategory, even if the real
    rating is higher.
    """
