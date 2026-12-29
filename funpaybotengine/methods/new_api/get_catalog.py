from __future__ import annotations


__all__ = ['GetCatalog']

from funpaybotengine.methods.base import FunPayJsonMethod
from funpaybotengine.types.new_api import GetCatalogAPIResponse
from funpaybotengine.client.session import HTTPMethod


class GetCatalog(FunPayJsonMethod[GetCatalogAPIResponse]):
    """
    Get the catalog of all games and their sections.

    :return: :class:`~funpaybotengine.types.new_api.catalog.GetCatalogAPIResponse` object.
    """

    path = 'api/catalog/get'
    method = HTTPMethod.GET
    headers = {'Content-Type': 'application/json'}
    allow_anonymous = True
    allow_uninitialized = True
    model_to_build = GetCatalogAPIResponse
