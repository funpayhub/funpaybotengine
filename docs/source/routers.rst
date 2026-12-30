Роутеры
=======

Роутер - это объект, который принимает :doc:`событие <api/routing/events/index>` и проводит его через свои хендлер менеджеры,
а затем через вложенные в него роутеры. С помощью роутеров большого бота можно разделить на части: например, отдельно
сообщения и отдельно продажи.

Роутер и менеджер
-----------------

Роутер легко спутать с хендлер менеджером, но это разные вещи:

.. list-table::
   :header-rows: 1

   * -
     - Роутер
     - Менеджер
   * - Пример
     - ``router``
     - :attr:`router.on_new_message <funpaybotengine.Router.on_new_message>`
   * - Что внутри
     - менеджеры и вложенные роутеры
     - :doc:`хендлеры <handlers>`
   * - Какие события принимает
     - любые
     - только свои, например новые сообщения
   * - Откуда берётся
     - вы создаёте его сами
     - уже есть в каждом роутере

.. code-block:: python

   from funpaybotengine import Router
   from funpaybotengine.types import Message

   # Роутер. Все менеджеры в нём уже есть.
   router = Router()


   # Хендлер добавляем не роутеру, а его менеджеру.
   @router.on_new_message()
   async def print_message(message: Message) -> None:
       print(message.text)

Сам роутер не хранит и не вызывает хендлеры, он только передаёт событие дальше. Поэтому написать ``@router()`` нельзя,
всегда нужно выбрать менеджер. Все они перечислены на странице :ref:`API роутера <api_router>`.

.. _nested_routers:

Вложенные роутеры
-----------------

Чтобы вложить один роутер в другой, используйте ``attach_router``:

.. code-block:: python

   router = Router(name='main')
   messages_router = Router(name='messages')

   # Все события из router теперь дойдут и до messages_router.
   router.attach_router(messages_router)


   @router.on_new_message()
   async def print_message(message: Message) -> None:
       print(f'main: {message.text}')


   @messages_router.on_new_message()
   async def print_inner_message(message: Message) -> None:
       print(f'messages: {message.text}')

.. code-block:: text

   # Сообщение «Привет!»
   main: Привет!
   messages: Привет!

В один роутер можно вложить сколько угодно других, а в них - ещё роутеры. Но есть несколько ограничений, при нарушении
которых ``attach_router`` вызовет ошибку:

- роутер можно вложить только в один роутер и только один раз;
- у роутеров, вложенных в один и тот же роутер, должны быть разные имена;
- роутер нельзя вложить в самого себя или в роутер, который уже лежит внутри него.

Если роутер нужно перенести в другое место, сначала отсоедините его:

.. code-block:: python

   # Теперь messages_router можно вложить в другой роутер.
   messages_router.detach()

.. note::

   Имя роутера указывать необязательно, но с ним проще читать логи. Если в хендлере произойдёт ошибка, в логе будет весь
   путь до роутера.

Подключение к диспетчеру
------------------------

События роутерам передаёт :doc:`диспетчер <api/routing/dispatcher>`. Ему нужен только один роутер - корневой, то есть тот,
в который вложены все остальные:

.. code-block:: python

   from funpaybotengine import Dispatcher

   dp = Dispatcher(router)

Роутер можно передать и после создания диспетчера:

.. code-block:: python

   dp = Dispatcher()

   # Если роутер уже был, новый его заменит.
   dp.router = router

.. warning::

   Если вы забудете вложить роутер, ошибки не будет, но его хендлеры никогда не сработают.

   Соберите все роутеры до запуска бота. Если вкладывать их прямо в хендлере, обработка события может прерваться с ошибкой.

.. _event_path:

Путь события
------------

Роутер сначала проводит событие через свои менеджеры, а затем через вложенные роутеры в том порядке, в котором они были
добавлены. Следующий вложенный роутер получит событие только после того, как предыдущий закончит со всем, что у него внутри:

