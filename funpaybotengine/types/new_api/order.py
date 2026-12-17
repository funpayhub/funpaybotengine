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


def _deserialize_date(val: str | None | datetime) -> datetime | None:
    if val is None:
        return None

    if isinstance(val, datetime):
        return val

    if not isinstance(val, str):
        raise ValueError(f'Unexpected type {type(val).__name__!r}.')

    try:
        # Python 3.10 doesn't support Z postfix.
        return datetime.fromisoformat(val.replace('Z', '+00:00'))
    except Exception:
        raise ValueError(f'Unable to parse string {val!r}.')


def _serialize_datetime(val: datetime | None) -> str | None:
    if val is None:
        return None

    return val.isoformat(timespec='seconds')


class OrderInfoGame(FunPayObject):
    game_id: int
    name: str


class OrderInfoSection(FunPayObject):
    type_id: str  # known type ids: "chip", "lot".
    local_id: int

    @property
    def type(self) -> SubcategoryType:
        return (
            SubcategoryType.CHIPS
            if self.type_id == 'chip'
            else SubcategoryType.OFFERS
            if self.type_id == 'lot'
            else SubcategoryType.UNKNOWN
        )


class OrderInfoCounterparty(FunPayObject):
    user_id: int
    name: str


class OrderInfoChat(FunPayObject):
    node_name: str


class OrderInfoReview(FunPayObject):
    text: str | None = None
    rating: int | None = None
    reply: str | None = None
    hidden: bool


class OrderInfoNode(FunPayObject):
    node_id: int
    name: str


class OrderInfoChip(FunPayObject):
    chip_id: int
    name: str


class OrderInfoServer(FunPayObject):
    server_id: int
    name: str


class OrderInfoSide(FunPayObject):
    side_id: int
    name: str


class OrderInfoSecret(FunPayObject):
    value: str


class OrderInfoTypeData(FunPayObject):
    node: OrderInfoNode | None = None
    chip: OrderInfoChip | None = None
    auto_delivery: bool = False
    secrets: tuple[OrderInfoSecret, ...] = ()
    amount: int | float | None = None  # It is unknown whether this field can be `float` or `None`.
    player: str | None = None  # It is unknown whether this field can be `None`.
    server: OrderInfoServer | None = None
    side: OrderInfoSide | None = None


class OrderInfo(FunPayObject):
    order_uid: str
    game: OrderInfoGame
    section: OrderInfoSection
    buyer: OrderInfoCounterparty
    seller: OrderInfoCounterparty
    currency: str
    amount: float
    created_at: Annotated[
        datetime, BeforeValidator(_deserialize_date), PlainSerializer(_serialize_datetime)
    ]

    paid_at: Annotated[
        datetime | None,
        BeforeValidator(_deserialize_date),
        PlainSerializer(_serialize_datetime),
    ] = None

    closed_at: Annotated[
        datetime | None,
        BeforeValidator(_deserialize_date),
        PlainSerializer(_serialize_datetime),
    ] = None

    refunded_at: Annotated[
        datetime | None,
        BeforeValidator(_deserialize_date),
        PlainSerializer(_serialize_datetime),
    ] = None

    partially_refunded_at: Annotated[
        datetime | None,
        BeforeValidator(_deserialize_date),
        PlainSerializer(_serialize_datetime),
    ] = None

    # todo: find status code for partially refunded, if exists.
    status: Literal['paid', 'refunded', 'closed']
    role: Literal['buyer', 'seller']
    chat: OrderInfoChat
    review: OrderInfoReview | None = None
    type_data: OrderInfoTypeData

    @property
    def order_status(self) -> OrderStatus:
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
        return OrderType.SALE if self.role == 'seller' else OrderType.PURCHASE


class GetOrdersAPIResponse(FunPayObject):
    status: str
    data: dict[str, OrderInfo]
