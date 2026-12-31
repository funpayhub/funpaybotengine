Мидлвари
========

Мидлварь - это функция, которая оборачивает обработку :doc:`события <api/routing/events/index>`: часть её кода выполняется до
:doc:`хендлера <handlers>`, а часть после.
С архитектурной точки зрения хендлеры отвечают на вопрос «что сделать», а мидлвари выносят общую логику в отдельный слой:
подготавливают инструменты, обрабатывают ошибки и т.д.
Например, мидлварь может вести лог, замерять время работы хендлеров, открывать и закрывать соединение с базой, которая потом будет использоваться в хэндлерах.

:doc:`Фильтр <filters>` только решает, пройдёт событие дальше или нет. Мидлварь может сделать что-то и до, и после обработки,
:ref:`передать данные <middleware_data>` хендлеру, :ref:`остановить событие <middleware_stop>` или
:ref:`поймать ошибку <middleware_errors>`.

.. _outer_inner:

Внешние и внутренние мидлвари
-----------------------------

Мидлвари бывают внешними (``outer``) и внутренними (``inner``). Разница в том, где они стоят относительно :doc:`фильтра <filters>`:

- внешняя срабатывает **до** фильтра;
- внутренняя срабатывает **после** фильтра и только если событие прошло этот фильтр.

.. code-block:: python

   from typing import Any
   from collections.abc import Callable

   from eventry.asyncio import DispatchingContext
   from funpaybotengine import Router, filters
   from funpaybotengine.types import Message


   router = Router()


   @router.on_new_message.handler_outer_middleware()
   async def outer(next_call: Callable[..., Any], ctx: DispatchingContext) -> None:
       print('outer: начало')
       await next_call(ctx)  # вызов фильтра и inner мидлвари
       print('outer: конец')


   @router.on_new_message.handler_inner_middleware()
   async def inner(next_call: Callable[..., Any], ctx: DispatchingContext) -> None:
       print('    inner: начало')
       await next_call(ctx)  # вызов хендлера
       print('    inner: конец')


   @router.on_new_message(filters.MessageTextFilter('!help'))
   async def print_help(message: Message) -> None:
       print('        Кто-то просит о помощи')

Если событие прошло фильтр, сработают обе мидлвари:

.. code-block:: text

   # Сообщение «!help»
   outer: начало
       inner: начало
           Кто-то просит о помощи
       inner: конец
   outer: конец

.. animation:: /_static/svg/middleware-passed.svg
   :alt: Анимация: сообщение «!help» проходит через внешнюю мидлварь хендлера, фильтр и внутреннюю мидлварь хендлера к самому хендлеру print_help, а затем выполняется код после next_call сначала внутренней, потом внешней мидлвари.

Если событие не прошло фильтр, внешняя мидлварь всё равно выполнится целиком, а внутренняя и хендлер будут пропущены:

.. code-block:: text

   # Сообщение «Привет!»
   outer: начало
   outer: конец

.. animation:: /_static/svg/middleware-rejected.svg
   :alt: Анимация: фильтр не пропускает сообщение «Привет!». Внутренняя мидлварь хендлера и сам хендлер print_help пропущены, но код внешней мидлвари хендлера после next_call всё равно выполняется.

Как и фильтры, мидлвари можно поставить на хендлеры, на менеджер и на весь роутер. На каждом уровне есть и внешние, и
внутренние:

.. list-table::
   :header-rows: 1

   * - Уровень
     - Куда добавлять
     - Когда срабатывает
   * - :ref:`определенный хендлер <first_middleware>`
     - аргументы ``outer_middlewares`` и ``inner_middlewares`` в декораторе хендлера
     - только для этого хендлера
   * - :ref:`все хендлеры менеджера <handler_middlewares>`
     - ``handler_outer_middleware`` и ``handler_inner_middleware`` менеджера
     - отдельно для каждого хендлера менеджера
   * - :ref:`менеджер <manager_middlewares>`
     - ``manager_outer_middleware`` и ``manager_inner_middleware`` менеджера
     - один раз на событие, сколько бы хендлеров ни было
   * - :ref:`роутер <router_middlewares>`
     - :attr:`~funpaybotengine.Router.outer_middleware` и :attr:`~funpaybotengine.Router.inner_middleware` роутера
     - один раз на любое событие

.. _middleware_arguments:

Аргументы мидлвари
------------------

