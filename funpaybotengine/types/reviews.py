from __future__ import annotations


__all__ = ('Review', 'ReviewsBatch')


from pydantic import BaseModel
from funpayparsers.parsers.utils import parse_date_string

from funpaybotengine.types.base import FunPayObject
from funpaybotengine.types.common import MoneyValue


class Review(FunPayObject, BaseModel):
    """Review from a profile page or an order page."""

    rating: int | None
    """Number of stars."""

    text: str | None
    """Review text."""

    order_total: MoneyValue | None
    """Approximate total of the order. FunPay may round it significantly."""

    category_str: str | None
    """Name of the order category."""

    sender_username: str | None
    """Username of the review author."""

    sender_id: int | None
    """ID of the review author."""

    sender_avatar_url: str | None
    """URL of the avatar of the review author."""

    order_id: str | None
    """Order ID."""

    date_text: str | None
    """Relative date of the order in the page language, such as ``2 months ago``."""

    reply: str | None
    """Reply of the seller."""

    @property
    def timestamp(self) -> int:
        """
        Review timestamp. ``0`` if the date cannot be parsed.

        Available only for reviews that the account received or wrote.
        """
        if self.date_text is None:
            return 0
        try:
            return parse_date_string(self.date_text)
        except ValueError:
            return 0


class ReviewsBatch(FunPayObject, BaseModel):
    """Batch of up to 25 reviews."""

    reviews: tuple[Review, ...]
    """Reviews of the batch, from the newest to the oldest."""

    user_id: int | None
    """ID of the user who received the reviews."""

    filter: str | None
    """
    Filter that was applied while getting this batch: a rating from ``'1'`` to ``'5'`` or an empty
    string if there was no filter.
    """

    next_review_id: str | None
    """ID of the review that the next batch starts from. ``None`` if this is the last batch."""

    async def next_batch(self) -> ReviewsBatch:
        """
        Get the next batch of reviews with the same filter.

        :return: :class:`~funpaybotengine.types.reviews.ReviewsBatch` object with reviews from the
            newest to the oldest.
        :raises ValueError: If this is the last batch or
            :attr:`~funpaybotengine.types.reviews.ReviewsBatch.user_id` is ``None``.
        """
        if not self.next_review_id:
            raise ValueError('Last batch.')

        if self.user_id is None:
            raise ValueError('Unknown user id.')

        return await self.get_bound_bot().get_reviews(
            user_id=self.user_id,
            from_review_id=self.next_review_id,
            filter=self.filter or '',
        )
