from __future__ import annotations

import asyncio
from typing import Any, cast
from types import SimpleNamespace

import pytest
from funpaybotengine import Bot
from funpaybotengine.types import OrderType
from funpaybotengine.types.chat import PrivateChatPreview
from funpaybotengine.runner.config import RunnerConfig
from funpaybotengine.types.new_api import OrderInfo, GetOrdersAPIResponse
from funpaybotengine.types.messages import Message, MessageMeta, MessageType
from funpaybotengine.dispatching.events import builtin_events as e
from funpaybotengine.runner.event_collector import EventCollector
from funpaybotengine.exceptions.session_exceptions import (
    BadRequestError,
    FunPayServerError,
    RateLimitExceededError,
)


ME, OTHER, CHAT = 1, 2, 5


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
        'chat': {'node_name': 'users-1-2'},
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

    async def runner_request(self, objects_to_request: Any, *_: Any, **__: Any) -> Any:
        if len(objects_to_request) == 2:  # chat bookmarks + orders counters
            last_id = max((m.id for m in self.messages), default=10)
            data = SimpleNamespace(chat_previews=[chat_preview(last_id)])
            return SimpleNamespace(
                timestamp=100,
                orders_counters=SimpleNamespace(data=True),
                chat_bookmarks=SimpleNamespace(tag='tag', data=data),
            )

        node = SimpleNamespace(node=SimpleNamespace(id=CHAT), messages=self.messages)
        return SimpleNamespace(nodes=[SimpleNamespace(data=node)])

    async def new_api_get_orders(self, *order_ids: str) -> GetOrdersAPIResponse:
        self.order_requests.append(order_ids)
        if self.orders_error is not None:
            raise self.orders_error

        roles = {'S': 'seller', 'P': 'buyer'}
        data = {i: order_data(i, roles[i[0]]) for i in order_ids if i[0] in roles}
        return GetOrdersAPIResponse.model_validate({'status': 'ok', 'data': data})

    async def get_sales(self, *_: Any, **__: Any) -> Any:
        raise AssertionError('Sales page must not be requested.')

    async def get_purchases(self, *_: Any, **__: Any) -> Any:
        raise AssertionError('Purchases page must not be requested.')


def chat_preview(last_message_id: int) -> PrivateChatPreview:
    return PrivateChatPreview.model_construct(
        id=CHAT, username='other', last_message_id=last_message_id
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
        chat_id=CHAT,
        chat_name=None,
        meta=MessageMeta(type=type, order_id=order_id, **meta),
    )


def new_sale(id: int, order_id: str) -> Message:
    return message(id, MessageType.NEW_ORDER, order_id, buyer_id=OTHER)


def new_purchase(id: int, order_id: str) -> Message:
    return message(id, MessageType.NEW_ORDER, order_id, buyer_id=ME)


def reopened(id: int, order_id: str) -> Message:
    return message(id, MessageType.ORDER_REOPENED, order_id)


def collect(bot: FakeBot, *messages: Message, **config: Any) -> list[Any]:
    async def inner() -> list[Any]:
        collector = EventCollector(bot, RunnerConfig(**config))
        await collector.session_storage.save_chat_previews(chat_preview(10))
        bot.messages = list(messages)
        return await collector.get_events()

    return asyncio.run(inner())


def http_error(cls: type[Exception]) -> Exception:
    return cls(cast(Any, SimpleNamespace(url='api/orders/get', expected_status_codes=(200,))))


@pytest.fixture
def bot() -> FakeBot:
    return FakeBot()


@pytest.mark.parametrize(
    'messages',
    [
        [],
        [message(11, MessageType.NON_SYSTEM)],
    ],
)
def test_no_order_messages_no_requests(bot: FakeBot, messages: list[Message]) -> None:
    collect(bot, *messages)
    assert bot.order_requests == []


def test_orders_are_resolved_with_single_request(bot: FakeBot) -> None:
    events = collect(
        bot,
        new_sale(11, 'S1'),
        new_purchase(12, 'P1'),
        reopened(13, 'S2'),
        reopened(14, 'P2'),
        reopened(15, 'S1'),
    )

    assert [type(i) for i in events] == [
        e.ChatChanged,
        e.NewSale,
        e.NewPurchase,
        e.SaleReopened,
        e.PurchaseReopened,
        e.SaleReopened,
    ]
    assert bot.order_requests == [('S1', 'P1', 'S2', 'P2')]

    async def infos() -> list[OrderInfo]:
        return [await i.get_order_info() for i in events[1:]]

    assert [i.order_uid for i in asyncio.run(infos())] == ['S1', 'P1', 'S2', 'P2', 'S1']
    assert len(bot.order_requests) == 1


