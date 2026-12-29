from __future__ import annotations


__all__ = ['GetProfilePage']


from funpayparsers.parsers.page_parsers import ProfilePageParser

from funpaybotengine.types.pages import ProfilePage
from funpaybotengine.methods.base import FunPayMethod
from funpaybotengine.client.session import HTTPMethod


class GetProfilePage(FunPayMethod[ProfilePage]):
    """
    Get the profile page of a user.

    :param user_id: User ID.
    :return: :class:`~funpaybotengine.types.pages.profile_page.ProfilePage` object.
    """

    path = lambda m, *_: f'users/{m.user_id}/'
    method = HTTPMethod.GET
    allow_anonymous = True
    allow_uninitialized = True
    parser_cls = ProfilePageParser
    model_to_build = ProfilePage

    user_id: int