Первые два аргумента мидлварь получает всегда, и именно в таком порядке:

- ``next_call`` - то, что мидлварь оборачивает: следующая мидлварь, хендлер и т.д. Вызывайте его через ``await`` и
  передавайте ему ``ctx``. Код до его вызова выполняется до обработки события, а код после - когда она закончилась;
- ``ctx`` - контекст события. В нём лежит всё, что доступно хендлеру: например, ``ctx['event']`` или ``ctx['bot']``.

.. note::

   Контекст - это объект, который работает как обычный словарь, поэтому ``ctx`` можно аннотировать и как ``dict[str, Any]``.

После них можно указать и другие аргументы, например ``message``. Их мидлварь получает так же, как
:doc:`хендлеры <handlers>` и :doc:`фильтры <filters>`: по имени из контекста.

Мидлварь должна быть асинхронной.

.. warning::

   Через :ref:`мидлвари роутера <router_middlewares>` проходят **все** события: сообщения,
   :doc:`продажи <api/routing/events/sales>`, :doc:`ошибки <api/routing/events/service>` и другие. Поэтому не указывайте в них
   аргументы, которые есть только у некоторых событий: например, ``message``, ``feed_event`` или ``exception``. На событии
   без такого аргумента мидлварь упадёт, и роутер это событие не получит. Вместо этого проверяйте
   :doc:`тип <api/routing/events/index>` ``ctx['event']``.

.. _first_middleware:

Мидлварь для определенного хендлера
-----------------------------------

Мидлварь можно добавить отдельному хендлеру. Для этого передайте её в декоратор хендлера:

.. code-block:: python

   import time
   import asyncio

   router = Router()


   async def measure_time(next_call: Callable[..., Any], ctx: DispatchingContext) -> None:
       start = time.monotonic()
       await next_call(ctx)
       print(f'Хендлер работал {time.monotonic() - start:.1f} с')


   # Для внешних мидлварей есть такой же аргумент outer_middlewares.
   @router.on_new_message(inner_middlewares=[measure_time])
   async def print_slowly(message: Message) -> None:
       await asyncio.sleep(2)
       print(message.text)

.. code-block:: text

   # Сообщение «Привет!»
   Привет!
   Хендлер работал 2.0 с

.. _handler_middlewares:

Мидлвари всех хендлеров менеджера
---------------------------------

Мидлварь можно добавить и сразу всем хендлерам :ref:`менеджера <api_router>`. Она оборачивает каждый его хендлер по отдельности.
Сколько в менеджере хендлеров, столько раз сработает и внешняя мидлварь:

.. code-block:: python

   router = Router()


   @router.on_new_message.handler_outer_middleware()
   async def outer(next_call: Callable[..., Any], ctx: DispatchingContext) -> None:
       # Хендлер, который мидлварь сейчас оборачивает.
       name = ctx['handler'].name
       print(f'outer для {name}: до next_call')
       await next_call(ctx)
       print(f'outer для {name}: после next_call')


   @router.on_new_message(filters.MessageTextFilter('!help'))
   async def print_help(message: Message) -> None:
       print('Кто-то просит о помощи')


   @router.on_new_message()
   async def print_text(message: Message) -> None:
       print(f'Сообщение: {message.text}')

.. code-block:: text

   # Сообщение «Привет!»
   outer для print_help: до next_call
   outer для print_help: после next_call
   outer для print_text: до next_call
   Сообщение: Привет!
   outer для print_text: после next_call

.. animation:: /_static/svg/middleware-handler.svg
   :alt: Анимация: внешняя мидлварь хендлера срабатывает отдельно для print_help и для print_text. Фильтр не пропускает сообщение «Привет!» к print_help, но мидлварь выполняется до конца в обоих случаях.

Мидлварей может быть несколько. Они срабатывают в порядке регистрации, а их код после ``next_call`` - в обратном порядке:

.. code-block:: python

   router = Router()


   @router.on_new_message.handler_outer_middleware()
   async def first(next_call: Callable[..., Any], ctx: DispatchingContext) -> None:
       print('first: до next_call')
       await next_call(ctx)  # вызов мидлвари second
       print('first: после next_call')


   @router.on_new_message.handler_outer_middleware()
   async def second(next_call: Callable[..., Any], ctx: DispatchingContext) -> None:
       print('second: до next_call')
       await next_call(ctx)  # вызов самого хендлера
       print('second: после next_call')


   @router.on_new_message()
   async def print_message(message: Message) -> None:
       print(f'Сообщение: {message.text}')

