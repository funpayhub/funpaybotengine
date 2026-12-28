from __future__ import annotations


__all__ = ['CalcChips']

from funpaybotengine.types.calc import CalcResult
from funpaybotengine.methods.base import FunPayJsonMethod
from funpaybotengine.client.session import HTTPMethod


class CalcChips(FunPayJsonMethod[CalcResult]):
    """
    Calculate buyer prices for a currency (``chips``) offer.

    :param game_id: Category (game) ID.
    :param price: Offer price without the FunPay fee, in the account currency.
    :return: :class:`~funpaybotengine.types.calc.CalcResult` with the price for each
        payment method (fee included) and the minimum price.
    """

    path = 'chips/calc'
    method = HTTPMethod.POST
    data = lambda m, *_: {'game': m.game_id, 'price': m.price}
    headers = {'X-Requested-With': 'XMLHttpRequest'}
    model_to_build = CalcResult

    game_id: int
    price: float
