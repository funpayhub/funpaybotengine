from __future__ import annotations

import time
from typing import TYPE_CHECKING, Any

from funpaybotengine.types import Message
from funpaybotengine.utils import tag
from funpaybotengine.loggers import runner_logger as logger
from funpaybotengine.methods import RunnerRequest
from funpaybotengine.exceptions import (
    NotFoundError,
    ForbiddenError,
    BadRequestError,
    InvalidResponseError,
    UnauthenticatedError,
    UnexpectedHTTPStatusError,
)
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


if TYPE_CHECKING:
    from funpaybotengine.client.bot import Bot
    from funpaybotengine.storage.base import Storage
    from funpaybotengine.types.new_api import OrderInfo
    from funpaybotengine.types.updates import RunnerResponse


MAX_CHATS_PER_REQUEST = 10
MAX_ORDERS_PER_REQUEST = 100


# {feed event type: (sale event, purchase event)}
_ORDER_EVENTS: dict[str, tuple[type[be.OrderEvent], type[be.OrderEvent]]] = {
    'order.paid': (be.NewSale, be.NewPurchase),
    'order.closed': (be.SaleClosed, be.PurchaseClosed),
    'order.refunded': (be.SaleRefunded, be.PurchaseRefunded),
    'order.partially_refunded': (be.SalePartiallyRefunded, be.PurchasePartiallyRefunded),
    'order.reopened': (be.SaleReopened, be.PurchaseReopened),
}

