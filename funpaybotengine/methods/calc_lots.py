from __future__ import annotations


__all__ = ['CalcLots']

from funpaybotengine.types.calc import CalcResult
from funpaybotengine.methods.base import FunPayJsonMethod
from funpaybotengine.client.session import HTTPMethod


class CalcLots(FunPayJsonMethod[CalcResult]):
    path = 'lots/calc'
    method = HTTPMethod.POST
    data = lambda m, *_: {'nodeId': m.subcategory_id, 'price': m.price}
    headers = {'X-Requested-With': 'XMLHttpRequest'}
    model_to_build = CalcResult

    subcategory_id: int
    price: float
