from __future__ import annotations


__all__ = ('CalcResult', 'MethodResult')


from typing import Any

from pydantic import Field, BaseModel, AliasChoices, field_validator
from funpayparsers.parsers import MoneyValueParser

from funpaybotengine.types.base import FunPayObject
from funpaybotengine.types.enums import Currency
from funpaybotengine.types.common import MoneyValue


class MethodResult(FunPayObject, BaseModel):
    """Calculated offer price for one payment method."""

    name: str = ''
    """Payment method name."""

    price: float = 0
    """Calculated price."""

    unit: str
    """Currency character of the price."""

    pos: int = Field(default=0, validation_alias=AliasChoices('pos', 'sort'))
    """Position of the payment method in the list."""

    @field_validator('price', mode='before')
    @classmethod
    def _validate_price(cls, value: Any) -> float:
        if isinstance(value, str):
            normalized = value.replace(' ', '').replace(',', '.')
            return float(normalized)
        return float(value)

    @property
    def price_money_value(self) -> MoneyValue:
        """Calculated price as a :class:`~funpaybotengine.types.common.MoneyValue` object."""
        return MoneyValue(
            raw_source=f'{self.price}{self.unit}', value=self.price, character=self.unit
        )

    @property
    def currency(self) -> Currency:
        """Currency of the price."""
        return Currency.from_character(self.unit)


class CalcResult(FunPayObject, BaseModel):
    """
    Result of :class:`~funpaybotengine.methods.CalcLots` and
    :class:`~funpaybotengine.methods.CalcChips`.
    """

    methods: list[MethodResult] = Field(default_factory=list)
    """Calculated prices, one for each payment method."""

    min_price: MoneyValue | None = None
    """Minimum price, if FunPay returned it."""

    error: bool | str | None = None
    """Error returned by FunPay, if any."""

    @field_validator('min_price', mode='before')
    @classmethod
    def _validate_min_price(cls, value: Any) -> dict[str, Any] | None:
        if value is None:
            return None

        result = MoneyValueParser(value).parse()
        return result.as_dict()
