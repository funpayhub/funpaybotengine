from __future__ import annotations

import time
from typing import TYPE_CHECKING, Any, Type
from collections.abc import Iterable

from pydantic import ValidationError

from funpaybotengine.types import Message, PrivateChatPreview
from funpaybotengine.utils import tag
from funpaybotengine.loggers import runner_logger as logger
from funpaybotengine.exceptions import UnauthorizedError, BotUnauthenticatedError
from funpaybotengine.dispatching import RunnerEvent
from funpaybotengine.types.enums import MessageType
from funpaybotengine.runner.config import RunnerConfig
from funpaybotengine.storage.inmemory import InMemoryStorage
from funpaybotengine.dispatching.events import builtin_events as be
from funpaybotengine.types.requests.runner import (
    NodeRequestObject,
    EventsRequestObject,
    ChatBookmarksRequestObject,
    OrdersCountersRequestObject,
)
from funpaybotengine.exceptions.session_exceptions import (
    NotFoundError,
    ForbiddenError,
    BadRequestError,
    NewApiRequestError,
    UnexpectedHTTPStatusError,
)


if TYPE_CHECKING:
    from funpaybotengine.client.bot import Bot
    from funpaybotengine.storage.base import Storage
    from funpaybotengine.types.new_api import FeedEvent, OrderInfo
    from funpaybotengine.types.updates import RunnerResponse


MAX_ORDERS_PER_REQUEST = 100


# {feed event type: (sale event, purchase event)}
_ORDER_EVENTS: dict[str, tuple[Type[be.OrderEvent], Type[be.OrderEvent]]] = {
    'order.paid': (be.NewSale, be.NewPurchase),
    'order.closed': (be.SaleClosed, be.PurchaseClosed),
    'order.refunded': (be.SaleRefunded, be.PurchaseRefunded),
    'order.partially_refunded': (be.SalePartiallyRefunded, be.PurchasePartiallyRefunded),
    'order.reopened': (be.SaleReopened, be.PurchaseReopened),
}

_REVIEW_EVENTS: dict[MessageType, Type[be.ReviewEvent]] = {
    MessageType.NEW_FEEDBACK: be.NewReview,
    MessageType.NEW_FEEDBACK_REPLY: be.NewReviewReply,
    MessageType.FEEDBACK_CHANGED: be.ReviewChanged,
    MessageType.FEEDBACK_REPLY_CHANGED: be.ReviewReplyChanged,
    MessageType.FEEDBACK_DELETED: be.ReviewDeleted,
    MessageType.FEEDBACK_REPLY_DELETED: be.ReviewReplyDeleted,
}


debug = logger.debug


