from __future__ import annotations


__all__ = ['GetChatPage']


from funpayparsers.parsers.page_parsers import ChatPageParser

from funpaybotengine.methods.base import FunPayMethod
from funpaybotengine.client.session import HTTPMethod
from funpaybotengine.types.pages.chat_page import ChatPage


class GetChatPage(FunPayMethod[ChatPage]):
    """
    Get the chat page.

    :param chat_id: Chat ID or name.
    :return: :class:`~funpaybotengine.types.pages.chat_page.ChatPage` object.
    """

    path = 'chat/'
    method = HTTPMethod.GET
    data = lambda m, *_: {'node': str(m.chat_id)}
    allow_anonymous = True
    allow_uninitialized = True
    parser_cls = ChatPageParser
    model_to_build = ChatPage

    chat_id: int | str
