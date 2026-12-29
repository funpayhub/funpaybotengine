from __future__ import annotations


__all__ = ('SrasInfoPage',)


from funpaybotengine.types.sras import SrasSectionRestriction
from funpaybotengine.types.enums import SubcategoryType
from funpaybotengine.types.pages.base import FunPayPage


class SrasInfoPage(FunPayPage):
    """
    Page with the limits on the seller rating shown in subcategories
    (https://funpay.com/sras/info).
    """

    restrictions: dict[SubcategoryType, dict[int, SrasSectionRestriction]]
    """Restrictions by subcategory type and subcategory ID."""