class EventCollector:
    """
    Collects updates from FunPay and transforms them into update objects
    compatible with funpaybotengine.
    """

    def __init__(
        self, bot: Bot, config: RunnerConfig, *, session_storage: Storage | None = None
    ) -> None:
        self.bot = bot
        self.config = config
        self.chats_upd_ts: int | float = time.time()
        self.feed_cursor: str | None = None
        self.feed_tag = ''

        self.session_storage = session_storage or InMemoryStorage()

    async def _get_events(self) -> RunnerResponse:
        result = await self.bot.runner_request(
            objects_to_request=[
                ChatBookmarksRequestObject(),
                OrdersCountersRequestObject(),
                EventsRequestObject(runner_tag=self.feed_tag),
            ],
        )
        if not result.orders_counters or not result.orders_counters.data:
            raise BotUnauthenticatedError()
        return result

    async def get_chat_histories(self, chat_ids: list[int]) -> dict[int, list[Message]]:
        messages: dict[int, list[Message]] = {}

        if self.config.keep_unread:
            for i in chat_ids:
                messages |= {i: await self.bot.get_chat_history(chat_id=i)}
            return messages

        objs = [NodeRequestObject(chat_id=i, runner_tag=tag()) for i in chat_ids]
        for i in range(0, len(objs), 10):
            result = await self.bot.runner_request(objects_to_request=objs[i : i + 10])
            if not result.nodes:
                return {}

            for j in result.nodes:
                if not j.data or not j.data.node:  # just explicit check for mypy.
                    continue
                messages[j.data.node.id] = j.data.messages
        return messages

    async def get_orders(self, order_ids: Iterable[str]) -> dict[str, OrderInfo]:
        to_fetch = list(dict.fromkeys(order_ids))
        result: dict[str, OrderInfo] = {}
        for i in range(0, len(to_fetch), MAX_ORDERS_PER_REQUEST):
            batch = to_fetch[i : i + MAX_ORDERS_PER_REQUEST]
            debug('Fetching orders %s.', batch)
            try:
                result |= await self.bot.new_api_get_orders(*batch)
            except (BadRequestError, NotFoundError, NewApiRequestError, ValidationError):
                # Retrying won't help, and raising would block all further events.
                logger.error('Unable to fetch orders %s.', batch, exc_info=True)

        return result

    async def init_feed(self) -> None:
        """Save the newest cursor of the event feed, so that only later events are collected."""
        debug('Initializing event feed...')
        try:
            self.feed_cursor = (await self.bot.new_api_get_events()).next_cursor
        except UnauthorizedError:
            raise
        except (UnexpectedHTTPStatusError, NewApiRequestError, ValidationError):
            logger.error(
                'Unable to initialize the event feed. Some order events may be lost.',
                exc_info=True,
            )

    async def init_chats(self) -> None:
        debug('Initializing chats...')
        result = await self._get_events()
        self.chats_upd_ts = result.timestamp
        if not result.chat_bookmarks:
            return

        chat_previews: list[PrivateChatPreview] = result.chat_bookmarks.data.chat_previews  # type: ignore[union-attr] # ->
        # -> chat_bookmarks will not be `False`. If chat_bookmarks is `False`
        # UnauthorizedError should be already raised.

        for i in chat_previews:
            debug('Chat %d/%s initialized. Last msg: %d.', i.id, i.username, i.last_message_id)
        await self.session_storage.save_chat_previews(*chat_previews)

    async def get_events(self) -> list[RunnerEvent[Any]]:
        debug('Getting events...')

        response = await self._get_events()

        # funpayparsers does not know this type of objects, so they are not parsed.
        feed = next((i for i in response.unknown_objects or () if i['type'] == 'events'), None)
        feed_events: list[FeedEvent] = []
        feed_cursor, feed_tag = self.feed_cursor, feed['tag'] if feed else self.feed_tag
        if feed and feed['data']:
            feed_events, feed_cursor = await self.get_feed_events()
        elif feed_tag != self.feed_tag:
            logger.warning('The event feed is unavailable. Order events are not collected.')

        chats: list[be.ChatChanged] = []
        if response.chat_bookmarks and response.chat_bookmarks.data:
            chats = await self.get_changed_chats(
                response.chat_bookmarks.data.chat_previews, response.chat_bookmarks.tag
            )
        else:
            debug('No chats fetched.')
        messages = await self.get_new_messages(chats)

        events: list[RunnerEvent[Any]] = []
        for chat in chats:
            chat_messages = messages[chat.chat_preview.id]
            if self.config.skip_bot_messages and chat_messages:
                chat_messages = [
                    m for m in chat_messages if not await self.bot.is_message_sent_by_bot(m)
                ]
                if not chat_messages:
                    continue
            events.append(chat)
            for m in chat_messages:
                cls = _REVIEW_EVENTS.get(m.meta.type, be.NewMessage)
                events.append(cls(object=m, tag=None).as_(self.bot))
        for i in feed_events:
            sale_cls, purchase_cls = _ORDER_EVENTS[i.type]
            order_cls = sale_cls if i.order and i.order.role == 'seller' else purchase_cls
            events.append(order_cls(object=i, tag=feed_tag).as_(self.bot))

        related = [i for i in events if isinstance(i, be.OrderRelatedEvent) and i.order_id]
        orders = await self.get_orders(i.order_id for i in related)
        for event in related:
            event._order_info = orders.get(event.order_id)

        # State is saved only after everything is collected: if any of the requests above fails,
        # the same updates will be collected again on the next call.
        if response.chat_bookmarks and response.chat_bookmarks.data:
            await self.session_storage.save_chat_previews(*(chat.chat_preview for chat in chats))
            self.chats_upd_ts = response.timestamp
        self.feed_cursor, self.feed_tag = feed_cursor, feed_tag
        return events

    async def get_feed_events(self) -> tuple[list[FeedEvent], str | None]:
        """
        Read new order events from the event feed. The saved cursor is not changed.

        :return: Order events and the cursor to read the next events after.
        """
        events: list[FeedEvent] = []
        cursor = self.feed_cursor
        while True:
            debug('Reading the event feed after cursor %s.', cursor)
            try:
                batch = await self.bot.new_api_get_events(after=cursor)
            except (
                NotFoundError,
                ForbiddenError,
                BadRequestError,
                NewApiRequestError,
                ValidationError,
            ):
                # Retrying won't help, and raising would block all other events.
                # The feed will be read from the same cursor when its runner tag changes.
                logger.error('Unable to read the event feed.', exc_info=True)
                return events, cursor

            if batch.cursor_expired:
                logger.warning('Event feed cursor %s expired. Some events may be lost.', cursor)

            for event in batch.events:
                if event.type in _ORDER_EVENTS and event.order:
                    events.append(event)
                else:
                    logger.warning('Unknown feed event skipped: %r.', event)

            is_last = not batch.has_more or batch.next_cursor == cursor
            cursor = batch.next_cursor
            if is_last:
                return events, cursor

    async def get_changed_chats(
        self, chats: list[PrivateChatPreview], tag: str
    ) -> list[be.ChatChanged]:
        cached_chats = await self.session_storage.get_chat_previews(*(i.id for i in chats))
        debug('Fetched %d chats (%d cached).', len(chats), len(cached_chats))

        result = []
        for old, new in zip(reversed(cached_chats), reversed(chats)):
            if old and old.last_message_id == new.last_message_id:
                continue

            c_last = old.last_message_id if old else -1
            debug('Chat %d/%s changed: %d->%d.', new.id, new.username, c_last, new.last_message_id)
            result.append(be.ChatChanged(old=old, object=new, tag=tag).as_(self.bot))

        debug('Total chats changed: %d.', len(result))
        return result

    async def get_new_messages(self, chats: list[be.ChatChanged]) -> dict[int, list[Message]]:
        histories = await self.get_chat_histories([i.chat_preview.id for i in chats])
        result = {}
        for chat in chats:
            chat_id = chat.chat_preview.id
            result[chat_id] = [m for m in histories[chat_id] if self._is_new(m, chat)]
            debug('Chat %d: new messages: %s.', chat_id, [m.id for m in result[chat_id]])
        return result

    def _is_new(self, message: Message, chat: be.ChatChanged) -> bool:
        if message.id > chat.chat_preview.last_message_id:
            return False  # will be collected on the next call
        if chat.old and chat.old.last_message_id:
            return message.id > chat.old.last_message_id
        return message.ts >= self.chats_upd_ts
