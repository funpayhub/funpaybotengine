from __future__ import annotations


__all__ = ['CalcLots']

from funpaybotengine.types.calc import CalcResult
from funpaybotengine.methods.base import FunPayJsonMethod
from funpaybotengine.client.session import HTTPMethod


class CalcLots(FunPayJsonMethod[CalcResult]):
    """
    Calculate buyer prices for a common (``lots``) offer.

    :param subcategory_id: Subcategory ID.
    :param price: Offer price without the FunPay fee, in the account currency.
    :return: :class:`~funpaybotengine.types.calc.CalcResult` with the price for each
        payment method (fee included) and the minimum price.
    """

    path = 'lots/calc'
    method = HTTPMethod.POST
    data = lambda m, *_: {'nodeId': m.subcategory_id, 'price': m.price}
    headers = {'X-Requested-With': 'XMLHttpRequest'}
    model_to_build = CalcResult

    subcategory_id: int
    price: float
