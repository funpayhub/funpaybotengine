from __future__ import annotations


__all__ = ('ChatPage',)


from pydantic import BaseModel

from funpaybotengine.types.chat import Chat, PrivateChatInfo, PrivateChatPreview
from funpaybotengine.types.pages.base import FunPayPage


class ChatPage(FunPayPage, BaseModel):
    """Chat page (``https://funpay.com/chat/?node=<chat_name>``)."""

    chat_previews: tuple[PrivateChatPreview, ...] | None
    """Previews of private chats."""

    chat: Chat | None
    """Opened chat."""

    chat_info: PrivateChatInfo | None
    """Information about the interlocutor in the opened chat."""
