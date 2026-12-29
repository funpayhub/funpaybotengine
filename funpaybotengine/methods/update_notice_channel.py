from __future__ import annotations


__all__ = ['UpdateNoticeChannel']


from typing import TYPE_CHECKING, Any

from funpaybotengine.types.enums import NoticeChannel
from funpaybotengine.methods.base import FunPayMethod
from funpaybotengine.client.session.http_methods import HTTPMethod


if TYPE_CHECKING:
    from funpaybotengine.client.session.base import RawResponse


class UpdateNoticeChannel(FunPayMethod[bool]):
    """
    Turn the notifications of a channel on or off.

    :param channel: :class:`~funpaybotengine.types.enums.NoticeChannel` object.
    :param enabled: ``True`` turns the notifications on, ``False`` turns them off.
    :return: ``True``.
    """

    path = 'account/noticeChannel'
    method = HTTPMethod.POST
    data = lambda m, *_: {'channel': m.channel.value, 'active': int(m.enabled)}
    headers = {'X-Requested-With': 'XMLHttpRequest'}

    channel: NoticeChannel
    enabled: bool

    async def parse_result(self, response: RawResponse[Any]) -> bool:
        return True

    async def transform_result(self, parsing_result: Any, response: RawResponse[Any]) -> bool:
        return True
