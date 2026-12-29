from __future__ import annotations


__all__ = ('Category', 'Subcategory')

from pydantic import BaseModel

from funpaybotengine.types.base import FunPayObject
from funpaybotengine.types.enums import SubcategoryType


class Category(FunPayObject, BaseModel):
    """Category (game) from the main page."""

    id: int
    """Category ID."""

    name: str
    """Category name."""

    subcategories: tuple['Subcategory', ...]
    """Subcategories of the category."""

    location: str | None = None
    """Location of the category, such as ``RU``. ``None`` if the category has no locations."""

    @property
    def full_name(self) -> str:
        """Category name with the location, if there is one."""
        if self.location is None:
            return self.name
        return f'{self.name} ({self.location})'


class Subcategory(FunPayObject, BaseModel):
    """Subcategory."""

    id: int
    """
    Subcategory ID.

    .. warning::
        IDs are unique only within a subcategory type. A common (``lots``) subcategory and a
        currency (``chips``) subcategory may have the same ID.
    """

    name: str
    """Subcategory name."""

    type: SubcategoryType
    """Subcategory type."""

    offers_amount: int | None
    """Number of offers in the subcategory. Available only on the subcategory page."""
