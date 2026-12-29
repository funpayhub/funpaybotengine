from __future__ import annotations


__all__ = ['Logout']


from typing import TYPE_CHECKING, Any

from funpaybotengine.methods.base import FunPayMethod
from funpaybotengine.client.session.http_methods import HTTPMethod


if TYPE_CHECKING:
    from funpaybotengine.client.session.base import RawResponse


class Logout(FunPayMethod[bool]):
    """
    Log out of the account.

    The golden key of the account becomes invalid.

    :param logout_token: Logout token, such as
        :attr:`~funpaybotengine.client.bot.Bot.logout_token`.
    :return: ``True`` if FunPay deleted the golden key, otherwise ``False``.
    """

    path = 'account/logout'
    method = HTTPMethod.GET
    data = lambda m, *_: {'token': m.logout_token}
    expected_status_codes = (200, 302)

    logout_token: str

    async def parse_result(self, response: RawResponse[Any]) -> bool:
        return response.cookies.get('golden_key') == 'deleted'

    async def transform_result(self, parsing_result: bool, response: RawResponse[Any]) -> bool:
        return parsing_result