.. code-block:: text

   # Сообщение «Привет!»
   first: до next_call
   second: до next_call
   Сообщение: Привет!
   second: после next_call
   first: после next_call

Мидлвари :ref:`из декоратора хендлера <first_middleware>` срабатывают после тех, что добавлены в менеджер для всех хендлеров.

Если мидлварь лежит в другом модуле, её можно добавить и без декоратора:

.. code-block:: python

   router.on_new_message.handler_outer_middleware.register_middleware(measure_time)

.. _manager_middlewares:

Мидлвари менеджеров
-------------------

Мидлварь менеджера оборачивает сразу все его хендлеры, поэтому срабатывает один раз на событие. Внешняя стоит перед
:ref:`фильтром менеджера <manager_filters>`, а внутренняя - после него:

.. code-block:: python

   router = Router()
   # Системные сообщения не дойдут до хендлеров.
   router.on_new_message.set_filter(filters.MessageTypeFilter.NON_SYSTEM)


   @router.on_new_message.manager_outer_middleware()
   async def outer(next_call: Callable[..., Any], ctx: DispatchingContext) -> None:
       print('outer: до next_call')
       await next_call(ctx)
       print('outer: после next_call')


   @router.on_new_message.manager_inner_middleware()
   async def inner(next_call: Callable[..., Any], ctx: DispatchingContext) -> None:
       print('inner: до next_call')
       await next_call(ctx)  # все хендлеры on_new_message
       print('inner: после next_call')


   @router.on_new_message()
   async def print_text(message: Message) -> None:
       print(f'Сообщение: {message.text}')


   @router.on_new_message()
   async def print_sender(message: Message) -> None:
       print(f'Отправитель: {message.sender_username}')

.. code-block:: text

   # Сообщение «Привет!»
   outer: до next_call
   inner: до next_call
   Сообщение: Привет!
   Отправитель: Ivan
   inner: после next_call
   outer: после next_call

   # Новый отзыв, это системное сообщение
   outer: до next_call
   outer: после next_call

.. animation:: /_static/svg/middleware-manager.svg
   :alt: Анимация: внешняя мидлварь менеджера оборачивает фильтр on_new_message. Новый отзыв не проходит фильтр, поэтому внутренняя мидлварь менеджера и все его хендлеры пропущены, а внешняя выполняется до конца.

Если событие менеджеру не подходит, например в ``on_new_message`` пришла новая продажа, не сработают даже его внешние мидлвари.

.. _router_middlewares:

Мидлвари роутеров
-----------------

Мидлварь роутера оборачивает всё, что в нём есть: и менеджеры, и :ref:`вложенные роутеры <nested_routers>`. Внешняя стоит перед
:ref:`фильтром роутера <router_filters>`, а внутренняя - после него:

.. code-block:: python

   from funpaybotengine.dispatching.events import Event, NewMessage


   def from_admin(event: Event) -> bool:
       return isinstance(event, NewMessage) and event.message.sender_username == 'admin'


   router = Router()
   admin_router = Router(name='admin')
   admin_router.set_filter(from_admin)
   router.attach_router(admin_router)


   @admin_router.outer_middleware()
   async def outer(next_call: Callable[..., Any], ctx: DispatchingContext) -> None:
       print('outer: до next_call')
       await next_call(ctx)
       print('outer: после next_call')


   @admin_router.inner_middleware()
   async def inner(next_call: Callable[..., Any], ctx: DispatchingContext) -> None:
       print('inner: до next_call')
       await next_call(ctx)  # всё, что есть в admin_router
       print('inner: после next_call')


   # Этот хендлер лежит в router, мидлвари admin_router его не касаются.
   @router.on_new_message()
   async def print_text(message: Message) -> None:
       print(f'Сообщение: {message.text}')


   @admin_router.on_new_message()
   async def print_admin(message: Message) -> None:
       print(f'Сообщение от админа: {message.text}')

.. code-block:: text

   # Сообщение «Привет!» от admin
   Сообщение: Привет!
   outer: до next_call
   inner: до next_call
   Сообщение от админа: Привет!
   inner: после next_call
   outer: после next_call

   # Сообщение «Привет!» от Ivan
   Сообщение: Привет!
   outer: до next_call
   outer: после next_call

