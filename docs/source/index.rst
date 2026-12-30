.. title:: funpaybotengine

.. image:: _static/svg/title-dark.svg
   :class: dark-only
   :align: center
   :width: 50%
   :alt: funpaybotengine


.. image:: _static/svg/title-light.svg
   :class: light-only
   :align: center
   :width: 50%
   :alt: funpaybotengine

.. rst-class:: lead

   **funpaybotengine** - это современный и полностью асинхронный фреймворк для легкого создания мощных и многофункциональных
   FunPay ботов на Python.

.. grid:: 1 1 2 3
   :gutter: 2
   :margin: 4 0 0 0
   :padding: 0
   :class-row: surface

   .. grid-item-card:: :octicon:`zap` Скорость

      Страницы FunPay разбирает `selectolax <https://github.com/rushter/selectolax>`__, очень быстрый парсер на C. Благодаря ему
      **funpaybotengine** получает данные с FunPay с невероятной соростью!

   .. grid-item-card:: :octicon:`smiley` Удобство
      :link: api/bot
      :link-type: doc

      Если вы писали ботов на `aiogram <https://github.com/aiogram/aiogram>`__ или похожих фреймворках, всё уже знакомо: диспетчер,
      роутеры, хендлеры, фильтры и мидлвари.

   .. grid-item-card:: :octicon:`book` Документация
      :link: api/methods/index
      :link-type: doc

      **funpaybotengine** имеет подброно написанную документацию, чтобы вы могли найти ответы на любой ваш вопрос.

   .. grid-item-card:: :octicon:`verified` Проверено в бою

      Библиотека уже используется в приложениях и проверена на деле, а не только в ситетических тестах.

   .. grid-item-card:: :octicon:`code-square` Типизировано
      :link: api/types/index
      :link-type: doc

      FunPay отдаёт HTML, а вы получаете готовые модели pydantic: сообщения, заказы, лоты и т.д.

   .. grid-item-card:: :octicon:`rocket` Готово к новому API
      :link: api/methods/new_api/index
      :link-type: doc

      FunPay готовит редизайн и новый API. Все нововведения быстро добавляются в **funpaybotengine**!


.. grid:: 1 3 3 3
   :gutter: 2
   :margin: 5 0 0 0

   .. grid-item::

      .. button-ref:: /installation
         :ref-type: doc
         :color: primary
         :class: logo-blue
         :outline:
         :expand:

         Установка

   .. grid-item::

      .. button-ref:: /getting_started
         :ref-type: doc
         :color: primary
         :class: logo-green
         :outline:
         :expand:

         Начало работы

   .. grid-item::

      .. button-ref:: /api/bot
         :ref-type: doc
         :color: primary
         :class: logo-ink
         :outline:
         :expand:

         API

.. rubric:: Ваще крутые

.. contributors:: funpayhub/funpaybotengine
   :avatars:
   :contributions:


.. toctree::
   :maxdepth: 2
   :caption: Разработка бота с funpaybotengine
   :hidden:

   installation
   getting_started
   handlers
   routers
   filters
   middlewares


.. toctree::
   :maxdepth: 2
   :caption: API
   :hidden:

   api/bot
   api/routing/index
   api/methods/index
   api/types/index
