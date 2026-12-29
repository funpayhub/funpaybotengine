from __future__ import annotations


__all__ = ('OfferPreview', 'OfferSeller', 'OfferFields')


from typing import Any, TypeVar, Annotated, ParamSpec
from types import MappingProxyType
from collections.abc import Mapping, Callable

from pydantic import Field, BaseModel, BeforeValidator
from funpayparsers.parsers.utils import parse_date_string

from funpaybotengine.types.base import FunPayObject, FunPayMutableObject
from funpaybotengine.types.common import MoneyValue


class OfferSeller(FunPayObject, BaseModel):
    """Seller of an offer."""

    id: int
    """User ID of the seller."""

    username: str
    """Username of the seller."""

    online: bool
    """Whether the seller is online."""

    avatar_url: str
    """URL of the seller avatar."""

    registration_date_text: str
    """Registration date of the seller (as human-readable text)."""

    rating: int
    """Number of stars. ``0`` if the seller has no rating."""

    reviews_amount: int
    """Number of reviews."""

    @property
    def registration_timestamp(self) -> int:
        """Registration timestamp of the seller. ``0`` if the date cannot be parsed."""
        try:
            return parse_date_string(self.registration_date_text)
        except ValueError:
            return 0


class OfferPreview(FunPayObject, BaseModel):
    """Offer preview."""

    id: int | str
    """Offer ID."""

    auto_delivery: bool
    """Whether auto delivery is enabled."""

    is_pinned: bool
    """Whether the offer is pinned to the top of the list."""

    title: str | None
    """Offer title, if any."""

    amount: int | None
    """Amount of goods, if specified."""

    unit: str | None
    """Unit of the amount, if specified."""

    price: MoneyValue
    """Offer price."""

    seller: OfferSeller | None
    """Seller of the offer. ``None`` if the offer is from a profile page."""

    other_data: Annotated[
        Mapping[str, str | int],
        BeforeValidator(MappingProxyType),
    ]
    """Additional data of the offer, such as the server ID or the side ID."""

    other_data_names: Annotated[
        Mapping[str, str],
        BeforeValidator(MappingProxyType),
    ]
    """
    Human-readable names of the :attr:`~funpaybotengine.types.offers.OfferPreview.other_data`
    values. Some values may have no name.
    """

    disabled: bool = False
    """Whether the offer is disabled."""


T = TypeVar('T')
P = ParamSpec('P')


def chips_only(func: Callable[P, T]) -> Callable[P, T]:
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> Any:
        obj: OfferFields = args[0]  # type: ignore
        if not obj.is_currency:
            raise RuntimeError(
                f'Instance of {obj.__class__.__name__} is not describing a chips lot fields.'
            )
        return func(*args, **kwargs)

    return wrapper


def common_only(func: Callable[P, T]) -> Callable[P, T]:
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> Any:
        obj: OfferFields = args[0]  # type: ignore
        if not obj.is_common:
            raise RuntimeError(f'Instance of {type(obj)!r} is not describing a common lot fields.')
        return func(*args, **kwargs)

    return wrapper


