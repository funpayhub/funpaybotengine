from __future__ import annotations

import time
from typing import TYPE_CHECKING, Any, Type, TypeVar, ParamSpec
from functools import wraps
from collections.abc import Callable, Iterable, Awaitable

from pydantic import ValidationError

from funpaybotengine.types import Message, PrivateChatPreview
from funpaybotengine.utils import tag
from funpaybotengine.loggers import runner_logger as logger
from funpaybotengine.exceptions import UnauthorizedError, BotUnauthenticatedError
from funpaybotengine.dispatching import RunnerEvent
from funpaybotengine.types.enums import OrderType, MessageType
from funpaybotengine.runner.config import RunnerConfig
from funpaybotengine.storage.inmemory import InMemoryStorage
from funpaybotengine.dispatching.events import builtin_events as be
from funpaybotengine.types.requests.runner import (
    NodeRequestObject,
    ChatBookmarksRequestObject,
    OrdersCountersRequestObject,
)
from funpaybotengine.exceptions.session_exceptions import (
    NotFoundError,
    BadRequestError,
    NewApiRequestError,
    UnexpectedHTTPStatusError,
)


if TYPE_CHECKING:
    from funpaybotengine.client.bot import Bot
    from funpaybotengine.storage.base import Storage
    from funpaybotengine.types.new_api import OrderInfo
    from funpaybotengine.types.updates import RunnerResponse
    from funpaybotengine.types.messages import MessageMeta


MAX_ORDERS_PER_REQUEST = 100


# {message type: (sale event, purchase event)}
_ORDER_EVENTS: dict[MessageType, tuple[Type[be.OrderEvent], Type[be.OrderEvent]]] = {
    MessageType.NEW_ORDER: (be.NewSale, be.NewPurchase),
    MessageType.ORDER_CLOSED: (be.SaleClosed, be.PurchaseClosed),
    MessageType.ORDER_CLOSED_BY_ADMIN: (be.SaleClosedByAdmin, be.PurchaseClosedByAdmin),
    MessageType.ORDER_REFUNDED: (be.SaleRefunded, be.PurchaseRefunded),
    MessageType.ORDER_PARTIALLY_REFUNDED: (be.SalePartiallyRefunded, be.PurchasePartiallyRefunded),
    MessageType.ORDER_REOPENED: (be.SaleReopened, be.PurchaseReopened),
}

_REVIEW_EVENTS: dict[MessageType, Type[be.ReviewEvent]] = {
    MessageType.NEW_FEEDBACK: be.NewReview,
    MessageType.NEW_FEEDBACK_REPLY: be.NewReviewReply,
    MessageType.FEEDBACK_CHANGED: be.ReviewChanged,
    MessageType.FEEDBACK_REPLY_CHANGED: be.ReviewReplyChanged,
    MessageType.FEEDBACK_DELETED: be.ReviewDeleted,
    MessageType.FEEDBACK_REPLY_DELETED: be.ReviewReplyDeleted,
}

_ORDER_RELATED = _ORDER_EVENTS.keys() | _REVIEW_EVENTS.keys()


debug = logger.debug

_P = ParamSpec('_P')
_R = TypeVar('_R')

_CALL = Callable[_P, Awaitable[_R]]


def attempts(amount: int = 0) -> Callable[[_CALL[_P, _R]], _CALL[_P, _R]]:
    def decorator(func: _CALL[_P, _R]) -> _CALL[_P, _R]:
        @wraps(func)
        async def inner(*args: _P.args, **kwargs: _P.kwargs) -> _R:
            current_amount = amount
            infinite = not current_amount

            while infinite or current_amount > 0:
                current_amount -= 1
                try:
                    return await func(*args, **kwargs)
                except UnauthorizedError:
                    raise
                except UnexpectedHTTPStatusError:
                    if not current_amount:
                        raise
            # This block is unreachable and only exists for type checkers
            raise RuntimeError('Unreachable code.')

        return inner

    return decorator


