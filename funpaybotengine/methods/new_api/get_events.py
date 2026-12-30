from __future__ import annotations


__all__ = ['GetEvents']

from funpaybotengine.methods.base import FunPayJsonMethod
from funpaybotengine.types.new_api import GetEventsAPIResponse
from funpaybotengine.client.session import HTTPMethod


class GetEvents(FunPayJsonMethod[GetEventsAPIResponse]):
    """
    Get a batch of events from the event feed of the account.

    :param after: Cursor to get the events after. If ``None``, the batch has no events and its
        :attr:`~funpaybotengine.types.new_api.event.FeedEventsBatch.next_cursor` is the newest
        cursor. Defaults to ``None``.
    :return: :class:`~funpaybotengine.types.new_api.event.GetEventsAPIResponse` object.
    """

    path = 'api/events/get'
    method = HTTPMethod.GET
    data = lambda m, *_: {'after': m.after} if m.after is not None else {}
    headers = {'Content-Type': 'application/json'}
    model_to_build = GetEventsAPIResponse

    after: str | None = None
