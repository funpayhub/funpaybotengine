from __future__ import annotations


__all__ = ['FunPayNewApiMethod']

from typing import TYPE_CHECKING, Any, Generic
from abc import ABC

from funpaybotengine.exceptions import NewApiRequestError
from funpaybotengine.methods.base import MethodR, FunPayJsonMethod


if TYPE_CHECKING:
    from funpaybotengine.client.session.base import RawResponse


class FunPayNewApiMethod(FunPayJsonMethod[MethodR], Generic[MethodR], ABC):
    """
    Base class for methods of the new FunPay API.

    It raises :class:`~funpaybotengine.exceptions.session_exceptions.NewApiRequestError` if the
    response status is not ``SUCCESS`` or the response has no data.
    """

    async def parse_result(self, response: RawResponse[Any]) -> Any:
        """
        Decode the JSON response, check its status and get its data.

        :param response: :class:`~funpaybotengine.client.session.base.RawResponse` object.
        :return: Decoded data of the response.
        :raises json.JSONDecodeError: If the response is not valid JSON.
        :raises ~funpaybotengine.exceptions.session_exceptions.NewApiRequestError: If the
            response status is not ``SUCCESS`` or the response has no data.
        """
        result = await super().parse_result(response)
        status = result.get('status') if isinstance(result, dict) else None
        if status != 'SUCCESS' or 'data' not in result:
            raise NewApiRequestError(method=self, status=status, response=result)
        return result['data']
