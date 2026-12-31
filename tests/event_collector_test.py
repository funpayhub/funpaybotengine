from __future__ import annotations

import asyncio
from typing import Any, cast
from types import SimpleNamespace

import pytest
from funpaybotengine import Bot
from funpaybotengine.types import OrderType, OrderStatus
from funpaybotengine.methods import RunnerRequest
from funpaybotengine.exceptions import (
    BannedError,
    NetworkError,
    NotFoundError,
    ForbiddenError,
    BadRequestError,
    FunPayServerError,
    NewApiRequestError,
    InvalidResponseError,
    UnauthenticatedError,
    RateLimitExceededError,
)
from funpaybotengine.types.chat import PrivateChatPreview
from funpaybotengine.dispatching import Router, Dispatcher, FinalOrderStatusFilter
from funpaybotengine.runner.config import Backoff, RunnerConfig, BackoffConfig
from funpaybotengine.runner.runner import Runner, EventsPack
from funpaybotengine.types.new_api import FeedEvent, OrderInfo, FeedEventsBatch
from funpaybotengine.types.messages import Message, MessageMeta, MessageType
from funpaybotengine.dispatching.events import (
    NewEventsPack,
    BotAuthenticatedEvent,
    BotUnauthenticatedEvent,
    builtin_events as e,
)
from funpaybotengine.runner.event_collector import EventCollector


ME, OTHER, CHAT_ID, CHAT = 1, 2, 5, 'users-1-2'


def order_data(order_id: str, role: str) -> dict[str, Any]:
    me, other = {'user_id': ME, 'name': 'me'}, {'user_id': OTHER, 'name': 'other'}
    return {
        'order_uid': order_id,
        'game': {'game_id': 55, 'name': 'Warface'},
        'section': {'type_id': 'lot', 'local_id': 154},
        'buyer': me if role == 'buyer' else other,
        'seller': me if role == 'seller' else other,
        'currency': 'RUB',
        'amount': '1.00',
        'created_at': '2026-11-06T10:44:32Z',
        'paid_at': '2026-11-06T10:45:14Z',
        'closed_at': None,
        'status': 'paid',
        'role': role,
        'chat': {'node_name': CHAT},
        'review': None,
        'description': '',
        'type_data': {'amount': '1', 'player': ''},
    }


