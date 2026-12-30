from __future__ import annotations


__all__ = (
    'UsageError',
    'BotNotBoundError',
    'BotNotInitializedError',
    'AnonymousBotError',
)

from typing import TYPE_CHECKING, Any

from .base import FunPayBotEngineError


if TYPE_CHECKING:
    from funpaybotengine.client.bot import Bot
    from funpaybotengine.methods.base import FunPayMethod


class UsageError(FunPayBotEngineError):
    """Base class for errors caused by incorrect use of the package."""


class BotNotBoundError(UsageError, RuntimeError):
    """
    Object is not bound to a :class:`~funpaybotengine.client.bot.Bot`.

    :param obj: Object that is not bound.
    """

    def __init__(self, obj: Any) -> None:
        self.obj = obj
        super().__init__(
            f'Instance of {obj.__class__.__name__} is not bound to any Bot instance.',
        )


class BotNotInitializedError(UsageError, RuntimeError):
    """
    Bot is not initialized.

    :meth:`~funpaybotengine.client.bot.Bot.update` must be called first.

    :param bot: :class:`~funpaybotengine.client.bot.Bot` object that is not initialized.
    """

    def __init__(self, bot: Bot) -> None:
        super().__init__(
            f'Bot instance {bot} is not initialized.\nUse `await bot.update()` to initialize it.',
        )


class AnonymousBotError(UsageError, RuntimeError):
    """
    Method cannot be executed by an anonymous bot.

    :param method: :class:`~funpaybotengine.methods.FunPayMethod` object that was not executed.
    """

    def __init__(self, method: FunPayMethod[Any]) -> None:
        super().__init__(f'Method {method.__class__.__name__!r} cannot be executed anonymously.')
        self.method = method
