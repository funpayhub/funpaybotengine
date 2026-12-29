from __future__ import annotations


__all__ = [
    'CatalogGame',
    'Catalog',
    'GetCatalogAPIResponse',
]

from typing import Any

from pydantic import field_validator
from funpayparsers.types import SubcategoryType

from funpaybotengine.types.base import FunPayObject


class CatalogGame(FunPayObject):
    """Game of the catalog."""

    game_id: int
    """Game ID."""

    name: str
    """Game name."""

    sections: dict[SubcategoryType, dict[int, str]]
    """Section names by section type and section ID."""

    @field_validator('sections', mode='before')
    @classmethod
    def _group_sections(cls, value: Any) -> Any:
        if not isinstance(value, list):
            return value

        types = {'lot': SubcategoryType.OFFERS, 'chip': SubcategoryType.CHIPS}
        result: dict[SubcategoryType, dict[int, str]] = {}
        for section in value:
            type_ = types.get(section['type_id'], SubcategoryType.UNKNOWN)
            result.setdefault(type_, {})[section['local_id']] = section['name']
        return result


class Catalog(FunPayObject):
    """Catalog of all games and their sections."""

    locale: str
    """Locale of the names."""

    games: dict[int, CatalogGame]
    """Games by game ID."""

    @field_validator('games', mode='before')
    @classmethod
    def _index_games(cls, value: Any) -> Any:
        if not isinstance(value, list):
            return value
        return {game['game_id']: game for game in value}


class GetCatalogAPIResponse(FunPayObject):
    """Result of :class:`~funpaybotengine.methods.new_api.GetCatalog`."""

    status: str
    """Response status."""

    data: Catalog
    """Catalog data."""
