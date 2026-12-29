from __future__ import annotations


__all__ = ('MainPage',)

from pydantic import BaseModel

from funpaybotengine.types.chat import Chat
from funpaybotengine.types.categories import Category
from funpaybotengine.types.pages.base import FunPayPage


class MainPage(FunPayPage, BaseModel):
    """Main page (https://funpay.com)."""

    last_categories: tuple[Category, ...]
    """Recently opened categories."""

    categories: tuple[Category, ...]
    """All categories."""

    secret_chat: Chat | None
    """Secret chat (ID: ``2``, name: ``'flood'``). ``None`` on the English version of the page."""
