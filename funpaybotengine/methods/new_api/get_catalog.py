from __future__ import annotations


__all__ = ['GetCatalog']

from funpaybotengine.types.new_api import Catalog
from funpaybotengine.client.session import HTTPMethod
from funpaybotengine.methods.new_api.base import FunPayNewApiMethod


class GetCatalog(FunPayNewApiMethod[Catalog]):
    """
    Get the catalog of all games and their sections.

    :return: :class:`~funpaybotengine.types.new_api.catalog.Catalog` object.
    """

    path = 'api/catalog/get'
    method = HTTPMethod.GET
    headers = {'Content-Type': 'application/json'}
    allow_anonymous = True
    allow_uninitialized = True
    model_to_build = Catalog
