from __future__ import annotations


__all__ = ['CheckBanned']

from typing import TYPE_CHECKING

from funpaybotengine.methods.base import FunPayMethod
from funpaybotengine.client.session import HTTPMethod


if TYPE_CHECKING:
    from funpaybotengine.client import Bot, Response, RawResponse


class CheckBanned(FunPayMethod[bool]):
    """
    Check whether the account is banned.

    :return: ``True`` if the account is banned, otherwise ``False``.
    """

    path = 'account/blocked'
    method = HTTPMethod.GET
    expected_status_codes = [200, 404]
    allow_uninitialized = True

    async def parse_result(self, response: RawResponse[bool]) -> bool:
        return response.status_code == 200

    async def transform_result(self, parsing_result: bool, response: RawResponse[bool]) -> bool:
        return parsing_result

    async def execute(self, as_: Bot) -> Response[bool]:
        return await as_.make_request(self, skip_update=True)