.. animation:: /_static/svg/middleware-router.svg
   :alt: Анимация: внешняя мидлварь роутера оборачивает фильтр admin_router. Сообщение от Ivan не проходит фильтр, поэтому внутренняя мидлварь роутера и весь admin_router пропущены, а внешняя выполняется до конца.

Чтобы мидлварь срабатывала на все события бота, добавьте её в корневой роутер.

Через мидлвари роутера проходят события всех типов, поэтому не все :ref:`аргументы <middleware_arguments>` в них доступны.

.. _middleware_data:

Передача данных в хендлер
-------------------------

Всё, что мидлварь положит в ``ctx`` до вызова ``next_call``, хендлер сможет получить как аргумент:

.. code-block:: python

   from typing import TextIO

   router = Router()


   @router.on_new_message.manager_outer_middleware()
   async def open_log(next_call: Callable[..., Any], ctx: DispatchingContext) -> None:
       with open('messages.log', 'a', encoding='utf-8') as log_file:
           ctx['log_file'] = log_file
           await next_call(ctx)
       # Все хендлеры закончили, файл закрыт.


   @router.on_new_message()
   async def save_message(message: Message, log_file: TextIO) -> None:
       log_file.write(f'{message.sender_username}: {message.text}\n')

Так же можно передать, например, подключение к базе. Данные получит всё, что находится внутри мидлвари: другие мидлвари, фильтры
и хендлеры.

Данные, которые :ref:`вернул фильтр <passing_data>`, тоже попадают в ``ctx``. Внутренняя мидлварь может взять их сразу, а
внешняя до вызова ``next_call`` их ещё не видит.

.. note::

   Хендлеры с ``as_task=True`` работают в фоне, и мидлвари менеджера и роутера их не ждут. В примере выше файл для
   такого хендлера мог бы закрыться слишком рано. Мидлвари хендлеров работают в фоне вместе с ними, поэтому здесь
   подойдут именно они.

.. _middleware_stop:

Остановка события
-----------------

Если не вызвать ``next_call``, событие не пойдёт дальше:

.. code-block:: python

   router = Router()
   banned = {'spammer'}


   @router.on_new_message.manager_outer_middleware()
   async def skip_banned(
       next_call: Callable[..., Any], ctx: DispatchingContext, message: Message
   ) -> None:
       if message.sender_username in banned:
           print(f'Пропускаем сообщение от {message.sender_username}')
           return  # next_call не вызван
       await next_call(ctx)


   @router.on_new_message()
   async def print_message(message: Message) -> None:
       print(f'Сообщение: {message.text}')

.. code-block:: text

   # Сообщение «Привет!» от Ivan
   Сообщение: Привет!

   # Сообщение «Привет!» от spammer
   Пропускаем сообщение от spammer

В этом примере сообщение от ``spammer`` не дойдёт до хендлеров ``router.on_new_message``. Хендлеры других роутеров его получат.

.. warning::

   Если вы забудете вызвать ``next_call``, ошибки не будет, но хендлеры внутри мидлвари никогда не сработают.

.. _middleware_errors:

Ошибки
------

Ошибку из хендлера, его фильтра и следующих мидлварей этого хендлера можно поймать во внешней мидлвари хендлера:

.. code-block:: python

   router = Router()


   @router.on_new_message.handler_outer_middleware()
   async def catch_errors(
       next_call: Callable[..., Any], ctx: DispatchingContext, message: Message
   ) -> None:
       try:
           await next_call(ctx)
       except ValueError:
           print(f'«{message.text}» - это не число')


   @router.on_new_message()
   async def double(message: Message) -> None:
       print(int(message.text or '') * 2)

.. code-block:: text

   # Сообщение «21»
   42

   # Сообщение «Привет!»
   «Привет!» - это не число

Пойманная ошибка уже не попадёт ни в :attr:`~funpaybotengine.Router.on_error`, ни в лог. Если она нужна и там, вызовите в конце
``except`` ещё и ``raise``.

Мидлвари менеджера и роутера ошибок из хендлеров не видят: к этому моменту они уже обработаны.

Если ошибка произойдёт в самой мидлвари, она, как и ошибка в хендлере, попадёт в :attr:`~funpaybotengine.Router.on_error` или
в лог, а бот продолжит работать. Если это случилось до вызова ``next_call``, событие дальше не пойдёт.

Полный пример
-------------

Пример бота, который не отвечает пользователям из чёрного списка и замеряет время работы хендлеров:

