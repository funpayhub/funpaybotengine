Фильтры
=======

Фильтры решают, какие :doc:`события <api/routing/events/index>` дойдут до :doc:`хендлера <handlers>`, а какие нет. Например: только сообщения с определённым текстом или только сообщения от
определённого пользователя.

То же самое можно сделать и с помощью ``if`` внутри хендлера, но фильтр можно использовать повторно, :ref:`объединить с другими <combining_filters>`
или поставить сразу на целый :ref:`менеджер <manager_filters>` или :ref:`роутер <router_filters>`.

.. _handler_filters:

Фильтры хендлеров
-----------------

Чтобы добавить фильтр хендлеру, передайте его в декоратор:

.. code-block:: python

   from funpaybotengine import Router, filters
   from funpaybotengine.types import Message

   router = Router()


   # Получит только сообщения с текстом «!help».
   @router.on_new_message(filters.MessageTextFilter('!help'))
   async def print_help(message: Message) -> None:
       print('Кто-то просит о помощи')


   # Фильтра нет, поэтому получит все сообщения.
   @router.on_new_message()
   async def print_message(message: Message) -> None:
       print(f'Сообщение: {message.text}')

.. code-block:: text

   # Сообщение «!help»
   Кто-то просит о помощи
   Сообщение: !help

   # Сообщение «Привет!»
   Сообщение: Привет!

Фильтр хендлера влияет только на хэндлер, к которому он привязан. Остальные хендлеры получат событие как обычно.

.. image:: _static/filter-handler-dark.svg
   :class: dark-only
   :align: center
   :width: 420px
   :alt: Анимация: фильтр стоит между менеджером on_new_message и хендлером print_help. Сообщение «Привет!» не доходит до print_help, но доходит до print_message.

.. image:: _static/filter-handler-light.svg
   :class: light-only
   :align: center
   :width: 420px
   :alt: Анимация: фильтр стоит между менеджером on_new_message и хендлером print_help. Сообщение «Привет!» не доходит до print_help, но доходит до print_message.

.. _manager_filters:

Фильтры менеджеров
------------------

Если один и тот же фильтр нужен всем хендлерам :ref:`менеджера <api_router>`, поставьте его на сам менеджер:

.. code-block:: python

   from funpaybotengine.dispatching.events import NewReview

   router = Router()
   # Действует на все хендлеры on_new_message.
   router.on_new_message.set_filter(filters.MessageTypeFilter.NON_SYSTEM)


   # Системные сообщения сюда уже не дойдут.
   @router.on_new_message()
   async def print_message(message: Message) -> None:
       print(f'on_new_message: {message.text}')


   # Это другой менеджер, фильтр на него не действует.
   @router.on_new_review()
   async def print_review(event: NewReview) -> None:
       print(f'on_new_review: отзыв к заказу {event.order_id}')

.. code-block:: text

   # Сообщение «Привет!»
   on_new_message: Привет!

   # Новый отзыв
   on_new_review: отзыв к заказу ABCD1234

О :doc:`новом отзыве <api/routing/events/reviews>` FunPay сообщает системным сообщением, поэтому до хендлеров :attr:`~funpaybotengine.Router.on_new_message` он теперь не доходит. На другие
менеджеры этот фильтр не влияет.

.. image:: _static/filter-manager-dark.svg
   :class: dark-only
   :align: center
   :width: 420px
   :alt: Анимация: фильтр стоит между роутером и менеджером on_new_message. Новый отзыв не доходит до всех хендлеров этого менеджера.

.. image:: _static/filter-manager-light.svg
   :class: light-only
   :align: center
   :width: 420px
   :alt: Анимация: фильтр стоит между роутером и менеджером on_new_message. Новый отзыв не доходит до всех хендлеров этого менеджера.

.. warning::

   У менеджера может быть только один фильтр: новый ``set_filter`` заменит старый, а ``set_filter(None)`` уберёт его,
   поэтому, если вам нужно передать несколько фильтров, :ref:`объедените их <combining_filters>`.

.. _router_filters:

Фильтры роутеров
----------------

Фильтр можно поставить и на весь :doc:`роутер <routers>`. Если событие его не пройдёт, его не получат ни менеджеры этого роутера, ни
:ref:`вложенные в него роутеры <nested_routers>`. Фильтром здесь служит обычная функция (см. :ref:`custom_filters`):

