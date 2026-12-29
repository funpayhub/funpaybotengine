from __future__ import annotations


__all__ = ['GetAccount']

from funpaybotengine.methods.base import FunPayJsonMethod
from funpaybotengine.types.new_api import GetAccountAPIResponse
from funpaybotengine.client.session import HTTPMethod


class GetAccount(FunPayJsonMethod[GetAccountAPIResponse]):
    """
    Get the account data.

    :return: :class:`~funpaybotengine.types.new_api.account.GetAccountAPIResponse` object.
    """

    path = 'api/account/get'
    method = HTTPMethod.GET
    headers = {'Content-Type': 'application/json'}
    model_to_build = GetAccountAPIResponse
