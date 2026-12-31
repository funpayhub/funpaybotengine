Хендлеры: реакция на события
============================

Хендлеры позволяют боту реагировать на события. Например: ответить на сообщение, отправить ответный отзыв и т.д.

Добавление хендлера
-------------------

Прежде чем создать хендлер, необходимо создать :doc:`роутер <routers>`:

.. code-block:: python

    from funpaybotengine import Router


    router = Router(name='my-fancy-router')

Хендлеры добавляются не к самому роутеру, а к его хендлер менеджерам. Хендлер менеджер - это, по сути,
хранилище хендлеров, которое вызывает их, когда пришло нужное событие, попутно оборачивая их в соответствующие фильтры и мидлвари.
Полный список хендлер менеджеров можно посмотреть на странице :ref:`API роутера <api_router>`.

Чтобы добавить хендлер в менеджер, используйте декоратор:

.. code-block:: python

   from funpaybotengine import Router
   from funpaybotengine.types import Message

   router = Router()


   @router.on_new_message()  # добавляем хендлер на событие нового сообщения
   async def print_message(message: Message) -> None:
       print(message.text)

Не забывайте указывать скобки в конце декоратора, даже если вы не передаете туда аргументы, т.к. без них
хендлер не будет зарегистрирован, а никакой ошибки не произойдет.

Декоратор использовать необязательно. Если хендлер лежит в другом модуле, вы можете добавить хендлер таким способом:

.. code-block:: python

   router.on_new_message()(print_message)

Выбор события
-------------

На каждое событие у роутера есть свой менеджер. Вот неполный список доступных менеджеров:

.. list-table::
   :header-rows: 1

   * - Менеджер
     - Когда срабатывает
   * - ``on_new_message``
     - пришло новое сообщение
   * - ``on_new_sale``
     - у вас купили товар
   * - ``on_sale_closed``
     - ваша продажа закрыта
   * - ``on_sale_refunded``
     - по вашей продаже оформлен возврат
   * - ``on_new_purchase``
     - вы купили товар
   * - ``on_new_review``
     - покупатель оставил отзыв

Полный список хендлер менеджеров можно посмотреть на странице :ref:`API роутера <api_router>`.
Полный список событий можно посмотреть на странице :doc:`API событий <api/routing/events/index>`.


Несколько хендлеров
-------------------

Если вы писали ботов на **aiogram** или других похожих фреймворках, то привыкли, что для каждого события выполняется ровно 1 хендлер.
**funpaybotengine** же выполняет все хендлеры, которые привязаны к событию.
Например:

.. code-block:: python

   @router.on_new_message()
   async def first(message: Message) -> None:
       print(f'Первый хендлер: {message.text}')


   @router.on_new_message()
   async def second(message: Message) -> None:
       print(f'Второй хендлер: {message.text}')

На сообщение «Привет!» сработают оба:

.. code-block:: text

   Первый хендлер: Привет!
   Второй хендлер: Привет!


Порядок выполнения хендлеров:

1. Хендлеры внутри менеджера выполняются в том порядке, в котором они были зарегистрированы.
2. Менеджеры внутри роутера идут в том порядке, в котором они перечислены на странице :class:`~funpaybotengine.Router`.
   Например, событие о новом отзыве сначала попадёт в :attr:`~funpaybotengine.Router.on_new_message`,
   а потом в :attr:`~funpaybotengine.Router.on_new_review`.
3. Затем событие получают :ref:`вложенные роутеры <nested_routers>` в том порядке, в котором они были добавлены. Каждый из них сначала проводит
   событие через свои менеджеры и все свои вложенные роутеры, и только потом очередь доходит до следующего.

Хендлеры выполняются по очереди, и бот не возьмётся за следующее событие, пока не закончит с текущим. Если хендлер
работает долго, запустите его в фоне с ``as_task=True``:

.. code-block:: python

   import asyncio


   @router.on_new_message(as_task=True)
   async def remind(message: Message) -> None:
       await asyncio.sleep(600)
       print(f'10 минут назад вам написали: {message.text}')


Наследование событий
--------------------

Некоторые события наследуются от других событий. Например,
:class:`~funpaybotengine.dispatching.events.SaleStatusChanged` является родителем для
:class:`~funpaybotengine.dispatching.events.SaleClosed`, :class:`~funpaybotengine.dispatching.events.SaleRefunded`
и других изменений статуса продажи, поэтому менеджер :attr:`~funpaybotengine.Router.on_sale_status_changed`
получает их все:

.. code-block:: python

   from funpaybotengine.dispatching.events import SaleClosed, SaleStatusChanged


   @router.on_sale_status_changed()
   async def print_status(event: SaleStatusChanged) -> None:
       print(f'Изменился статус заказа {event.order_id}. Событие: {event.name}.')


   @router.on_sale_closed()
   async def print_closed(event: SaleClosed) -> None:
       print(f'Заказ {event.order_id} закрыт.')

