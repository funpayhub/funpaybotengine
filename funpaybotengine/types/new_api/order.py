from __future__ import annotations


__all__ = [
    'OrderInfoGame',
    'OrderInfoSection',
    'OrderInfoCounterparty',
    'OrderInfoChat',
    'OrderInfoReview',
    'OrderInfoNode',
    'OrderInfoChip',
    'OrderInfoServer',
    'OrderInfoSide',
    'OrderInfoSecret',
    'OrderInfoTypeData',
    'OrderInfo',
    'GetOrdersAPIResponse',
]

from typing import Literal, Annotated
from datetime import datetime

from pydantic import BeforeValidator, PlainSerializer
from funpayparsers.types import OrderStatus, SubcategoryType

from funpaybotengine.types.base import FunPayObject
from funpaybotengine.types.enums import OrderType

from ._utils import deserialize_date, serialize_datetime


class OrderInfoGame(FunPayObject):
    """Category (game) of an order."""

    game_id: int
    """Category ID."""

    name: str
    """Category name."""


class OrderInfoSection(FunPayObject):
    """Section of an order."""

    type_id: str  # known type ids: "chip", "lot".
    """Section type ID. Known values are ``'chip'`` and ``'lot'``."""

    local_id: int
    """Section ID within its type."""

    @property
    def type(self) -> SubcategoryType:
        """Section type as a :class:`~funpaybotengine.types.enums.SubcategoryType` object."""
        return (
            SubcategoryType.CHIPS
            if self.type_id == 'chip'
            else SubcategoryType.OFFERS
            if self.type_id == 'lot'
            else SubcategoryType.UNKNOWN
        )


class OrderInfoCounterparty(FunPayObject):
    """Buyer or seller of an order."""

    user_id: int
    """User ID."""

    name: str
    """Username."""


class OrderInfoChat(FunPayObject):
    """Chat of an order."""

    node_name: str
    """Chat name."""


class OrderInfoReview(FunPayObject):
    """Review of an order."""

    text: str | None = None
    """Review text."""

    rating: int | None = None
    """Number of stars."""

    reply: str | None = None
    """Reply of the seller."""

    hidden: bool
    """Whether the review is hidden."""


class OrderInfoNode(FunPayObject):
    """Common (``lots``) subcategory of an order."""

    node_id: int
    """Subcategory ID."""

    name: str
    """Subcategory name."""


class OrderInfoChip(FunPayObject):
    """Currency (``chips``) subcategory of an order."""

    chip_id: int
    """Subcategory ID."""

    name: str
    """Subcategory name."""


class OrderInfoServer(FunPayObject):
    """Game server of an order."""

    server_id: int
    """Server ID."""

    name: str
    """Server name."""


class OrderInfoSide(FunPayObject):
    """Game side of an order."""

    side_id: int
    """Side ID."""

    name: str
    """Side name."""


class OrderInfoSecret(FunPayObject):
    """Automatically delivered item of an order."""

    value: str
    """Item content."""


class OrderInfoTypeData(FunPayObject):
    """Order data that depends on the section type."""

    node: OrderInfoNode | None = None
    """Common (``lots``) subcategory, if any."""

    chip: OrderInfoChip | None = None
    """Currency (``chips``) subcategory, if any."""

    auto_delivery: bool = False
    """Whether auto delivery is enabled."""

    secrets: tuple[OrderInfoSecret, ...] = ()
    """Automatically delivered items."""

    amount: int | float | None = None  # It is unknown whether this field can be `float` or `None`.
    """Amount of goods."""

    player: str | None = None  # It is unknown whether this field can be `None`.
    """Name of the player (character) to deliver the goods to."""

    server: OrderInfoServer | None = None
    """Game server, if any."""

    side: OrderInfoSide | None = None
    """Game side, if any."""


class OrderInfo(FunPayObject):
    """Order."""

    order_uid: str
    """Order ID."""

    game: OrderInfoGame
    """Category (game) of the order."""

    section: OrderInfoSection
    """Section of the order."""

    buyer: OrderInfoCounterparty
    """Buyer."""

    seller: OrderInfoCounterparty
    """Seller."""

    currency: str
    """Currency code of the order."""

    amount: float
    """Order total."""

    created_at: Annotated[
        datetime, BeforeValidator(deserialize_date), PlainSerializer(serialize_datetime)
    ]
    """Time when the order was created."""

    paid_at: Annotated[
        datetime | None,
        BeforeValidator(deserialize_date),
        PlainSerializer(serialize_datetime),
    ] = None
    """Time when the order was paid, if it was."""

    closed_at: Annotated[
        datetime | None,
        BeforeValidator(deserialize_date),
        PlainSerializer(serialize_datetime),
    ] = None
    """Time when the order was closed, if it was."""

    refunded_at: Annotated[
        datetime | None,
        BeforeValidator(deserialize_date),
        PlainSerializer(serialize_datetime),
    ] = None
    """Time when the order was refunded, if it was."""

    partially_refunded_at: Annotated[
        datetime | None,
        BeforeValidator(deserialize_date),
        PlainSerializer(serialize_datetime),
    ] = None
    """Time when the order was partially refunded, if it was."""

    # todo: find status code for partially refunded, if exists.
    status: Literal['paid', 'refunded', 'closed']
    """Order status."""

    role: Literal['buyer', 'seller']
    """Role of the account in the order."""

    chat: OrderInfoChat
    """Chat of the order."""

    review: OrderInfoReview | None = None
    """Review of the order, if any."""

    description: str
    """Order description."""

    type_data: OrderInfoTypeData
    """Data that depends on the section type."""

    @property
    def order_status(self) -> OrderStatus:
        """Order status as a :class:`~funpaybotengine.types.enums.OrderStatus` object."""
        return (
            OrderStatus.PAID
            if self.status == 'paid'
            else OrderStatus.COMPLETED
            if self.status == 'closed'
            else OrderStatus.REFUNDED
            if self.status == 'refunded'
            else OrderStatus.UNKNOWN
        )

    @property
    def order_type(self) -> OrderType:
        """Order type as a :class:`~funpaybotengine.types.enums.OrderType` object."""
        return OrderType.SALE if self.role == 'seller' else OrderType.PURCHASE


class GetOrdersAPIResponse(FunPayObject):
    """Result of :class:`~funpaybotengine.methods.new_api.GetOrders`."""

    status: str
    """Response status."""

    data: dict[str, OrderInfo]
    """Orders by order ID."""
