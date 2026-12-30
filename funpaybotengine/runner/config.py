from __future__ import annotations


__all__ = ('RunnerConfig', 'BackoffConfig', 'Backoff', 'OnErrorHookProto', 'always_retry_hook')


import asyncio
from typing import Protocol
from dataclasses import dataclass


class OnErrorHookProto(Protocol):
    async def __call__(self, error: Exception, backoff: Backoff, /) -> bool:
        pass


async def always_retry_hook(error: Exception, backoff: Backoff, /) -> bool:
    await backoff.sleep()
    return True


@dataclass(frozen=True)
class BackoffConfig:
    min_delay: float = 6.0
    max_delay: float = 18.0
    factor: float = 1.3

    def __post_init__(self) -> None:
        if self.max_delay <= self.min_delay:
            raise ValueError('`max_delay` must be greater than `min_delay`.')
        if self.factor <= 1:
            raise ValueError('`factor` must be greater than 1')


@dataclass
class RunnerConfig:
    interval: int | float = 4.0
    """
    Interval between updates requests.
    Must be more than ``0``.
    
    Defaults to ``4.0``.
    """

    keep_unread: bool = False
    """
    Whether to preserve the unread status of chats when getting updates.

    If ``False`` (default), a batch method is used: up to 10 chats can be requested in a single
    request, but they will be marked as read.

    If ``True``, only one chat can be fetched per request to keep it unread.  
    With high incoming message volume this leads to many requests and may cause
    ``429 Too Many Requests`` errors.
    """

    skip_bot_messages: bool = True
    """
    Whether to skip new messages sent by ``Bot.send_message`` (see ``Bot.is_message_sent_by_bot``).

    If ``True`` (default), there are no ``NewMessage`` events for them, and no ``ChatChanged``
    event for a chat whose only new messages they are.
    """

    on_error: OnErrorHookProto = always_retry_hook
    """
    Async hook that decides whether to continue after an error while getting updates.

    It gets the error and a :class:`~funpaybotengine.runner.config.Backoff`, and must return
    ``True`` to try again or ``False`` to stop listening. If the hook raises an exception,
    listening stops with that exception.

    The hook should wait before returning ``True``, for example with
    :meth:`Backoff.sleep() <funpaybotengine.runner.config.Backoff.sleep>`. There is always at
    least :attr:`~funpaybotengine.runner.config.RunnerConfig.interval` between attempts.

    By default, the runner waits and always tries again.
    """

    backoff_config: BackoffConfig = BackoffConfig()

    def __post_init__(self) -> None:
        if self.interval < 0:
            raise ValueError('`interval` must be greater than 0.')


class Backoff:
    """
    Delays between attempts to get updates after errors.

    :param config: Settings of the delays.
    """

    def __init__(self, config: BackoffConfig) -> None:
        self.config = config
        self.attempt = 0
        """Number of failed attempts in a row. It is set by the runner."""

    async def sleep(self) -> None:
        """Wait before the next attempt. The more failed attempts, the longer the delay."""
        delay = self.config.min_delay
        for _ in range(1, self.attempt):
            delay = min(delay * self.config.factor, self.config.max_delay)
        await asyncio.sleep(delay)
