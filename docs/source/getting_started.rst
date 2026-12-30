Первый бот
==========

В этом разделе вы создадите первого бота на **funpaybotengine**. Он будет отвечать ``pong`` на сообщение ``!ping``.

Создание бота
-------------

Бот - это просто экземпляр класса :class:`~funpaybotengine.Bot`. Чтобы создать его, нужен ``golden_key``.
``golden_key`` лежит в одноимённой cookie: войдите в аккаунт на funpay.com и скопируйте
её значение из браузера. Никому не показывайте ключ, он даёт полный доступ к аккаунту.

.. code-block:: python

   from funpaybotengine import Bot

   bot = Bot(golden_key='ваш golden_key')

Такой бот уже умеет делать запросы. Например:

.. code-block:: python

   import asyncio

   from funpaybotengine import Bot


   async def main() -> None:
       bot = Bot(golden_key='ваш golden_key')

       async with bot.session:
           await bot.update()
           profile = await bot.get_profile_page(bot.userid)
           print(profile.username, profile.registration_date_text)


   asyncio.run(main())

``bot.update()`` загружает данные аккаунта. Здесь он нужен, чтобы узнать ``bot.userid``. В остальных случаях вызывать
его не обязательно: перед первым запросом бот сделает это сам. ``async with bot.session`` закрывает соединение, когда
запросы закончились.

Но о новых сообщениях, заказах и других событиях такой бот не узнает. Для этого понадобятся роутер, хендлер и диспетчер.

Роутер и хендлеры
-----------------

Хендлер - это функция, которая обрабатывает событие. Создайте :doc:`роутер <routers>` и добавьте к нему хендлер:

.. code-block:: python

   from funpaybotengine import Router, filters
   from funpaybotengine.types import Message

   router = Router()


   @router.on_new_message(filters.MessageTextFilter('!ping'))
   async def ping(message: Message) -> None:
       await message.reply('pong')

В этом примере ``router`` - это роутер, а ``router.on_new_message`` - один из его менеджеров хендлеров. У каждого
менеджера свой тип событий: у ``on_new_message`` это новые сообщения, у ``on_new_sale`` - новые продажи. Все менеджеры
перечислены на странице :class:`~funpaybotengine.Router`.

Роутер проводит событие через свои менеджеры, а затем через вложенные роутеры, если они есть.

Фильтр ``MessageTextFilter`` пропускает к хендлеру только сообщения, текст которых в точности равен ``!ping``.
Аргументы хендлер получает по имени, поэтому не переименовывайте ``message``.

Передайте роутер диспетчеру
---------------------------

.. code-block:: python

   from funpaybotengine import Dispatcher

   dp = Dispatcher(router)

:class:`Диспетчер <funpaybotengine.Dispatcher>` принимает события от бота и передаёт их роутеру.

Роутеры можно :ref:`вкладывать друг в друга <nested_routers>`: ``router.attach_router(other_router)``. Если у вас получилось целое дерево,
передайте диспетчеру корневой роутер, а до остальных события дойдут через него.

Запустите бота
--------------

Осталось начать слушать события:

.. code-block:: python

   await bot.listen_events(dp)

Теперь бот каждые несколько секунд спрашивает у FunPay, что нового, и отдаёт события диспетчеру.

Полный пример
-------------

.. code-block:: python

   import asyncio

   from funpaybotengine import Bot, Router, Dispatcher, filters
   from funpaybotengine.types import Message

   # Роутер проводит события через свои менеджеры хендлеров.
   router = Router()


   # on_new_message - менеджер новых сообщений.
   # Фильтр пропускает только сообщения с текстом '!ping'.
   @router.on_new_message(filters.MessageTextFilter('!ping'))
   async def ping(message: Message) -> None:
       # Отвечаем в тот же чат.
       await message.reply('pong')


   async def main() -> None:
       bot = Bot(golden_key='ваш golden_key')

       # Диспетчер принимает события от бота и передаёт их роутеру.
       dp = Dispatcher(router)

       # Слушаем события, пока программу не остановят.
       await bot.listen_events(dp)


   asyncio.run(main())

Запустите его и напишите боту ``!ping`` с другого аккаунта.

Бот обрабатывает только сообщения, пришедшие после запуска, и пропускает свои ответы. А вот сообщения, которые вы
пишете с аккаунта бота вручную, он не пропускает.