class FakeBot(Bot):
    """Bot with fake FunPay: orders starting with `S` are sales, with `P` - purchases."""

    def __init__(self) -> None:
        super().__init__('golden_key')
        self._userid = ME
        self.messages: list[Message] = []
        self.order_requests: list[tuple[str, ...]] = []
        self.orders_error: Exception | None = None
        self.feed: list[FeedEvent] = []
        self.feed_page_size = 100
        self.feed_available = True
        self.feed_requests: list[str | None] = []
        self.feed_errors: list[Exception | None] = []
        self.feed_expired = False
        self.runner_tags: list[str] = []
        self.runner_errors: list[Exception | None] = []
        self.has_chats = True
        self.is_authenticated = True

    async def make_request(self, method: Any, *_: Any, **__: Any) -> Any:
        assert isinstance(method, RunnerRequest)
        return SimpleNamespace(response_obj=self.get_updates(method.objects_to_request))

    def get_updates(self, objects_to_request: Any) -> Any:
        error = self.runner_errors.pop(0) if self.runner_errors else None
        if error is not None:
            raise error

        if len(objects_to_request) == 3:  # chat bookmarks + orders counters + events
            self.runner_tags.append(objects_to_request[2].runner_tag)
            last_id = max((m.id for m in self.messages), default=10)
            data = SimpleNamespace(chat_previews=[chat_preview(last_id)])
            feed_tag = f'feed{len(self.feed)}'
            feed = {'type': 'events', 'id': ME, 'tag': feed_tag, 'data': self.feed_available}
            return SimpleNamespace(
                timestamp=100,
                orders_counters=SimpleNamespace(data=self.is_authenticated),
                chat_bookmarks=SimpleNamespace(tag='tag', data=data) if self.has_chats else None,
                unknown_objects=(feed,) if feed_tag != self.runner_tags[-1] else None,
            )

        node = SimpleNamespace(node=SimpleNamespace(id=CHAT_ID, name=CHAT), messages=self.messages)
        return SimpleNamespace(nodes=[SimpleNamespace(data=node)])

    async def new_api_get_orders(self, *order_ids: str) -> dict[str, OrderInfo]:
        self.order_requests.append(order_ids)
        if self.orders_error is not None:
            raise self.orders_error

        roles = {'S': 'seller', 'P': 'buyer'}
        return {
            i: OrderInfo.model_validate(order_data(i, roles[i[0]]))
            for i in order_ids
            if i[0] in roles
        }

    async def new_api_get_events(self, after: str | None = None) -> FeedEventsBatch:
        self.feed_requests.append(after)
        error = self.feed_errors.pop(0) if self.feed_errors else None
        if error is not None:
            raise error

        start = len(self.feed) if after is None else int(after)
        end = min(start + self.feed_page_size, len(self.feed))
        return FeedEventsBatch(
            events=tuple(self.feed[start:end]),
            next_cursor=str(end),
            has_more=end < len(self.feed),
            cursor_expired=self.feed_expired,
        )

    async def get_sales(self, *_: Any, **__: Any) -> Any:
        raise AssertionError('Sales page must not be requested.')

    async def get_purchases(self, *_: Any, **__: Any) -> Any:
        raise AssertionError('Purchases page must not be requested.')


def chat_preview(last_message_id: int) -> PrivateChatPreview:
    return PrivateChatPreview.model_construct(
        id=CHAT_ID, name=CHAT, username='other', last_message_id=last_message_id
    )


def message(id: int, type: MessageType, order_id: str | None = None, **meta: Any) -> Message:
    return Message(
        id=id,
        is_heading=True,
        sender_id=0,
        sender_username='FunPay',
        badge=None,
        send_date_text='',
        text='',
        image_url=None,
        chat_id=CHAT_ID,
        chat_name=CHAT,
        meta=MessageMeta(type=type, order_id=order_id, **meta),
    )


def feed_event(type: str, order_id: str | None) -> FeedEvent:
    """Orders starting with `S` are sales, with `P` - purchases."""
    return FeedEvent.model_validate(
        {
            'cursor': '0',
            'type': type,
            'created_at': '2026-12-30T07:58:51Z',
            'order': order_id
            and {'order_uid': order_id, 'role': 'buyer' if order_id[0] == 'P' else 'seller'},
        }
    )


def paid(order_id: str) -> FeedEvent:
    return feed_event('order.paid', order_id)


def review(id: int, order_id: str) -> Message:
    return message(id, MessageType.NEW_FEEDBACK, order_id)


async def make_collector(bot: FakeBot, **config: Any) -> EventCollector:
    collector = EventCollector(bot, RunnerConfig(**config))
    await collector.init_feed()
    await collector.session_storage.save_chat_previews(chat_preview(10))
    bot.feed_requests.clear()
    return collector


def collect(bot: FakeBot, *items: Message | FeedEvent, **config: Any) -> list[Any]:
    async def inner() -> list[Any]:
        collector = await make_collector(bot, **config)
        bot.messages = [i for i in items if isinstance(i, Message)]
        bot.feed = [i for i in items if isinstance(i, FeedEvent)]
        return await collector.get_events()

    return asyncio.run(inner())


def http_error(cls: type[Exception]) -> Exception:
    return cls(cast(Any, SimpleNamespace(path='api', expected_status_codes=(200,))))


def new_api_error() -> Exception:
    return NewApiRequestError(
        cast(Any, SimpleNamespace(path='api')), cast(Any, SimpleNamespace()), 'ERROR'
    )


