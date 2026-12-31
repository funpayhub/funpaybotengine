from __future__ import annotations


__all__ = ['GetChatHistory']

from typing import TYPE_CHECKING, Any

from funpayparsers.types import Message as ParserMessage
from funpayparsers.parsers import MessagesParser

from funpaybotengine.methods.base import FunPayJsonMethod
from funpaybotengine.client.session import HTTPMethod
from funpaybotengine.types.messages import Message


if TYPE_CHECKING:
    from funpaybotengine.client.session.base import RawResponse


class GetChatHistory(FunPayJsonMethod[list[Message]]):
    """
    Get up to 100 messages from the chat history.

    :param chat_name: Chat name, such as ``users-1-2``.
    :param before_message_id: Only messages with an ID lower than this one are returned.
        Defaults to ``999999999999999999``, which returns the latest messages.
    :return: List of :class:`~funpaybotengine.types.messages.Message` objects, from the
        oldest to the newest.
    """

    path = 'chat/history'
    method = HTTPMethod.GET
    data = lambda m, *_: {'node': m.chat_name, 'last_message': str(m.before_message_id)}
    headers = {'X-Requested-With': 'XMLHttpRequest'}
    context = lambda m, *_: {'chat_name': m.chat_name}
    allow_anonymous = True
    allow_uninitialized = True

    chat_name: str
    before_message_id: int = 999999999999999999

    async def parse_result(self, response: RawResponse[Any]) -> list[ParserMessage]:
        chat = (await super().parse_result(response))['chat']
        node = chat.get('node') or {}
        return MessagesParser(
            '\n'.join(i['html'] for i in chat['messages']),
            context={'chat_id': node.get('id'), 'chat_name': node.get('name')},
        ).parse()

    async def transform_result(
        self, parsing_result: list[ParserMessage], response: RawResponse[Any]
    ) -> list[Message]:
        context = await self.get_full_context(response)
        return [Message.model_validate(i, context=context) for i in parsing_result]