.. code-block:: python

   from funpaybotengine.dispatching.events import Event, NewMessage


   def from_admin(event: Event) -> bool:
       # Сюда приходят любые события, поэтому проверяем тип.
       return isinstance(event, NewMessage) and event.message.sender_username == 'admin'


   router = Router()
   admin_router = Router(name='admin')
   # Действует на всё, что есть в admin_router.
   admin_router.set_filter(from_admin)
   router.attach_router(admin_router)


   # Получит все сообщения, в том числе от admin.
   @router.on_new_message()
   async def print_message(message: Message) -> None:
       print(f'Сообщение: {message.text}')


   # Получит только сообщения от admin.
   @admin_router.on_new_message()
   async def print_admin_message(message: Message) -> None:
       print(f'Сообщение от админа: {message.text}')

.. code-block:: text

   # Сообщение «Привет!» от Ivan
   Сообщение: Привет!

   # Сообщение «Привет!» от admin
   Сообщение: Привет!
   Сообщение от админа: Привет!

.. image:: _static/filter-router-dark.svg
   :class: dark-only
   :align: center
   :width: 420px
   :alt: Анимация: фильтр стоит перед вложенным роутером admin_router. Сообщение от Ivan не доходит до всего, что находится внутри этого роутера, но доходит до print_message.

.. image:: _static/filter-router-light.svg
   :class: light-only
   :align: center
   :width: 420px
   :alt: Анимация: фильтр стоит перед вложенным роутером admin_router. Сообщение от Ivan не доходит до всего, что находится внутри этого роутера, но доходит до print_message.

.. warning::

   Через фильтр роутера проходят **все** события, а не только сообщения: :doc:`продажи <api/routing/events/sales>`,
   :doc:`ошибки <api/routing/events/service>`,
   :doc:`служебные события <api/routing/events/service>`. Поэтому:

   - принимайте в нём ``event`` и проверяйте его :doc:`тип <api/routing/events/index>`. Если указать ``message``, фильтр
     будет падать на каждом событии, в котором нет сообщения. По этой же причине не ставьте на роутер готовые фильтры
     сообщений;
   - не добавляйте :attr:`~funpaybotengine.Router.on_error` в роутер с таким фильтром, как в примере: события об ошибках он тоже не
     пропустит.

.. _custom_filters:

Кастомные фильтры
-----------------

Фильтр - это функция, которая возвращает ``True``, если событие подходит, и ``False``, если нет. Она может быть как обычной,
так и асинхронной. Аргументы фильтр получает так же, как и :doc:`хендлер <handlers>`: по имени из контекста
:doc:`события <api/routing/events/base>` или :doc:`диспетчера <api/routing/dispatcher>`.

.. code-block:: python

   def is_command(message: Message) -> bool:
       # Если в сообщении только картинка, text равен None.
       return message.text is not None and message.text.startswith('!')


   # Получит только сообщения, которые начинаются с «!».
   @router.on_new_message(is_command)
   async def print_command(message: Message) -> None:
       print(f'Команда: {message.text}')


Для коротких проверок подойдёт и ``lambda``:

.. code-block:: python

   # Сообщения с вашего аккаунта сюда не попадут.
   @router.on_new_message(lambda message: not message.from_me)
   async def print_incoming(message: Message) -> None:
       print(f'Сообщение не от меня: {message.text}')

Фильтр так же можно сделать в виде класса. Для этого его необходиом наследовать от ``filters.Filter`` и реализовать метод ``__call__``:

.. code-block:: python

   # Один фильтр для любого префикса.
   class StartsWith(filters.Filter):
       def __init__(self, prefix: str) -> None:
           super().__init__()  # обязательно, без этого фильтр не заработает
           self.prefix = prefix

       async def __call__(self, message: Message) -> bool:
           return message.text is not None and message.text.startswith(self.prefix)


   # Получит только сообщения, которые начинаются с «?».
   @router.on_new_message(StartsWith('?'))
   async def print_question(message: Message) -> None:
       print(f'Вопрос: {message.text}')

.. _passing_data:

Передача данных в хендлер
-------------------------

Вместо ``True`` фильтр может вернуть словарь. Тогда событие пройдёт, а всё, что лежит в словаре, хендлер сможет получить
как аргументы:

.. code-block:: python

   def parse_price(message: Message) -> bool | dict[str, str]:
       if message.text is None or not message.text.startswith('!price '):
           # Это не команда !price, событие не пройдёт.
           return False
       # Событие пройдёт, а хендлер получит аргумент product.
       return {'product': message.text.removeprefix('!price ')}


   @router.on_new_message(parse_price)
   async def print_price(product: str) -> None:
       print(f'Спрашивают цену на {product}')