@pytest.fixture
def bot() -> FakeBot:
    return FakeBot()


@pytest.mark.parametrize(
    'messages',
    [
        [],
        [message(11, MessageType.NON_SYSTEM)],
        [message(11, MessageType.NEW_ORDER, 'S1', buyer_id=OTHER)],
    ],
)
def test_no_order_events_no_order_requests(bot: FakeBot, messages: list[Message]) -> None:
    events = collect(bot, *messages)

    assert [type(i) for i in events[1:]] == [e.NewMessage] * len(messages)
    assert bot.order_requests == []


@pytest.mark.parametrize(
    ['type_', 'sale', 'purchase'],
    [
        ['order.paid', e.NewSale, e.NewPurchase],
        ['order.closed', e.SaleClosed, e.PurchaseClosed],
        ['order.refunded', e.SaleRefunded, e.PurchaseRefunded],
        ['order.partially_refunded', e.SalePartiallyRefunded, e.PurchasePartiallyRefunded],
        ['order.reopened', e.SaleReopened, e.PurchaseReopened],
    ],
)
def test_feed_event_types(
    bot: FakeBot, type_: str, sale: type[e.OrderEvent], purchase: type[e.OrderEvent]
) -> None:
    items = [feed_event(type_, 'S1'), feed_event(type_, 'P1')]
    events = collect(bot, *items)

    assert [type(i) for i in events] == [sale, purchase]
    assert [i.object for i in events] == items
    assert [i.order_id for i in events] == ['S1', 'P1']
    assert all(i.tag == 'feed2' and i.bot is bot for i in events)
    assert not any(isinstance(i, e.NewMessage) for i in events)


@pytest.mark.parametrize(
    ['type_', 'event_type'],
    [
        [MessageType.NEW_FEEDBACK, e.NewReview],
        [MessageType.NEW_FEEDBACK_REPLY, e.NewReviewReply],
        [MessageType.FEEDBACK_CHANGED, e.ReviewChanged],
        [MessageType.FEEDBACK_REPLY_CHANGED, e.ReviewReplyChanged],
        [MessageType.FEEDBACK_DELETED, e.ReviewDeleted],
        [MessageType.FEEDBACK_REPLY_DELETED, e.ReviewReplyDeleted],
    ],
)
@pytest.mark.parametrize('order_id', ['S1', None])
def test_review_event_types(
    bot: FakeBot, type_: MessageType, event_type: type[e.ReviewEvent], order_id: str | None
) -> None:
    events = collect(bot, message(11, type_, order_id))

    assert [type(i) for i in events] == [e.ChatChanged, event_type]
    assert bot.order_requests == ([(order_id,)] if order_id else [])


def test_orders_are_resolved_with_single_request(bot: FakeBot) -> None:
    events = collect(
        bot, paid('S1'), paid('P1'), feed_event('order.closed', 'S1'), review(11, 'S2')
    )

    assert [type(i) for i in events] == [
        e.ChatChanged,
        e.NewReview,
        e.NewSale,
        e.NewPurchase,
        e.SaleClosed,
    ]
    assert [sorted(i) for i in bot.order_requests] == [['P1', 'S1', 'S2']]

    async def infos() -> list[OrderInfo]:
        return [await i.get_order_info() for i in events[1:]]

    assert [i.order_uid for i in asyncio.run(infos())] == ['S2', 'S1', 'P1', 'S1']
    assert len(bot.order_requests) == 1


def test_orders_are_requested_in_batches(bot: FakeBot) -> None:
    events = collect(bot, *(paid(f'S{i}') for i in range(230)))

    assert [len(i) for i in bot.order_requests] == [100, 100, 30]
    assert [i._order_info.order_uid for i in events] == [f'S{i}' for i in range(230)]