_REVIEW_EVENTS: dict[MessageType, type[be.ReviewEvent]] = {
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

    async def init_feed(self) -> None:
        """Save the newest cursor of the event feed, so that only later events are collected."""
        try:
            self.feed_cursor = (await self.bot.new_api_get_events()).next_cursor
        except (UnexpectedHTTPStatusError, InvalidResponseError):
            logger.error(
                'Unable to initialize the event feed. Some order events may be lost.',
                exc_info=True,
            )

    async def init_chats(self) -> None:
        """Save the current chats, so that only later messages are collected."""
        response = await self._get_updates()
        self.chats_upd_ts = response.timestamp
        if response.chat_bookmarks and response.chat_bookmarks.data:
            chats = response.chat_bookmarks.data.chat_previews
            await self.session_storage.save_chat_previews(*chats)
            debug('Initialized %d chats.', len(chats))

    async def get_events(self) -> list[RunnerEvent[Any]]:
        """Collect everything that happened since the last successful call."""
        response = await self._get_updates()

        # funpayparsers does not know this type of objects, so they are not parsed.
        feed = next((i for i in response.unknown_objects or () if i['type'] == 'events'), None)
        feed_tag = feed['tag'] if feed else self.feed_tag
        feed_cursor = self.feed_cursor
        order_events: list[be.OrderEvent] = []
        if feed and feed['data']:
            order_events, feed_cursor = await self._get_order_events(feed_tag)
        elif feed_tag != self.feed_tag:
            logger.warning('The event feed is unavailable. Order events are not collected.')

        chats = await self._get_changed_chats(response)
        events = [*await self._get_chat_events(chats), *order_events]
        await self._add_order_info(events)

        # State is saved only after everything is collected: if any of the requests above fails,
        # the same updates will be collected again on the next call.
        if response.chat_bookmarks and response.chat_bookmarks.data:
            await self.session_storage.save_chat_previews(*(i.chat_preview for i in chats))
            self.chats_upd_ts = response.timestamp
        self.feed_cursor, self.feed_tag = feed_cursor, feed_tag
        return events

    async def _get_updates(self) -> RunnerResponse:
        method = RunnerRequest(
            objects_to_request=[
                ChatBookmarksRequestObject(),
                OrdersCountersRequestObject(),
                EventsRequestObject(runner_tag=self.feed_tag),
            ],
        )
        response = (await method.execute(self.bot)).response_obj
        if not response.orders_counters or not response.orders_counters.data:
            raise UnauthenticatedError(method)
        return response

    async def _get_order_events(self, feed_tag: str) -> tuple[list[be.OrderEvent], str | None]:
        """
        Read new order events from the event feed. The saved cursor is not changed.

        :return: Order events and the cursor to read the next events after.
        """
        events: list[be.OrderEvent] = []
        cursor = self.feed_cursor
        while True:
            debug('Reading the event feed after cursor %s.', cursor)
            try:
                batch = await self.bot.new_api_get_events(after=cursor)
            except (NotFoundError, ForbiddenError, BadRequestError, InvalidResponseError):
                # Retrying won't help, and raising would block all other events.
                # The feed will be read from the same cursor when its runner tag changes.
                logger.error('Unable to read the event feed.', exc_info=True)
                return events, cursor

            if batch.cursor_expired:
                logger.warning('Event feed cursor %s expired. Some events may be lost.', cursor)

            for event in batch.events:
                if event.type in _ORDER_EVENTS and event.order:
                    sale_cls, purchase_cls = _ORDER_EVENTS[event.type]
                    cls = sale_cls if event.order.role == 'seller' else purchase_cls
                    events.append(cls(object=event, tag=feed_tag).as_(self.bot))
                else:
                    logger.warning('Unknown feed event skipped: %r.', event)

            if not batch.has_more or batch.next_cursor == cursor:
                return events, batch.next_cursor
            cursor = batch.next_cursor

    async def _get_changed_chats(self, response: RunnerResponse) -> list[be.ChatChanged]:
        if not response.chat_bookmarks or not response.chat_bookmarks.data:
            return []

        chats = response.chat_bookmarks.data.chat_previews
        saved_chats = await self.session_storage.get_chat_previews(*(i.id for i in chats))
        return [
            be.ChatChanged(old=old, object=new, tag=response.chat_bookmarks.tag).as_(self.bot)
            for old, new in zip(reversed(saved_chats), reversed(chats))
            if not old or old.last_message_id != new.last_message_id
        ]

    async def _get_chat_events(self, chats: list[be.ChatChanged]) -> list[RunnerEvent[Any]]:
        """Get events of the changed chats, each followed by events of its new messages."""
        histories = await self._get_chat_histories([i.chat_preview.id for i in chats])
        events: list[RunnerEvent[Any]] = []
        for chat in chats:
            chat_id, last_id = chat.chat_preview.id, chat.chat_preview.last_message_id
            old_last_id = chat.old.last_message_id if chat.old else 0
            messages = [
                m
                for m in histories[chat_id]
                if m.id <= last_id  # newer messages will be collected on the next call
                and (m.id > old_last_id if old_last_id else m.ts >= self.chats_upd_ts)
            ]
            debug('Chat %d: new messages: %s.', chat_id, [m.id for m in messages])

            if self.config.skip_bot_messages and messages:
                messages = [m for m in messages if not await self.bot.is_message_sent_by_bot(m)]
                if not messages:
                    continue

            events.append(chat)
            for m in messages:
                cls = _REVIEW_EVENTS.get(m.meta.type, be.NewMessage)
                events.append(cls(object=m, tag=None).as_(self.bot))
        return events

    async def _get_chat_histories(self, chat_ids: list[int]) -> dict[int, list[Message]]:
        if self.config.keep_unread:
            return {i: await self.bot.get_chat_history(chat_id=i) for i in chat_ids}

        histories: dict[int, list[Message]] = {}
        for i in range(0, len(chat_ids), MAX_CHATS_PER_REQUEST):
            batch = chat_ids[i : i + MAX_CHATS_PER_REQUEST]
            response = await self.bot.runner_request(
                [NodeRequestObject(chat_id=chat_id, runner_tag=tag()) for chat_id in batch]
            )
            for node in response.nodes or ():
                if node.data:
                    histories[node.data.node.id] = node.data.messages
        return histories

    async def _add_order_info(self, events: list[RunnerEvent[Any]]) -> None:
        related = [i for i in events if isinstance(i, be.OrderRelatedEvent) and i.order_id]
        order_ids = list(dict.fromkeys(i.order_id for i in related))
        orders: dict[str, OrderInfo] = {}
        for i in range(0, len(order_ids), MAX_ORDERS_PER_REQUEST):
            batch = order_ids[i : i + MAX_ORDERS_PER_REQUEST]
            try:
                orders |= await self.bot.new_api_get_orders(*batch)
            except (BadRequestError, NotFoundError, InvalidResponseError):
                # Retrying won't help, and raising would block all further events.
                logger.error('Unable to fetch orders %s.', batch, exc_info=True)

        for event in related:
            event._order_info = orders.get(event.order_id)