.. code-block:: text

   # Сообщение «!price золото»
   Спрашивают цену на золото

.. warning::

   Учтите, что пустой словарь тоже пропускает событие.

.. _combining_filters:

Объединение фильтров
--------------------

Иногда вам может быть нужно дать хендлеру несколько фильтров, но он принимает только один. В этом случае
вы можете объединить фильтры:

.. list-table::
   :header-rows: 1

   * - Оператор
     - Функция
     - Аналог в Python
     - Когда событие пройдёт
   * - ``a & b``
     - ``filters.all_of(a, b)``
     - ``a and b``, ``all([a, b])``
     - прошли все фильтры
   * - ``a | b``
     - ``filters.any_of(a, b)``
     - ``a or b``, ``any([a, b])``
     - прошёл хотя бы один
   * - ``~a``
     - ``filters.not_(a)``
     - ``not a``
     - фильтр не прошёл

.. code-block:: python

   # Команды от всех, кроме пользователя spammer.
   @router.on_new_message(StartsWith('!') & ~filters.MessageSenderUsernameFilter('spammer'))
   async def print_allowed(message: Message) -> None:
       print(f'{message.sender_username}: {message.text}')

.. code-block:: text

   # Сообщение «!help» от Ivan
   Ivan: !help

   # Сообщение «!help» от spammer
   # Ничего не выведет

Операторы работают с :ref:`class-based фильтрами <custom_filters>`, а с обычными функциями - нет. Для функций используйте
``all_of``, ``any_of`` и ``not_``:

.. code-block:: python

   # Сработает, только если пройдут оба фильтра.
   @router.on_new_message(filters.all_of(is_command, lambda message: not message.from_me))
   async def print_incoming_command(message: Message) -> None:
       print(f'Команда не от меня: {message.text}')

.. note::

   Фильтры проверяются слева направо. Как только результат ясен, остальные уже не вызываются.

Порядок проверки
----------------

Фильтры проверяются от общего к частному:

.. list-table::
   :header-rows: 1

   * - Фильтр
     - Что пропускается, если событие не прошло
     - Кто получит :ref:`данные из словаря <passing_data>`
   * - :ref:`роутера <router_filters>`
     - весь роутер вместе с вложенными
     - все хендлеры роутера и вложенных роутеров
   * - :ref:`менеджера <manager_filters>`
     - все хендлеры менеджера
     - все хендлеры менеджера
   * - :ref:`хендлера <handler_filters>`
     - только этот хендлер
     - только этот хендлер

Ошибки
------

Если в фильтре произойдёт ошибка, событие его не пройдёт, а бот продолжит работать. Сама ошибка попадёт в
:attr:`~funpaybotengine.Router.on_error` или в лог, как и ошибка в хендлере.

Полный пример
-------------

Пример бота, который отвечает на команды ``!help`` и ``!price``:

.. code-block:: python

   import asyncio

   from funpaybotengine import Bot, Router, Dispatcher, filters
   from funpaybotengine.types import Message


   # Пропускает сообщения, в которых первое слово - нужная команда.
   class Command(filters.Filter):
       def __init__(self, name: str) -> None:
           super().__init__()
           self.name = name

       async def __call__(self, message: Message) -> bool | dict[str, str]:
           if message.text is None:
               return False

           name, _, argument = message.text.partition(' ')
           # Хендлер сможет получить всё, что идёт после команды, в аргументе argument.
           return {'argument': argument} if name == self.name else False


   router = Router()

   # Системные сообщения FunPay не дойдут ни до одного хендлера on_new_message.
   router.on_new_message.set_filter(filters.MessageTypeFilter.NON_SYSTEM)


   # Сработает и на команду, и на обычное сообщение «Помощь».
   @router.on_new_message(Command('!help') | filters.MessageTextFilter('Помощь'))
   async def send_help(message: Message) -> None:
       await message.reply('Чтобы узнать цену, напишите !price и название товара.')


   # argument передал фильтр, а prices - диспетчер.
   @router.on_new_message(Command('!price'))
   async def send_price(message: Message, argument: str, prices: dict[str, str]) -> None:
       await message.reply(prices.get(argument, 'Такого товара нет.'))


   async def main() -> None:
       bot = Bot(golden_key='ваш golden_key')
       # Всё из context можно получить в любом хендлере.
       dp = Dispatcher(router, context={'prices': {'золото': '100 рублей'}})

       # Слушаем события, пока программу не остановят.
       await bot.listen_events(dp)


   asyncio.run(main())