def test_unknown_feed_events_are_skipped(bot: FakeBot) -> None:
    events = collect(
        bot, feed_event('order.new', 'S1'), feed_event('order.paid', None), paid('S2')
    )

    assert [type(i) for i in events] == [e.NewSale]
    assert bot.order_requests == [('S2',)]


def test_feed_is_read_page_by_page(bot: FakeBot) -> None:
    bot.feed_page_size = 2
    events = collect(bot, *(paid(f'S{i}') for i in range(5)))

    assert [i.order_id for i in events] == ['S0', 'S1', 'S2', 'S3', 'S4']
    assert bot.feed_requests == ['0', '2', '4']


def test_feed_is_read_without_chats(bot: FakeBot) -> None:
    bot.has_chats = False
    assert [type(i) for i in collect(bot, paid('S1'))] == [e.NewSale]


def test_only_new_feed_events_are_collected(bot: FakeBot) -> None:
    async def inner() -> None:
        bot.feed = [paid('S1')]  # happened before the start
        collector = await make_collector(bot)
        assert await collector.get_events() == []

        bot.feed.append(paid('S2'))
        assert [i.order_id for i in await collector.get_events()] == ['S2']

        requests = len(bot.feed_requests)
        assert await collector.get_events() == []
        assert len(bot.feed_requests) == requests  # nothing new, so the feed is not read
        assert bot.runner_tags == ['', 'feed1', 'feed2']

    asyncio.run(inner())


def test_unavailable_feed_is_not_read(bot: FakeBot) -> None:
    bot.feed_available = False
    events = collect(bot, paid('S1'), message(11, MessageType.NON_SYSTEM))

    assert [type(i) for i in events] == [e.ChatChanged, e.NewMessage]
    assert bot.feed_requests == []


def test_expired_cursor_does_not_stop_the_feed(bot: FakeBot) -> None:
    bot.feed_expired = True
    assert [type(i) for i in collect(bot, paid('S1'))] == [e.NewSale]


@pytest.mark.parametrize(
    'error',
    [
        http_error(NotFoundError),
        http_error(ForbiddenError),
        http_error(BadRequestError),
        new_api_error(),
        InvalidResponseError(*cast(Any, [SimpleNamespace(path='api'), SimpleNamespace()])),
    ],
)
def test_permanent_feed_error_does_not_block_messages(bot: FakeBot, error: Exception) -> None:
    async def inner() -> None:
        collector = await make_collector(bot)
        bot.feed_page_size = 1
        bot.feed = [paid('S1'), paid('S2')]
        bot.messages = [message(11, MessageType.NON_SYSTEM)]
        bot.feed_errors = [None, error]

        # What was read before the error is not lost.
        events = await collector.get_events()
        assert [type(i) for i in events] == [e.ChatChanged, e.NewMessage, e.NewSale]
        assert await collector.get_events() == []

        # The rest is collected when the feed changes.
        bot.feed.append(paid('S3'))
        assert [i.order_id for i in await collector.get_events()] == ['S2', 'S3']

    asyncio.run(inner())


@pytest.mark.parametrize('error', [NotFoundError, FunPayServerError])
def test_feed_works_after_failed_init(bot: FakeBot, error: type[Exception]) -> None:
    async def inner() -> None:
        bot.feed_errors = [http_error(error)]
        collector = await make_collector(bot)
        assert collector.feed_cursor is None

        assert await collector.get_events() == []
        bot.feed.append(paid('S1'))
        assert [i.order_id for i in await collector.get_events()] == ['S1']

    asyncio.run(inner())


def test_missing_order_does_not_break_others(bot: FakeBot) -> None:
    events = collect(bot, paid('X1'), paid('S1'))

    assert [type(i) for i in events] == [e.NewSale, e.NewSale]
    assert events[0]._order_info is None
    assert events[1]._order_info.order_uid == 'S1'


