from __future__ import annotations


__all__ = ('AccountError', 'UnauthenticatedError', 'BannedError')

from typing import TYPE_CHECKING, Any

from .base import FunPayBotEngineError


if TYPE_CHECKING:
    from funpaybotengine.methods.base import FunPayMethod


class AccountError(FunPayBotEngineError):
    """
    Base class for errors caused by the state of the account.

    :param method: :class:`~funpaybotengine.methods.FunPayMethod` object that was executed.
    """

    def __init__(self, method: FunPayMethod[Any]) -> None:
        super().__init__(method)
        self.method = method


class UnauthenticatedError(AccountError, RuntimeError):
    """Golden key is invalid or expired."""

    def __str__(self) -> str:
        return 'Invalid golden key (maybe it is expired?).'


class BannedError(AccountError, RuntimeError):
    """Account is banned."""

    def __str__(self) -> str:
        return 'Account is banned.'
