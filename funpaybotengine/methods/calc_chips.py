from __future__ import annotations


__all__ = ['CalcChips']

from funpaybotengine.types.calc import CalcResult
from funpaybotengine.methods.base import FunPayJsonMethod
from funpaybotengine.client.session import HTTPMethod


class CalcChips(FunPayJsonMethod[CalcResult]):
    path = 'chips/calc'
    method = HTTPMethod.POST
    data = lambda m, *_: {'game': m.game_id, 'price': m.price}
    headers = {'X-Requested-With': 'XMLHttpRequest'}
    model_to_build = CalcResult

    game_id: int
    price: float
