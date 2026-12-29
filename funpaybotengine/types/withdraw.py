from __future__ import annotations


__all__ = ('WithdrawCalcResult',)


from typing import Any

from pydantic import BaseModel, field_validator

from funpaybotengine.types.base import FunPayObject


class WithdrawCalcResult(FunPayObject, BaseModel):
    """
    Result of :class:`~funpaybotengine.methods.WithdrawCalc`.

    Contains only the amount calculated by FunPay. The amount passed in the request is ``None``.
    """

    amount_int: float | None = None
    """Amount to be taken from the FunPay balance, if calculated."""

    amount_ext: float | None = None
    """Amount to be received in the wallet, with the fee deducted, if calculated."""

    @field_validator('amount_int', 'amount_ext', mode='before')
    @classmethod
    def _validate_amount(cls, value: Any) -> float | None:
        if value is None or value == '':
            return None
        if isinstance(value, str):
            normalized = value.replace('\xa0', '').replace(' ', '').replace(',', '.')
            return float(normalized)
        return float(value)
