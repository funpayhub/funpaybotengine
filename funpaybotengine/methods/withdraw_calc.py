from __future__ import annotations


__all__ = ['WithdrawCalc']

from typing import TYPE_CHECKING, Any

from pydantic import model_validator
from typing_extensions import Self

from funpaybotengine.methods.base import FunPayJsonMethod
from funpaybotengine.client.session import HTTPMethod
from funpaybotengine.types.withdraw import WithdrawCalcResult


if TYPE_CHECKING:
    from funpaybotengine.client import Bot


def make_data(m: WithdrawCalc, bot: Bot) -> dict[str, Any]:
    # The amount that has to be calculated is not sent at all — that is exactly how the
    # withdrawal form behaves: the field the user is not editing is dropped from the
    # request body, and FunPay returns it in the response.
    amount_field = 'amount_int' if m.amount_int is not None else 'amount_ext'
    amount_value = m.amount_int if m.amount_int is not None else m.amount_ext

    return {
        'preview': '1',
        'currency_id': m.currency_id,
        'ext_currency_id': m.ext_currency_id,
        'wallet': m.wallet,
        amount_field: amount_value,
    }


class WithdrawCalc(FunPayJsonMethod[WithdrawCalcResult]):
    """
    Calculate the amount of a withdrawal.

    Exactly one of ``amount_int`` and ``amount_ext`` must be set. FunPay calculates the other
    one.

    :param currency_id: ID of the balance currency, such as ``'rub'``.
    :param ext_currency_id: ID of the withdrawal method, such as ``'card_rub'`` or ``'fps'``.
    :param wallet: Card, phone or wallet number to withdraw to.
    :param amount_int: Amount to take from the FunPay balance. Defaults to ``None``.
    :param amount_ext: Amount to receive in the wallet. Defaults to ``None``.
    :return: :class:`~funpaybotengine.types.withdraw.WithdrawCalcResult` object with the
        calculated amount.
    :raises ValueError: If both amounts are set or both are ``None``.
    """

    path = 'withdraw/calc'
    method = HTTPMethod.POST
    data = make_data
    headers = {'X-Requested-With': 'XMLHttpRequest'}
    model_to_build = WithdrawCalcResult

    currency_id: str
    ext_currency_id: str
    wallet: str
    amount_int: float | None = None
    amount_ext: float | None = None

    @model_validator(mode='after')
    def _check_amounts(self) -> Self:
        if (self.amount_int is None) == (self.amount_ext is None):
            raise ValueError(
                'Exactly one of `amount_int` / `amount_ext` must be specified: '
                'FunPay calculates the one that is not passed.',
            )
        return self