def test_bad_request_does_not_block_events(bot: FakeBot) -> None:
    bot.orders_error = http_error(BadRequestError)
    events = collect(bot, paid('S1'), review(11, 'S2'))

    assert len(bot.order_requests) == 1
    assert [type(i) for i in events[1:]] == [e.NewReview, e.NewSale]
    assert events[2]._order_info is None


@pytest.mark.parametrize('error', [RateLimitExceededError, FunPayServerError, NetworkError])
@pytest.mark.parametrize('source', ['orders', 'feed'])
def test_events_are_collected_again_after_temporary_error(
    bot: FakeBot, error: type[Exception], source: str
) -> None:
    async def inner() -> list[Any]:
        collector = await make_collector(bot)
        bot.messages = [message(11, MessageType.NON_SYSTEM)]
        bot.feed = [paid('S1')]

        if source == 'orders':
            bot.orders_error = http_error(error)
        else:
            bot.feed_errors = [http_error(error)]
        with pytest.raises(error):
            await collector.get_events()

        bot.orders_error = None
        events = await collector.get_events()
        assert await collector.get_events() == []
        return events

    events = asyncio.run(inner())
    assert [type(i) for i in events] == [e.ChatChanged, e.NewMessage, e.NewSale]


@pytest.mark.parametrize('error', [RateLimitExceededError, FunPayServerError, NotFoundError])
def test_runner_retries_after_http_errors(bot: FakeBot, error: type[Exception]) -> None:
    async def inner() -> list[Any]:
        bot.feed = [paid('S1')]
        # The first error happens on startup, the others - while collecting events.
        bot.runner_errors = [http_error(error), None, None, http_error(error), http_error(error)]
        config = RunnerConfig(
            interval=0.01, backoff_config=BackoffConfig(min_delay=0.01, max_delay=0.02)
        )
        events: list[Any] = []
        listener = Runner(bot).listen(config)

        async def listen() -> None:
            async for event, _ in listener:
                if isinstance(event, (e.NewMessage, e.OrderEvent)):
                    events.append(event)
                if len(events) == 2:
                    return

        async def update() -> None:
            while not bot.runner_tags:  # wait for the startup
                await asyncio.sleep(0)
            bot.messages = [message(11, MessageType.NON_SYSTEM)]
            bot.feed.append(paid('S2'))

        await asyncio.wait_for(asyncio.gather(listen(), update()), timeout=5)
        await listener.aclose()
        return events

    events = asyncio.run(inner())
    assert [type(i) for i in events] == [e.NewMessage, e.NewSale]
    assert events[1].order_id == 'S2'
    assert not bot.runner_errors


def test_order_events_are_not_lost_during_failed_startup(bot: FakeBot) -> None:
    async def inner() -> str:
        bot.runner_errors = [http_error(FunPayServerError)]
        config = RunnerConfig(
            interval=0.01, backoff_config=BackoffConfig(min_delay=0.01, max_delay=0.02)
        )
        listener = Runner(bot).listen(config)

        async def update() -> None:
            while not bot.feed_requests:
                await asyncio.sleep(0)
            bot.feed.append(paid('S1'))

        async def listen() -> str:
            async for event, _ in listener:
                if isinstance(event, e.OrderEvent):
                    return event.order_id
            return ''

        result, _ = await asyncio.wait_for(asyncio.gather(listen(), update()), timeout=3)
        await listener.aclose()
        return result

    assert asyncio.run(inner()) == 'S1'


def login_error() -> UnauthenticatedError:
    return UnauthenticatedError(cast(Any, SimpleNamespace(path='api')))


def listen(bot: FakeBot, on_error: Any = None, until: type | None = None) -> list[Any]:
    """Collect events until the runner stops or sends an event of the specified type."""

    async def inner() -> list[Any]:
        config = RunnerConfig(
            interval=0.01, backoff_config=BackoffConfig(min_delay=0.01, max_delay=0.02)
        )
        if on_error is not None:
            config.on_error = on_error
        events: list[Any] = []
        listener = Runner(bot).listen(config)
        async for event, _ in listener:
            events.append(event)
            if until is not None and isinstance(event, until):
                break
        await listener.aclose()
        return events

    return asyncio.run(asyncio.wait_for(inner(), timeout=3))


