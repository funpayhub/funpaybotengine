from __future__ import annotations


__all__ = ('TransactionPreview', 'TransactionInfo', 'TransactionPreviewsBatch')


from types import MappingProxyType
from collections.abc import Mapping

from pydantic import BaseModel, field_validator
from funpayparsers.parsers.utils import parse_date_string

from funpaybotengine.types.base import FunPayObject
from funpaybotengine.types.enums import PaymentMethod, TransactionFilter, TransactionStatus
from funpaybotengine.types.common import MoneyValue


class TransactionPreview(FunPayObject, BaseModel):
    """Transaction preview."""

    id: int
    """Transaction ID."""

    date_text: str
    """Transaction date (as human-readable text)."""

    desc: str
    """Transaction description."""

    status: TransactionStatus
    """Transaction status."""

    amount: MoneyValue
    """Transaction amount."""

    payment_method: PaymentMethod | None
    """Payment method, if applicable."""

    withdrawal_number: str | None
    """Card, phone or wallet number of the withdrawal, if applicable."""

    @property
    def timestamp(self) -> int:
        """Transaction timestamp. ``0`` if the date cannot be parsed."""
        try:
            return parse_date_string(self.date_text)
        except ValueError:
            return 0


class TransactionInfo(FunPayObject, BaseModel):
    """Transaction details."""

    status: TransactionStatus
    """Transaction status."""

    data: Mapping[str, str]
    """Transaction data by field name."""

    @field_validator('data', mode='before')
    @classmethod
    def _convert_to_immutable(cls, value: dict[str, str] | Mapping[str, str]) -> Mapping[str, str]:
        if isinstance(value, MappingProxyType):
            return value
        return MappingProxyType(dict(value))


class TransactionPreviewsBatch(FunPayObject, BaseModel):
    """Batch of up to 25 transactions."""

    transactions: tuple[TransactionPreview, ...]
    """Transactions of the batch, from the newest to the oldest."""

    user_id: int | None
    """ID of the user the transactions belong to."""

    filter: TransactionFilter | None
    """Filter that was applied while getting this batch."""

    @field_validator('filter', mode='before')
    @classmethod
    def _coerce_transaction_filter(
        cls,
        value: str | TransactionFilter | None,
    ) -> TransactionFilter | None:
        if value is None or isinstance(value, TransactionFilter):
            return value
        try:
            return TransactionFilter(value)
        except ValueError:
            return None

    next_transaction_id: int | None
    """
    ID of the transaction that the next batch starts from. ``None`` if this is the last batch.
    """

    async def next_batch(self) -> TransactionPreviewsBatch:
        """
        Get the next batch of transactions with the same filter.

        :return: :class:`~funpaybotengine.types.finances.TransactionPreviewsBatch` object with
            transactions from the newest to the oldest.
        :raises ValueError: If this is the last batch.
        """
        if not self.next_transaction_id:
            raise ValueError('Last batch.')

        return await self.get_bound_bot().get_transactions(
            from_transaction_id=self.next_transaction_id,
            filter=self.filter or '',
        )
