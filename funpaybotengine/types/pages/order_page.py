from __future__ import annotations


__all__ = ('OrderPage',)


import re
from typing import Annotated
from types import MappingProxyType
from collections.abc import Mapping

from pydantic import BaseModel, BeforeValidator
from funpayparsers.parsers.utils import parse_money_value_string

from funpaybotengine.types.chat import Chat
from funpaybotengine.types.enums import OrderStatus, SubcategoryType
from funpaybotengine.types.common import MoneyValue
from funpaybotengine.types.reviews import Review
from funpaybotengine.types.pages.base import FunPayPage


class OrderPage(FunPayPage, BaseModel):
    """Order page (``https://funpay.com/orders/<order_id>/``)."""

    order_id: str
    """Order ID."""

    order_status: OrderStatus
    """Order status."""

    delivered_goods: tuple[str, ...] | None
    """Goods delivered automatically. ``None`` if there are none."""

    images: tuple[str, ...] | None
    """URLs of the attached images. ``None`` if there are none."""

    order_subcategory_id: int
    """ID of the order subcategory."""

    order_subcategory_type: SubcategoryType
    """Type of the order subcategory."""

    data: Annotated[Mapping[str, str], BeforeValidator(OrderPage._convert_to_immutable)]
    """Values of the order parameters by parameter name, in the page language."""

    review: Review | None
    """Order review."""

    chat: Chat
    """Chat with the counterparty."""

    @staticmethod
    def _convert_to_immutable(value: dict[str, str]) -> MappingProxyType[str, str]:
        return MappingProxyType(value)

    def _first_found(self, names: list[str]) -> str | None:
        for i in names:
            if self.data.get(i) is not None:
                return self.data[i]
        return None

    @property
    def short_description(self) -> str | None:
        """Short description (title) of the order."""
        return self._first_found(['short description', 'краткое описание', 'короткий опис'])

    @property
    def full_description(self) -> str | None:
        """Detailed description of the order."""
        return self._first_found(['detailed description', 'подробное описание', 'докладний опис'])

    @property
    def amount(self) -> int | None:
        """Amount of goods in the order."""
        amount_str = self._first_found(['amount', 'количество', 'кількість'])
        if not amount_str:
            return None
        return int(re.search(r'\d+', amount_str).group())  # type: ignore[union-attr]
        # always has \d+

    @property
    def open_date_text(self) -> str | None:
        """Date when the order was opened (as human-readable text)."""
        date_str = self._first_found(['open', 'открыт', 'відкрито'])
        if not date_str:
            return None
        return date_str.split('\n')[0].strip()

    @property
    def close_date_text(self) -> str | None:
        """Date when the order was closed (as human-readable text)."""
        date_str = self._first_found(['closed', 'закрыт', 'закрито'])
        if not date_str:
            return None
        return date_str.split('\n')[0].strip()

    @property
    def order_category_name(self) -> str | None:
        """Name of the order category."""
        return self._first_found(['game', 'игра', 'гра'])

    @property
    def order_subcategory_name(self) -> str | None:
        """Name of the order subcategory."""
        return self._first_found(['category', 'категория', 'категорія'])

    @property
    def order_total(self) -> MoneyValue | None:
        """Order total."""
        value = self._first_found(['total', 'сумма', 'сума'])
        if not value:
            return None
        money_value_string = parse_money_value_string(value)
        return MoneyValue.model_validate(money_value_string).as_(self.bot)
