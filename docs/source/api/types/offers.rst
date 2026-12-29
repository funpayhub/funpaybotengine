Лоты
====

.. autoclass:: funpaybotengine.types.offers.OfferPreview
   :members:
   :show-inheritance:
   :exclude-members: model_config, model_post_init
   :member-order: bysource

.. autoclass:: funpaybotengine.types.offers.OfferSeller
   :members:
   :show-inheritance:
   :exclude-members: model_config, model_post_init
   :member-order: bysource

.. autoclass:: funpaybotengine.types.offers.OfferFields(*, raw_source: str = '', fields_dict: dict[str, str] = {}, fields_names: dict[str, str] = {})
   :members:
   :show-inheritance:
   :exclude-members: model_config, model_post_init
   :member-order: bysource

   .. automethod:: set_currency_amount(server_id: int, side_id: int, amount: int | float | None) -> None

      Устанавливает количество игровой валюты.

      Только для лотов с игровой валютой (``chips``).

      Название поля: ``offer[<server_id>][<side_id>][amount]``

      :param server_id: ID сервера.
      :param side_id: ID стороны.
      :param amount: Количество игровой валюты. Если ``None``, поле удаляется.

   .. automethod:: set_currency_price(server_id: int, side_id: int, price: int | float | None) -> None

      Устанавливает цену игровой валюты.

      Только для лотов с игровой валютой (``chips``).

      Название поля: ``offer[<server_id>][<side_id>][price]``

      :param server_id: ID сервера.
      :param side_id: ID стороны.
      :param price: Цена игровой валюты. Если ``None``, поле удаляется.

   .. automethod:: set_currency_status(server_id: int, side_id: int, status: bool | None) -> None

      Включает или отключает лот с игровой валютой.

      Только для лотов с игровой валютой (``chips``).

      Название поля: ``offer[<server_id>][<side_id>][active]``

      :param server_id: ID сервера.
      :param side_id: ID стороны.
      :param status: ``True`` включает лот, ``False`` отключает его. Если ``None``, поле удаляется.

Исходный код
------------

.. pysource:: funpaybotengine.types.offers.OfferPreview

.. pysource:: funpaybotengine.types.offers.OfferSeller

.. pysource:: funpaybotengine.types.offers.OfferFields