@pytest.mark.parametrize('source', ['runner', 'status', 'feed'])
def test_hook_stops_on_login_error(bot: FakeBot, source: str) -> None:
    if source == 'runner':
        bot.is_authenticated = False
    elif source == 'status':
        bot.runner_errors = [login_error()]
    else:
        bot.feed_errors = [login_error()]

    async def on_error(error: Exception, _: Backoff) -> bool:
        return not isinstance(error, UnauthenticatedError)

    events = listen(bot, on_error)
    assert [type(i) for i in events] == [BotUnauthenticatedEvent]
    assert isinstance(events[0].exception, UnauthenticatedError)


def test_hook_gets_every_error(bot: FakeBot) -> None:
    errors = [http_error(FunPayServerError), login_error(), http_error(NetworkError)]
    last_error = http_error(NotFoundError)
    # Startup fails 3 times, then 2 requests succeed: startup and getting events.
    bot.runner_errors = [*errors, None, None, last_error]
    calls: list[tuple[Exception, int]] = []

    async def on_error(error: Exception, backoff: Backoff) -> bool:
        calls.append((error, backoff.attempt))
        return error is not last_error

    listen(bot, on_error)
    assert calls == [(errors[0], 1), (errors[1], 2), (errors[2], 3), (last_error, 1)]


def test_error_of_hook_stops_listening(bot: FakeBot) -> None:
    bot.runner_errors = [http_error(FunPayServerError)]

    async def on_error(*_: Any) -> bool:
        raise LookupError

    with pytest.raises(LookupError):
        listen(bot, on_error)


def test_login_event_is_sent_before_hook(bot: FakeBot) -> None:
    error = login_error()
    bot.runner_errors = [error]
    calls: list[Any] = []

    async def on_error(*_: Any) -> bool:
        calls.append('hook')
        raise LookupError

    async def inner() -> None:
        async for event, _ in Runner(bot).listen(RunnerConfig(on_error=on_error)):
            calls.append(event.object)

    with pytest.raises(LookupError):
        asyncio.run(asyncio.wait_for(inner(), timeout=3))
    assert calls == [error, 'hook']


@pytest.mark.parametrize(['hook_delay', 'expected'], [[0, 0.2], [0.3, 0.3]])
def test_interval_is_minimal_time_between_attempts(
    bot: FakeBot, hook_delay: float, expected: float
) -> None:
    bot.runner_errors = [http_error(FunPayServerError), http_error(FunPayServerError)]
    calls: list[float] = []

    async def on_error(_: Exception, backoff: Backoff) -> bool:
        calls.append(asyncio.get_running_loop().time())
        await asyncio.sleep(hook_delay)
        return backoff.attempt < 2

    async def inner() -> None:
        async for _ in Runner(bot).listen(RunnerConfig(interval=0.2, on_error=on_error)):
            pass

    asyncio.run(asyncio.wait_for(inner(), timeout=3))
    assert expected - 0.05 < calls[1] - calls[0] < expected + 0.15


def test_listening_is_stopped_during_backoff(bot: FakeBot) -> None:
    async def inner() -> None:
        bot.runner_errors = [http_error(FunPayServerError)]
        sleeping = asyncio.Event()

        async def on_error(_: Exception, backoff: Backoff) -> bool:
            sleeping.set()
            await backoff.sleep()
            return True

        listening = asyncio.create_task(
            bot.listen_events(Dispatcher(), config=RunnerConfig(on_error=on_error))
        )
        await sleeping.wait()
        await bot.stop_listening()
        await listening

    asyncio.run(asyncio.wait_for(inner(), timeout=1))


