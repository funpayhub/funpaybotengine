from __future__ import annotations


__all__ = ['GetAccount']

import json
from typing import TYPE_CHECKING, Any

from funpaybotengine.methods.base import FunPayMethod
from funpaybotengine.types.new_api import GetAccountAPIResponse
from funpaybotengine.client.session import HTTPMethod


if TYPE_CHECKING:
    from funpaybotengine.client import RawResponse


class GetAccount(FunPayMethod[GetAccountAPIResponse]):
    path = 'api/account/get'
    method = HTTPMethod.GET
    headers = {'Content-Type': 'application/json'}
    model_to_build = GetAccountAPIResponse

    async def parse_result(self, response: RawResponse[GetAccountAPIResponse]) -> dict[str, Any]:
        return json.loads(response.raw_response)  # type: ignore # always dict