Когда продажа закроется, сработают оба хендлера, а при возврате - только первый:

.. code-block:: text

   # Событие о закрытии заказа
   Изменился статус заказа ABCD1234. Событие: sale_closed.
   Заказ ABCD1234 закрыт.

   # Событие о, например, возврате средств
   Изменился статус заказа ABCD1234. Событие: sale_refunded.

События, связанные с отзывами, наследуются от событий о новых сообщениях, потому что вся информация для них берется из сообщения.
Поэтому событие о новом отзыве, например, попадает и в :attr:`~funpaybotengine.Router.on_new_message`, и в :attr:`~funpaybotengine.Router.on_new_review`:

.. code-block:: python

   from funpaybotengine.dispatching.events import NewReview


   @router.on_new_message()
   async def print_any_message(message: Message) -> None:
       print(f'on_new_message: {message.text}')


   @router.on_new_review()
   async def print_review(event: NewReview) -> None:
       print(f'on_new_review: отзыв к заказу {event.order_id}')

.. code-block:: text

   on_new_message: Покупатель Ivan написал отзыв к заказу #ABCD1234.
   on_new_review: отзыв к заказу ABCD1234

Учтите, что это не 2 разных события. Это одно и то же событие, которое просто попадает в несколько
менеджеров.

События, связанные с заказами, так не работают, т.к. с введением нового официального FunPay API информация
об изменении в заказах берется не из сообщений, а из отдельного API метода.

Аргументы
---------

Хендлеры могут принимать любые аргументы, которые есть в контексте события диспетчера.

.. list-table::
   :header-rows: 1

   * - Аргумент
     - Что это
     - Где доступен
   * - ``event``
     - само событие
     - везде
   * - ``bot``
     - бот, который получил событие
     - везде
   * - ``message``
     - :class:`~funpaybotengine.types.messages.Message`
     - сообщения и отзывы
   * - ``chat_preview``
     - :class:`~funpaybotengine.types.chat.PrivateChatPreview`
     - ``on_chat_changed``
   * - ``feed_event``
     - :class:`~funpaybotengine.types.new_api.event.FeedEvent`
     - продажи и покупки
   * - ``exception``
     - исключение
     - ``on_error`` и ``on_unauthenticated``

Хендлеру можно передать и свои данные, например подключение к базе или настройки. Для этого эти данные необходимо передать в контекст диспетчера:

.. code-block:: python

   from funpaybotengine import Dispatcher


   @router.on_new_message()
   async def print_with_shop(message: Message, shop_name: str) -> None:
       print(f'[{shop_name}] {message.text}')


   dp = Dispatcher(router, context={'shop_name': 'Мой магазин'})

Если аргумента с таким именем нет, хендлер не запустится, а в логе появится ошибка.


Ошибки
------

Если в хендлере произойдёт ошибка, бот не остановится: событие пойдёт дальше к другим хендлерам, а ошибка попадёт в лог.

Чтобы обработать её самостоятельно, добавьте хендлер в ``on_error``:

.. code-block:: python

   from funpaybotengine.dispatching.events import ExceptionEvent


   @router.on_error()
   async def print_error(event: ExceptionEvent) -> None:
       print(f'Ошибка в событии {event.context.event.name}: {event.exception!r}')

В ``event.context`` лежит всё, что было доступно упавшему хендлеру.
Если ошибку обработал хотя бы один хендлер ``on_error``, в лог она уже не попадёт. Если она нужна вам и там, запишите её сами.

Полный пример
-------------

Пример бота, который благодарит покупателей за заказ и сообщает о возвратах:

.. code-block:: python

   import asyncio

   from funpaybotengine import Bot, Router, Dispatcher
   from funpaybotengine.dispatching.events import NewSale, SaleRefunded, ExceptionEvent

   router = Router()


   # bot и shop_name бот передаст сам, по имени аргумента.
   @router.on_new_sale()
   async def thank_buyer(event: NewSale, bot: Bot, shop_name: str) -> None:
       order = await event.get_order_info()
       await bot.send_message(
           chat_name=order.chat.node_name,
           text=f'{order.buyer.name}, {shop_name} благодарит вас за покупку!',
       )


   @router.on_sale_refunded()
   async def print_refund(event: SaleRefunded) -> None:
       print(f'Возврат по заказу {event.order_id}')


   # Сюда попадут ошибки из всех хендлеров.
   @router.on_error()
   async def print_error(event: ExceptionEvent) -> None:
       print(f'Ошибка в событии {event.context.event.name}: {event.exception!r}')


   async def main() -> None:
       bot = Bot(golden_key='ваш golden_key')

       # Всё из context можно получить в любом хендлере.
       dp = Dispatcher(router, context={'shop_name': 'Мой магазин'})

       await bot.listen_events(dp)


   asyncio.run(main())