def test_review_orders_are_resolved_with_order_messages(bot: FakeBot) -> None:
    events = collect(
        bot,
        new_sale(11, 'S1'),
        message(12, MessageType.NEW_FEEDBACK, 'S1', buyer_id=OTHER),
        message(13, MessageType.NEW_FEEDBACK_REPLY, 'P1', seller_id=OTHER),
    )

    assert [type(i) for i in events[1:]] == [e.NewSale, e.NewReview, e.NewReviewReply]
    assert bot.order_requests == [('S1', 'P1')]
    assert [i._order_info.order_uid for i in events[1:]] == ['S1', 'S1', 'P1']


def test_review_of_disabled_type_is_not_requested(bot: FakeBot) -> None:
    events = collect(
        bot,
        message(11, MessageType.NEW_FEEDBACK, 'P1', buyer_id=ME),
        message(12, MessageType.FEEDBACK_CHANGED, 'S1', buyer_id=OTHER),
        discover_purchases=False,
    )

    assert bot.order_requests == [('S1',)]
    assert [type(i) for i in events[1:]] == [e.NewReview, e.ReviewChanged]
    assert events[1]._order_info is None


def test_orders_are_requested_in_batches(bot: FakeBot) -> None:
    events = collect(bot, *(new_sale(11 + i, f'S{i}') for i in range(23)))

    assert [len(i) for i in bot.order_requests] == [10, 10, 3]
    assert all(i._order_info.order_uid == i.message.meta.order_id for i in events[1:])


def test_known_disabled_type_is_not_requested(bot: FakeBot) -> None:
    events = collect(
        bot,
        new_purchase(11, 'P1'),
        reopened(12, 'P1'),
        new_sale(13, 'S1'),
        discover_purchases=False,
    )

    assert bot.order_requests == [('S1',)]
    assert [type(i) for i in events[1:]] == [e.NewPurchase, e.NewMessage, e.NewSale]


def test_unknown_order_of_disabled_type_stays_message(bot: FakeBot) -> None:
    events = collect(bot, reopened(11, 'P1'), reopened(12, 'S1'), discover_purchases=False)

    assert bot.order_requests == [('P1', 'S1')]
    assert [type(i) for i in events[1:]] == [e.NewMessage, e.SaleReopened]


def test_everything_disabled(bot: FakeBot) -> None:
    events = collect(
        bot,
        new_sale(11, 'S1'),
        reopened(12, 'S2'),
        discover_sales=False,
        discover_purchases=False,
    )

    assert bot.order_requests == []
    assert [type(i) for i in events[1:]] == [e.NewSale, e.NewMessage]


def test_missing_order_does_not_break_others(bot: FakeBot) -> None:
    events = collect(bot, reopened(11, 'X1'), reopened(12, 'S1'))
    assert [type(i) for i in events[1:]] == [e.NewMessage, e.SaleReopened]


def test_bad_request_does_not_block_events(bot: FakeBot) -> None:
    bot.orders_error = http_error(BadRequestError)
    events = collect(bot, new_sale(11, 'S1'), reopened(12, 'S2'))

    assert len(bot.order_requests) == 1
    assert [type(i) for i in events[1:]] == [e.NewSale, e.NewMessage]
    assert events[1]._order_info is None


@pytest.mark.parametrize('error', [RateLimitExceededError, FunPayServerError])
def test_events_are_collected_again_after_temporary_error(
    bot: FakeBot, error: type[Exception]
) -> None:
    async def inner() -> list[Any]:
        collector = EventCollector(bot, RunnerConfig())
        await collector.session_storage.save_chat_previews(chat_preview(10))
        bot.messages = [new_sale(11, 'S1')]

        bot.orders_error = http_error(error)
        with pytest.raises(error):
            await collector.get_events()
        assert len(bot.order_requests) == 1

        bot.orders_error = None
        events = await collector.get_events()
        assert await collector.get_events() == []
        return events

    assert [type(i) for i in asyncio.run(inner())] == [e.ChatChanged, e.NewSale]


def test_order_info_is_fetched_lazily_if_missing(bot: FakeBot) -> None:
    event = e.NewSale(object=new_sale(11, 'S1'), tag=None).as_(bot)

    async def inner() -> None:
        assert (await event.get_order_info()).order_type is OrderType.SALE
        await event.get_order_info()
        assert len(bot.order_requests) == 1
        await event.get_order_info(update=True)
        assert len(bot.order_requests) == 2

    asyncio.run(inner())


def test_order_preview_is_fetched_once(bot: FakeBot, monkeypatch: pytest.MonkeyPatch) -> None:
    requests: list[Any] = []

    async def get_sales(order_id_filter: str) -> Any:
        requests.append(order_id_filter)
        return SimpleNamespace(orders=('preview',))

    monkeypatch.setattr(bot, 'get_sales', get_sales)
    event = e.NewSale(object=new_sale(11, 'S1'), tag=None).as_(bot)

    async def inner() -> None:
        assert await event.get_order_preview() == 'preview'
        assert await event.get_order_preview() == 'preview'

    asyncio.run(inner())
    assert requests == ['S1']
