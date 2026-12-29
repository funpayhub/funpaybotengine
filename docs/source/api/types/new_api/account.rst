Аккаунт
=======

.. autoclass:: funpaybotengine.types.new_api.account.GetAccountAPIResponse
   :members:
   :show-inheritance:
   :exclude-members: model_config, model_post_init
   :member-order: bysource

.. autoclass:: funpaybotengine.types.new_api.account.Account(*, raw_source: str = '', user_id: int, username: str, avatar: AccountAvatar | None = None, locale: str, created_at: datetime, rating: int | None = None, review_count: int, currency: str, is_seller: bool, balances: dict[str, AccountBalance] = {}, deal: AccountDeal, banned: bool, ban: AccountBan | None = None, session: AccountSession)
   :members:
   :show-inheritance:
   :exclude-members: model_config, model_post_init
   :member-order: bysource

.. autoclass:: funpaybotengine.types.new_api.account.AccountAvatar
   :members:
   :show-inheritance:
   :exclude-members: model_config, model_post_init
   :member-order: bysource

.. autoclass:: funpaybotengine.types.new_api.account.AccountBalance
   :members:
   :show-inheritance:
   :exclude-members: model_config, model_post_init
   :member-order: bysource

.. autoclass:: funpaybotengine.types.new_api.account.AccountDeal(*, raw_source: str = '', balances: dict[str, AccountBalance] = {})
   :members:
   :show-inheritance:
   :exclude-members: model_config, model_post_init
   :member-order: bysource

.. autoclass:: funpaybotengine.types.new_api.account.AccountBan
   :members:
   :show-inheritance:
   :exclude-members: model_config, model_post_init
   :member-order: bysource

.. autoclass:: funpaybotengine.types.new_api.account.AccountSession
   :members:
   :show-inheritance:
   :exclude-members: model_config, model_post_init
   :member-order: bysource

Исходный код
------------

.. pysource:: funpaybotengine.types.new_api.account.GetAccountAPIResponse

.. pysource:: funpaybotengine.types.new_api.account.Account

.. pysource:: funpaybotengine.types.new_api.account.AccountAvatar

.. pysource:: funpaybotengine.types.new_api.account.AccountBalance

.. pysource:: funpaybotengine.types.new_api.account.AccountDeal

.. pysource:: funpaybotengine.types.new_api.account.AccountBan

.. pysource:: funpaybotengine.types.new_api.account.AccountSession