.. code-block:: python

   import time
   import asyncio
   from typing import Any
   from collections.abc import Callable

   from eventry.asyncio import DispatchingContext
   from funpaybotengine import Bot, Router, Dispatcher, filters
   from funpaybotengine.types import Message

   router = Router()


   # Один раз на сообщение, до всех хендлеров. banned передал диспетчер.
   @router.on_new_message.manager_outer_middleware()
   async def skip_banned(
       next_call: Callable[..., Any],
       ctx: DispatchingContext,
       message: Message,
       banned: set[str],
   ) -> None:
       if message.sender_username not in banned:
           await next_call(ctx)


   # Внутренняя, поэтому замеряет только те хендлеры, фильтр которых пропустил сообщение.
   @router.on_new_message.handler_inner_middleware()
   async def measure_time(next_call: Callable[..., Any], ctx: DispatchingContext) -> None:
       start = time.monotonic()
       await next_call(ctx)
       print(f'{ctx["handler"].name}: {time.monotonic() - start:.2f} с')


   @router.on_new_message(filters.MessageTextFilter('!ping'))
   async def ping(message: Message) -> None:
       await message.reply('pong')


   @router.on_new_message(filters.MessageTextFilter('!help'))
   async def send_help(message: Message) -> None:
       await message.reply('Напишите !ping, чтобы проверить бота.')


   async def main() -> None:
       bot = Bot(golden_key='ваш golden_key')
       # Всё из context можно получить и в мидлварях.
       dp = Dispatcher(router, context={'banned': {'spammer'}})

       # Слушаем события, пока программу не остановят.
       await bot.listen_events(dp)


   asyncio.run(main())

.. _all_middlewares:

Матрёшка из мидлварей
---------------------

Так выглядит путь события, если в одном роутере есть всё сразу: мидлвари и фильтры роутера, менеджера и хендлера.

.. code-block:: python

   # Создаёт мидлварь, которая пишет своё имя до и после next_call.
   def make_middleware(name: str) -> Callable[..., Any]:
       async def middleware(next_call: Callable[..., Any], ctx: DispatchingContext) -> None:
           print(f'{name}: до next_call')
           await next_call(ctx)
           print(f'{name}: после next_call')

       return middleware


   # Создаёт фильтр, который пишет своё имя и пропускает любое событие.
   def make_filter(name: str) -> Callable[..., bool]:
       def check() -> bool:
           print(name)
           return True

       return check


   router = Router()
   manager = router.on_new_message

   # Роутер
   router.outer_middleware.register_middleware(make_middleware('router outer'))
   router.set_filter(make_filter('фильтр роутера'))
   router.inner_middleware.register_middleware(make_middleware('router inner'))

   # Менеджер
   manager.manager_outer_middleware.register_middleware(make_middleware('manager outer'))
   manager.set_filter(make_filter('фильтр менеджера'))
   manager.manager_inner_middleware.register_middleware(make_middleware('manager inner'))

   # Хендлер
   manager.handler_outer_middleware.register_middleware(make_middleware('handler outer'))
   manager.handler_inner_middleware.register_middleware(make_middleware('handler inner'))


   @manager(make_filter('фильтр хендлера'))
   async def print_message(message: Message) -> None:
       print(f'Сообщение: {message.text}')

.. code-block:: text

   # Сообщение «Привет!»
   router outer: до next_call
   фильтр роутера
   router inner: до next_call
   manager outer: до next_call
   фильтр менеджера
   manager inner: до next_call
   handler outer: до next_call
   фильтр хендлера
   handler inner: до next_call
   Сообщение: Привет!
   handler inner: после next_call
   handler outer: после next_call
   manager inner: после next_call
   manager outer: после next_call
   router inner: после next_call
   router outer: после next_call

.. animation:: /_static/svg/middleware-layers.svg
   :alt: Анимация: вложенные прямоугольники. Событие входит в мидлварь роутера, проходит фильтр и следующие мидлвари до хендлера в центре, а затем возвращается наружу через те же мидлвари, но уже без фильтров.

Каждая мидлварь содержит в себе всё, что выполняется при вызове ``next_call``: внешняя - фильтр и внутреннюю мидлварь, внутренняя -
следующий уровень.

Если один из фильтров не пропустит событие, всё, что находится под ним, будет пропущено. Мидлвари, внутри которых стоит этот
фильтр, всё равно закончат работу.