def test_backoff_delays(monkeypatch: pytest.MonkeyPatch) -> None:
    delays: list[float] = []

    async def sleep(delay: float) -> None:
        delays.append(delay)

    monkeypatch.setattr(asyncio, 'sleep', sleep)
    backoff = Backoff(BackoffConfig())
    for attempt in (1, 2, 3, 4, 5, 6, 10_000, 1):
        backoff.attempt = attempt
        asyncio.run(backoff.sleep())
    assert delays == pytest.approx([6, 7.8, 10.14, 13.182, 17.1366, 18, 18, 6])


def test_login_events_are_sent_once(bot: FakeBot) -> None:
    server_error = http_error(FunPayServerError)
    bot.runner_errors = [server_error, login_error(), server_error, login_error()]

    events = listen(bot, until=BotAuthenticatedEvent)
    assert [type(i) for i in events] == [
        BotUnauthenticatedEvent,
        NewEventsPack,
        BotAuthenticatedEvent,
    ]
    assert isinstance(events[0].exception, UnauthenticatedError)


def test_no_login_events_for_other_errors(bot: FakeBot) -> None:
    bot.runner_errors = [http_error(FunPayServerError), http_error(NetworkError)]
    assert [type(i) for i in listen(bot, until=NewEventsPack)] == [NewEventsPack]

    async def stop(*_: Any) -> bool:
        return False

    bot.runner_errors = [None, None, http_error(BannedError)]
    assert [type(i) for i in listen(bot, stop)] == [NewEventsPack]


def test_order_info_is_fetched_lazily_if_missing(bot: FakeBot) -> None:
    async def inner() -> None:
        for event in (
            e.NewSale(object=paid('S1'), tag=None).as_(bot),
            e.NewReview(object=review(11, 'S1'), tag=None).as_(bot),
        ):
            bot.order_requests.clear()
            assert (await event.get_order_info()).order_type is OrderType.SALE
            await event.get_order_info()
            assert len(bot.order_requests) == 1
            await event.get_order_info(update=True)
            assert len(bot.order_requests) == 2

    asyncio.run(inner())


def test_handlers(bot: FakeBot) -> None:
    router = Router(name='router')
    dp = Dispatcher(router)
    calls: list[tuple[str, Any]] = []

    @router.on_new_message()
    async def on_new_message(message: Message) -> None:
        calls.append(('message', message))

    @router.on_new_review()
    async def on_new_review(message: Message) -> None:
        calls.append(('review', message))

    @router.on_new_sale()
    async def on_new_sale(feed_event: FeedEvent) -> None:
        calls.append(('sale', feed_event))

    @router.on_sale_status_changed()
    async def on_sale_status_changed(feed_event: FeedEvent) -> None:
        calls.append(('status', feed_event))

    items = [review(11, 'S1'), paid('S1'), feed_event('order.closed', 'S1')]
    events = collect(bot, *items)

    async def inner() -> None:
        for event in events:
            await dp.propagate_event(event)

    asyncio.run(inner())
    names = {name for name, obj in calls if obj == items[0]}
    assert 'review' in names and names <= {'message', 'review'}
    assert [i for i in calls if i[0] in ('sale', 'status')] == [
        ('sale', items[1]),
        ('status', items[2]),
    ]


def test_final_order_status_filter(bot: FakeBot) -> None:
    events = collect(
        bot, paid('S1'), paid('S2'), feed_event('order.closed', 'S1'), review(11, 'S1')
    )
    pack = EventsPack(events)

    async def check(event: Any, status: OrderStatus) -> bool:
        return await FinalOrderStatusFilter(status)(event, pack)

    async def inner() -> None:
        _, new_review, s1_paid, s2_paid, _ = events
        assert await check(s1_paid, OrderStatus.COMPLETED)
        assert not await check(s1_paid, OrderStatus.PAID)
        assert await check(s2_paid, OrderStatus.PAID)
        assert await check(new_review, OrderStatus.COMPLETED)

    asyncio.run(inner())
