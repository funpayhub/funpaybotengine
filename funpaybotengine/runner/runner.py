from __future__ import annotations


__all__ = [
    'Runner',
    'EventsPack',
]

import time
import asyncio
from typing import TYPE_CHECKING, Any
from dataclasses import field, dataclass
from collections.abc import AsyncGenerator

from funpaybotengine.loggers import runner_logger as logger
from funpaybotengine.exceptions import UnauthenticatedError
from funpaybotengine.storage.base import Storage
from funpaybotengine.dispatching.events import BotAuthenticatedEvent, BotUnauthenticatedEvent

from .config import Backoff, RunnerConfig
from ..storage import InMemoryStorage
from ..dispatching import NewEventsPack
from .event_collector import EventCollector


if TYPE_CHECKING:
    from funpaybotengine.client.bot import Bot
    from funpaybotengine.dispatching.events import RunnerEvent, BotEngineEvent


events_pack_id = 0


@dataclass
class EventsPack:
    events: list[RunnerEvent[Any] | BotEngineEvent[Any]]
    data: dict[Any, Any] = field(default_factory=dict)
    id: int = field(init=False, default=0)

    def __post_init__(self) -> None:
        global events_pack_id
        if not self.id:
            events_pack_id += 1
            self.id = events_pack_id


class Runner:
    def __init__(self, bot: Bot) -> None:
        self._bot = bot

    @property
    def bot(self) -> Bot:
        return self._bot

    async def listen(
        self,
        config: RunnerConfig | None = None,
        session_storage: Storage | None = None,
    ) -> AsyncGenerator[tuple[RunnerEvent[Any] | BotEngineEvent[Any], EventsPack], None]:
        config = config if config is not None else RunnerConfig()
        storage = session_storage if session_storage is not None else InMemoryStorage()
        collector = EventCollector(self.bot, config, session_storage=storage)
        backoff = Backoff(config.backoff_config)

        initialized = False
        authenticated = True

        while True:
            start = time.monotonic()
            pack = EventsPack([])
            error: Exception | None = None

            try:
                if not initialized:
                    if collector.feed_cursor is None:
                        await collector.init_feed()
                    await collector.init_chats()
                    initialized = True

                pack.events.extend(await collector.get_events())
                if backoff.attempt:
                    backoff.attempt = 0
                    logger.info('Connection established. Continuing collecting events.')
                if not authenticated:
                    authenticated = True
                    pack.events.insert(0, BotAuthenticatedEvent(object=None))
                pack.events.insert(0, NewEventsPack(object=pack.id))

            except UnauthenticatedError as e:
                error = e
                backoff.attempt += 1
                logger.warning('Bot is unauthenticated. Current attempt: %d.', backoff.attempt)
                if authenticated:
                    authenticated = False
                    pack.events = [BotUnauthenticatedEvent(object=e)]

            except Exception as e:
                error = e
                backoff.attempt += 1
                logger.error(
                    'Failed to collect events. Current attempt: %d.',
                    backoff.attempt,
                    exc_info=True,
                )

            for i in pack.events:
                yield i, pack

            if error is not None and not await config.on_error(error, backoff):
                logger.warning('Listening is stopped by the `on_error` hook.')
                return

            await _sleep(start, config.interval)


async def _sleep(start_time: int | float, interval: int | float) -> None:
    time_to_sleep = interval - (time.monotonic() - start_time)
    if time_to_sleep > 0:
        await asyncio.sleep(time_to_sleep)
