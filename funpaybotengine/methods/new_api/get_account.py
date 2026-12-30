from __future__ import annotations


__all__ = ['GetAccount']

from funpaybotengine.types.new_api import Account
from funpaybotengine.client.session import HTTPMethod
from funpaybotengine.methods.new_api.base import FunPayNewApiMethod


class GetAccount(FunPayNewApiMethod[Account]):
    """
    Get the account data.

    :return: :class:`~funpaybotengine.types.new_api.account.Account` object.
    """

    path = 'api/account/get'
    method = HTTPMethod.GET
    headers = {'Content-Type': 'application/json'}
    model_to_build = Account
