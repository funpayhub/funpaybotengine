from __future__ import annotations


__all__ = ['GetSettingsPage']


from funpayparsers.parsers.page_parsers import SettingsPageParser

from funpaybotengine.types.pages import SettingsPage
from funpaybotengine.methods.base import FunPayMethod
from funpaybotengine.client.session import HTTPMethod


class GetSettingsPage(FunPayMethod[SettingsPage]):
    """
    Get the account settings page.

    :return: :class:`~funpaybotengine.types.pages.settings_page.SettingsPage` object.
    """

    path = 'account/settings'
    method = HTTPMethod.GET
    allow_uninitialized = True
    parser_cls = SettingsPageParser
    model_to_build = SettingsPage
