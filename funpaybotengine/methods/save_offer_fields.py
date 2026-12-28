from __future__ import annotations


__all__ = ['SaveOfferFields']

import json
from typing import Any

from funpayparsers.parsers import OfferFieldsParser

from funpaybotengine.methods.base import FunPayJsonMethod
from funpaybotengine.types.offers import OfferFields
from funpaybotengine.client.session import HTTPMethod, RawResponse
from funpaybotengine.exceptions.method_exceptions import InvalidOfferFieldsError


class SaveOfferFields(FunPayJsonMethod[bool]):
    """
    Get offer fields method.

    Returns ``funpaybotengine.types.pages.OrderPage`` obj.
    """

    path = lambda m, *_: (
        'chips/saveOffers' if 'chip' in m.offer_fields.fields_dict else 'lots/offerSave'
    )
    method = HTTPMethod.POST
    data = lambda m, *_: m.offer_fields.fields_dict
    headers = {'X-Requested-With': 'XMLHttpRequest'}
    parser_cls = OfferFieldsParser

    offer_fields: OfferFields

    async def parse_result(self, response: RawResponse[Any]) -> bool | dict[str, Any]:
        try:
            return await super().parse_result(response)  # type: ignore[no-any-return]
            # it will be dict. If it is not dict, the exception will be raised in transform_result
        except json.decoder.JSONDecodeError:
            return True

    async def transform_result(
        self, parsing_result: bool | dict[str, Any], response: RawResponse[Any]
    ) -> bool:
        if isinstance(parsing_result, bool):
            return parsing_result

        if not parsing_result.get('error'):
            return True

        error_msg = str(parsing_result.get('msg', '')) or str(parsing_result.get('error'))
        fields: list[list[str]] = parsing_result.get('errors', [])
        try:
            fields_dict = dict(fields)
        except Exception:
            fields_dict = {}

        raise InvalidOfferFieldsError(error_msg, fields_dict)