.. code-block:: python

   router = Router(name='main')
   chat_router = Router(name='chat')
   commands_router = Router(name='commands')
   spam_router = Router(name='spam')
   orders_router = Router(name='orders')

   router.attach_router(chat_router)
   router.attach_router(orders_router)

   # У chat_router есть и свои вложенные роутеры.
   chat_router.attach_router(commands_router)
   chat_router.attach_router(spam_router)


   @router.on_new_message()
   async def log_message() -> None:
       print('router: log_message')


   @chat_router.on_new_message()
   async def save_message() -> None:
       print('chat_router: save_message')


   @chat_router.on_new_message()
   async def count_message() -> None:
       print('chat_router: count_message')


   @commands_router.on_new_message()
   async def send_help() -> None:
       print('commands_router: send_help')


   @spam_router.on_new_message()
   async def check_links() -> None:
       print('spam_router: check_links')


   # Это другой менеджер, сообщения сюда не попадут.
   @orders_router.on_new_sale()
   async def thank_buyer() -> None:
       print('orders_router: thank_buyer')

.. code-block:: text

   # Сообщение «Привет!»
   router: log_message
   chat_router: save_message
   chat_router: count_message
   commands_router: send_help
   spam_router: check_links

.. image:: _static/router-event-dark.svg
   :class: dark-only wide-only
   :align: center
   :width: 640px
   :alt: Анимация: сообщение проходит через менеджеры router, затем через chat_router и вложенные в него commands_router и spam_router, и только потом через orders_router.

.. image:: _static/router-event-light.svg
   :class: light-only wide-only
   :align: center
   :width: 640px
   :alt: Анимация: сообщение проходит через менеджеры router, затем через chat_router и вложенные в него commands_router и spam_router, и только потом через orders_router.

.. image:: _static/router-event-narrow-dark.svg
   :class: dark-only narrow-only
   :align: center
   :width: 360px
   :alt: Анимация: сообщение проходит через менеджеры router, затем через chat_router и вложенные в него commands_router и spam_router, и только потом через orders_router.

.. image:: _static/router-event-narrow-light.svg
   :class: light-only narrow-only
   :align: center
   :width: 360px
   :alt: Анимация: сообщение проходит через менеджеры router, затем через chat_router и вложенные в него commands_router и spam_router, и только потом через orders_router.

На схеме у каждого роутера показаны только два менеджера, на самом деле у него есть все. Менеджер, который ждёт другое
событие, пропускает его, а менеджер без хендлеров ничего не делает. В обоих случаях событие просто идёт дальше.

.. note::

   Ошибки проходят по роутерам так же, как и остальные события. Поэтому хендлер :attr:`~funpaybotengine.Router.on_error`
   получит ошибки из всех роутеров, а не только из своего.

Полный пример
-------------

Пример бота, в котором сообщения и продажи лежат в разных файлах. В каждом файле свой роутер, а ``main.py`` собирает их вместе:

.. code-block:: text

   my_bot/
   ├── main.py
   ├── messages.py
   └── sales.py

.. code-block:: python
   :caption: messages.py

   from funpaybotengine import Router, filters
   from funpaybotengine.types import Message

   router = Router(name='messages')


   @router.on_new_message(filters.MessageTextFilter('!ping'))
   async def ping(message: Message) -> None:
       await message.reply('pong')

.. code-block:: python
   :caption: sales.py

   from funpaybotengine import Router
   from funpaybotengine.dispatching.events import NewSale

   router = Router(name='sales')


   @router.on_new_sale()
   async def print_sale(event: NewSale) -> None:
       print(f'Новый заказ: {event.order_id}')

.. code-block:: python
   :caption: main.py

   import asyncio

   import sales
   import messages
   from funpaybotengine import Bot, Router, Dispatcher


   async def main() -> None:
       bot = Bot(golden_key='ваш golden_key')

       # Корневой роутер. Своих хендлеров у него нет.
       router = Router(name='main')
       router.attach_router(messages.router)
       router.attach_router(sales.router)

       # Остальные роутеры получат события через корневой.
       dp = Dispatcher(router)

       await bot.listen_events(dp)


   asyncio.run(main())
