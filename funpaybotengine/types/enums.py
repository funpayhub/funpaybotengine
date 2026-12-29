from __future__ import annotations


__all__ = [
    'TransactionFilter',
    'OrderType',
    'NoticeChannel',
    'RunnerDataType',
    'SubcategoryType',
    'OrderStatus',
    'Currency',
    'TransactionStatus',
    'MessageType',
    'BadgeType',
    'PaymentMethod',
    'Language',
]

from enum import Enum, auto

from funpayparsers.types.enums import (
    Currency,
    Language,
    BadgeType,
    MessageType,
    OrderStatus,
    PaymentMethod,
    RunnerDataType,
    SubcategoryType,
    TransactionStatus,
)


class TransactionFilter(str, Enum):
    """Transaction types to filter the transaction list by."""

    ALL = ''
    """All transactions."""

    PAYMENT = 'payment'
    """Payment transactions."""

    WITHDRAW = 'withdraw'
    """Withdrawal transactions."""

    ORDER = 'order'
    """Order-related transactions."""

    OTHER = 'other'
    """Other transactions."""


class OrderType(Enum):
    """Order types from the point of view of the account."""

    SALE = auto()
    """The account is the seller."""

    PURCHASE = auto()
    """The account is the buyer."""

    UNKNOWN = auto()
    """Unknown type."""


class NoticeChannel(Enum):
    """Notification channels."""

    EMAIL = 1
    """Email notifications."""

    PUSH = 2
    """Push notifications."""

    TELEGRAM = 3
    """Telegram notifications."""