class OfferFields(FunPayMutableObject, BaseModel):
    """
    Form fields of an offer.

    Fields should be changed through the properties of this class, because they convert the values
    to the format FunPay expects. A field without a property may be changed with
    :meth:`~funpaybotengine.types.offers.OfferFields.set_field`.

    A field that is set to ``None`` is removed from
    :attr:`~funpaybotengine.types.offers.OfferFields.fields_dict`.

    Example:

    >>> fields = OfferFields(raw_source='{}', fields_dict={})
    >>> fields.title_ru = 'My Offer Name'
    >>> fields.fields_dict
    {'fields[summary][ru]': 'My Offer Name'}
    >>> fields.title_ru = None
    >>> fields.fields_dict
    {}
    """

    fields_dict: dict[str, str] = Field(default_factory=dict)
    """Values of the fields by field name."""

    fields_names: dict[str, str] = Field(default_factory=dict)
    """Human-readable labels of the fields by field name."""

    def model_post_init(self, *_args: Any, **_kwargs: Any) -> None:
        self.fields_dict.pop('csrf_token', None)

    def set_field(self, key: str, value: Any) -> None:
        """
        Set or remove the raw value of a field.

        It should be used only for fields without a property.

        :param key: Field name, such as ``'fields[summary][ru]'``.
        :param value: Value in the format that FunPay expects. If ``None``, the field is removed.
        """
        if value is None:
            self.fields_dict.pop(key, None)
        else:
            if not isinstance(value, str):
                value = str(value)
            self.fields_dict[key] = value

    def get_currency_amount(self, server_id: int, side_id: int) -> float | None:
        """
        Get the currency amount.

        Applicable for currency (``chips``) offers only.

        Field name: ``offer[<server_id>][<side_id>][amount]``.

        :param server_id: Server ID.
        :param side_id: Side ID.
        :return: Currency amount. ``None`` if it is not set.
        """
        if not self.fields_dict.get(f'offer[{server_id}][{side_id}][amount]'):
            return None
        return float(self.fields_dict[f'offer[{server_id}][{side_id}][amount]'])

    @chips_only
    def set_currency_amount(
        self,
        server_id: int,
        side_id: int,
        amount: int | float | None,
    ) -> None:
        """
        Set the currency amount.

        Applicable for currency (``chips``) offers only.

        Field name: ``offer[<server_id>][<side_id>][amount]``.

        :param server_id: Server ID.
        :param side_id: Side ID.
        :param amount: Currency amount. If ``None``, the field is removed.
        """
        self.set_field(f'offer[{server_id}][{side_id}][amount]', amount)

    def get_currency_price(self, server_id: int, side_id: int) -> float | None:
        """
        Get the currency price.

        Applicable for currency (``chips``) offers only.

        Field name: ``offer[<server_id>][<side_id>][price]``.

        :param server_id: Server ID.
        :param side_id: Side ID.
        :return: Currency price. ``None`` if it is not set.
        """
        if not self.fields_dict.get(f'offer[{server_id}][{side_id}][price]'):
            return None
        return float(self.fields_dict[f'offer[{server_id}][{side_id}][price]'])

    @chips_only
    def set_currency_price(self, server_id: int, side_id: int, price: int | float | None) -> None:
        """
        Set the currency price.

        Applicable for currency (``chips``) offers only.

        Field name: ``offer[<server_id>][<side_id>][price]``.

        :param server_id: Server ID.
        :param side_id: Side ID.
        :param price: Currency price. If ``None``, the field is removed.
        """
        self.set_field(f'offer[{server_id}][{side_id}][price]', price)

    def get_currency_status(self, server_id: int, side_id: int) -> bool:
        """
        Check whether the currency offer is active.

        Applicable for currency (``chips``) offers only.

        Field name: ``offer[<server_id>][<side_id>][active]``.

        :param server_id: Server ID.
        :param side_id: Side ID.
        :return: ``True`` if the offer is active, otherwise ``False``.
        """
        return self.fields_dict.get(f'offer[{server_id}][{side_id}][active]') == 'on'

    @chips_only
    def set_currency_status(self, server_id: int, side_id: int, status: bool | None) -> None:
        """
        Activate or deactivate the currency offer.

        Applicable for currency (``chips``) offers only.

        Field name: ``offer[<server_id>][<side_id>][active]``.

        :param server_id: Server ID.
        :param side_id: Side ID.
        :param status: ``True`` activates the offer, ``False`` deactivates it. If ``None``, the
            field is removed.
        """
        self.set_field(
            f'offer[{server_id}][{side_id}][active]',
            'on' if status else '' if status is not None else None,
        )

    @property
    def is_currency(self) -> bool:
        """Whether these are the fields of a currency (``chips``) offer."""
        return 'game' in self.fields_dict

    @property
    def is_common(self) -> bool:
        """Whether these are the fields of a common (``lots``) offer."""
        return 'game' not in self.fields_dict

    @property
    def subcategory_id(self) -> int | None:
        """
        Subcategory ID.

        Field name: ``node_id`` for common offers, ``chip`` for currency offers.
        """
        if self.is_currency:
            result = self.fields_dict.get('chip')
        else:
            result = self.fields_dict.get('node_id')
        if not result:
            return None
        return int(result)

    @subcategory_id.setter
    def subcategory_id(self, value: int | None) -> None:
        if self.is_currency:
            self.set_field('chip', value)
        else:
            self.set_field('node_id', value)

    @property
    def category_id(self) -> int | None:
        """
        Category ID.

        Applicable for currency (``chips``) offers only.

        Field name: ``game``.
        """
        if not self.fields_dict.get('game'):
            return None
        return int(self.fields_dict['game'])

    @category_id.setter
    @chips_only
    def category_id(self, value: int | None) -> None:
        self.set_field('game', value)

    @property
    def min_sum(self) -> float | None:
        """
        Minimum order total.

        Applicable for currency (``chips``) offers only.

        Field name: ``chip_min_sum``.
        """
        if not self.fields_dict.get('chip_min_sum'):
            return None
        return float(self.fields_dict['chip_min_sum'])

    @min_sum.setter
    @chips_only
    def min_sum(self, value: float | int | None) -> None:
        self.set_field('chip_min_sum', value)

    @property
    def offer_id(self) -> int | None:
        """
        Offer ID. To create a new offer, it must be ``0`` and
        :attr:`~funpaybotengine.types.offers.OfferFields.subcategory_id` must be set.

        Applicable for common (``lots``) offers only.

        Field name: ``offer_id``.
        """
        if not self.fields_dict.get('offer_id'):
            return None
        return int(self.fields_dict['offer_id'])

    @offer_id.setter
    @common_only
    def offer_id(self, offer_id: int | None) -> None:
        self.set_field('offer_id', offer_id)

    @property
    def title_ru(self) -> str | None:
        """
        Offer title (Russian).

        Applicable for common (``lots``) offers only.

        Field name: ``fields[summary][ru]``.
        """
        return self.fields_dict.get('fields[summary][ru]')

    @title_ru.setter
    @common_only
    def title_ru(self, value: str | None) -> None:
        self.set_field('fields[summary][ru]', value)

    @property
    def title_en(self) -> str | None:
        """
        Offer title (English).

        Applicable for common (``lots``) offers only.

        Field name: ``fields[summary][en]``.
        """
        return self.fields_dict.get('fields[summary][en]')

    @title_en.setter
    @common_only
    def title_en(self, value: str | None) -> None:
        self.set_field('fields[summary][en]', value)

    @property
    def desc_ru(self) -> str | None:
        """
        Offer description (Russian).

        Applicable for common (``lots``) offers only.

        Field name: ``fields[desc][ru]``.
        """
        return self.fields_dict.get('fields[desc][ru]')

    @desc_ru.setter
    @common_only
    def desc_ru(self, value: str | None) -> None:
        self.set_field('fields[desc][ru]', value)

    @property
    def desc_en(self) -> str | None:
        """
        Offer description (English).

        Applicable for common (``lots``) offers only.

        Field name: ``fields[desc][en]``.
        """
        return self.fields_dict.get('fields[desc][en]')

    @desc_en.setter
    @common_only
    def desc_en(self, value: str | None) -> None:
        self.set_field('fields[desc][en]', value)

    @property
    def payment_msg_ru(self) -> str | None:
        """
        Message sent to the buyer after payment (Russian).

        Applicable for common (``lots``) offers only.

        Field name: ``fields[payment_msg][ru]``.
        """
        return self.fields_dict.get('fields[payment_msg][ru]')

    @payment_msg_ru.setter
    @common_only
    def payment_msg_ru(self, value: str | None) -> None:
        self.set_field('fields[payment_msg][ru]', value)

    @property
    def payment_msg_en(self) -> str | None:
        """
        Message sent to the buyer after payment (English).

        Applicable for common (``lots``) offers only.

        Field name: ``fields[payment_msg][en]``.
        """
        return self.fields_dict.get('fields[payment_msg][en]')

    @payment_msg_en.setter
    @common_only
    def payment_msg_en(self, value: str | None) -> None:
        self.set_field('fields[payment_msg][en]', value)

    @property
    def images(self) -> list[int] | None:
        """
        Image IDs.

        Applicable for common (``lots``) offers only.

        Field name: ``fields[images]``.
        """
        images = self.fields_dict.get('fields[images]')
        if images is None:
            return None
        return [int(i) for i in images.split(',')]

    @images.setter
    @common_only
    def images(self, value: list[int] | None) -> None:
        self.set_field(
            'fields[images]',
            ','.join(str(i) for i in value) if value else None,
        )

    @property
    def secrets(self) -> list[str] | None:
        """
        Goods for auto delivery.

        Applicable for common (``lots``) offers only.

        Field name: ``fields[secrets]``.
        """
        goods = self.fields_dict.get('fields[secrets]')
        if goods is None:
            return None
        return goods.split('\n')

    @secrets.setter
    @common_only
    def secrets(self, value: list[str] | None) -> None:
        self.set_field('fields[secrets]', '\n'.join(value) if value else None)

    @property
    def active(self) -> bool:
        """
        Whether the offer is active.

        Applicable for common (``lots``) offers only.

        Field name: ``active``.
        """
        return self.fields_dict.get('active') == 'on'

    @active.setter
    @common_only
    def active(self, value: bool | None) -> None:
        self.set_field('active', 'on' if value else '' if value is not None else None)

    @property
    def auto_delivery(self) -> bool:
        """
        Whether auto delivery is enabled.

        Applicable for common (``lots``) offers only.

        Field name: ``auto_delivery``.
        """
        return self.fields_dict.get('auto_delivery') == 'on'

    @auto_delivery.setter
    @common_only
    def auto_delivery(self, value: bool | None) -> None:
        self.set_field('auto_delivery', 'on' if value else '' if value is not None else None)

    @property
    def deactivate_after_sale(self) -> bool:
        """
        Whether the offer is deactivated after a sale.

        Applicable for common (``lots``) offers only.

        Field name: ``deactivate_after_sale``.
        """
        return self.fields_dict.get('deactivate_after_sale') == 'on'

    @deactivate_after_sale.setter
    @common_only
    def deactivate_after_sale(self, value: bool | None) -> None:
        self.set_field(
            'deactivate_after_sale',
            'on' if value else '' if value is not None else None,
        )

    @property
    def price(self) -> float | None:
        """
        Offer price.

        Applicable for common (``lots``) offers only.

        Field name: ``price``.
        """
        if not self.fields_dict.get('price'):
            return None
        return float(self.fields_dict['price'])

    @price.setter
    @common_only
    def price(self, value: float) -> None:
        self.set_field('price', str(value))

    @property
    def amount(self) -> int | None:
        """
        Amount of goods.

        Applicable for common (``lots``) offers only.

        Field name: ``amount``.
        """
        if not self.fields_dict.get('amount'):
            return None
        return int(self.fields_dict['amount'])

    @amount.setter
    @common_only
    def amount(self, value: int | None) -> None:
        self.set_field('amount', value)
