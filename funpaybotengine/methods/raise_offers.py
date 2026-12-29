from __future__ import annotations


__all__ = ['RaiseOffers']

from typing import TYPE_CHECKING, Any
from collections.abc import Sequence

from pydantic import Field
from typing_extensions import Annotated

from funpaybotengine.methods.base import FunPayJsonMethod
from funpaybotengine.types.common import RaiseOffersResponse
from funpaybotengine.client.session.http_methods import HTTPMethod


if TYPE_CHECKING:
    from funpaybotengine.client.session.base import RawResponse


class RaiseOffers(FunPayJsonMethod[RaiseOffersResponse]):
    """
    Raise the account's common (``lots``) offers of the specified category.

    :param category_id: Category (game) ID.
    :param subcategory_ids: IDs of the subcategories to raise offers in. There must be at least
        one ID.
    :return: :class:`~funpaybotengine.types.common.RaiseOffersResponse` object with the result
        and the time until the next raise.
    """

    path = 'lots/raise'
    method = HTTPMethod.POST
    data = lambda m, *_: {
        'game_id': m.category_id,
        'node_id': m.subcategory_ids[0],
        'node_ids[]': m.subcategory_ids,
    }
    headers = {'X-Requested-With': 'XMLHttpRequest'}
    model_to_build = RaiseOffersResponse

    category_id: int
    subcategory_ids: Annotated[Sequence[int], Field(min_length=1)]

    async def parse_result(self, response: RawResponse[bool]) -> dict[str, Any]:
        data = await super().parse_result(response)
        return {'raw_source': response.raw_response} | data  # type: ignore[no-any-return]
        # it will be dict. If it is not dict, the exception will be raised in transform_result