def resolve_order_type(meta: MessageMeta, userid: int) -> OrderType:
    """
    Determine whether an order is a sale or a purchase using message meta only.

    "Order reopened" and "order partially refunded" messages mention neither a buyer
    nor a seller, so ``OrderType.UNKNOWN`` is returned for them.
    """
    if meta.buyer_id:
        return OrderType.PURCHASE if meta.buyer_id == userid else OrderType.SALE
    if meta.seller_id:
        return OrderType.SALE if meta.seller_id == userid else OrderType.PURCHASE
    return OrderType.UNKNOWN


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

        self.session_storage = session_storage or InMemoryStorage()

    @attempts()
    async def _get_chat_bookmarks(self) -> RunnerResponse:
        result = await self.bot.runner_request(
            objects_to_request=[ChatBookmarksRequestObject(), OrdersCountersRequestObject()],
        )
        if not result.orders_counters or not result.orders_counters.data:
            raise BotUnauthenticatedError()
        return result

    @attempts()
    async def _get_node(self, objs: list[NodeRequestObject]) -> RunnerResponse:
        return await self.bot.runner_request(objects_to_request=objs)

    @attempts()
    async def _get_chat_history(self, chat_id: int) -> list[Message]:
        return await self.bot.get_chat_history(chat_id=chat_id)

    async def get_chat_histories(self, chat_ids: list[int]) -> dict[int, list[Message]]:
        messages: dict[int, list[Message]] = {}

        if self.config.keep_unread:
            for i in chat_ids:
                messages |= {i: await self._get_chat_history(i)}
            return messages

        objs = [NodeRequestObject(chat_id=i, runner_tag=tag()) for i in chat_ids]
        for i in range(0, len(objs), 10):
            result = await self._get_node(objs[i : i + 10])
            if not result.nodes:
                return {}

            for j in result.nodes:
                if not j.data or not j.data.node:  # just explicit check for mypy.
                    continue
                messages[j.data.node.id] = j.data.messages
        return messages

    async def init_chats(self) -> None:
        debug('Initializing chats...')
        result = await self._get_chat_bookmarks()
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

        response = await self._get_chat_bookmarks()
        if not response.chat_bookmarks or not response.chat_bookmarks.data:
            debug('No chats fetched.')
            return []

        chats = await self.get_changed_chats(
            response.chat_bookmarks.data.chat_previews, response.chat_bookmarks.tag
        )
        messages = await self.get_new_messages(chats)
        orders = await self.get_orders(m for chat in messages.values() for m in chat)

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
            events.extend(self.make_event(m, orders) for m in chat_messages)

        # State is saved only after everything is collected: if any of the requests above fails,
        # the same updates will be collected again on the next call.
        await self.session_storage.save_chat_previews(*(chat.chat_preview for chat in chats))
        self.chats_upd_ts = response.timestamp
        return events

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

    async def get_orders(self, messages: Iterable[Message]) -> dict[str, OrderInfo]:
        """
        Fetch info about orders mentioned in order and review messages.

        Orders whose type is known from messages and is disabled in config are not requested.
        Doesn't make any requests if there is nothing to fetch.
        """
        enabled = set()
        if self.config.discover_sales:
            enabled.add(OrderType.SALE)
        if self.config.discover_purchases:
            enabled.add(OrderType.PURCHASE)
        if not enabled:
            return {}

        types: dict[str, OrderType] = {}
        for m in messages:
            if m.meta.type not in _ORDER_RELATED or not m.meta.order_id:
                continue
            # Several messages may mention the same order, and only some of them reveal its type.
            if types.get(m.meta.order_id, OrderType.UNKNOWN) is OrderType.UNKNOWN:
                types[m.meta.order_id] = resolve_order_type(m.meta, self.bot.userid)

        to_fetch = [k for k, v in types.items() if v is OrderType.UNKNOWN or v in enabled]
        result: dict[str, OrderInfo] = {}
        for i in range(0, len(to_fetch), MAX_ORDERS_PER_REQUEST):
            batch = to_fetch[i : i + MAX_ORDERS_PER_REQUEST]
            debug('Fetching orders %s.', batch)
            try:
                result |= await self.bot.new_api_get_orders(*batch)
            except (BadRequestError, NotFoundError, NewApiRequestError, ValidationError):
                # Retrying won't help, and raising would block all further events.
                logger.error('Unable to fetch orders %s.', batch, exc_info=True)

        return {k: v for k, v in result.items() if v.order_type in enabled}

    def make_event(self, message: Message, orders: dict[str, OrderInfo]) -> be.NewMessage:
        meta = message.meta

        if meta.type in _REVIEW_EVENTS:
            review_event = _REVIEW_EVENTS[meta.type](object=message, tag=None).as_(self.bot)
            review_event._order_info = orders.get(meta.order_id or '')
            return review_event

        if meta.type in _ORDER_EVENTS:
            order = orders.get(meta.order_id or '')
            order_type = resolve_order_type(meta, self.bot.userid)
            if order_type is OrderType.UNKNOWN and order is not None:
                order_type = order.order_type

            if order_type is not OrderType.UNKNOWN:
                sale_cls, purchase_cls = _ORDER_EVENTS[meta.type]
                cls = sale_cls if order_type is OrderType.SALE else purchase_cls
                event = cls(object=message, tag=None).as_(self.bot)
                event._order_info = order
                return event

        return be.NewMessage(object=message, tag=None).as_(self.bot)
