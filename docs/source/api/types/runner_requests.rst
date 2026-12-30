Запросы к раннеру
=================

.. autoclass:: funpaybotengine.types.requests.runner.RequestableObject
   :members:
   :show-inheritance:
   :exclude-members: model_config, model_post_init
   :member-order: bysource

.. autoclass:: funpaybotengine.types.requests.runner.OrdersCountersRequestObject(*, runner_tag: str = ...)
   :members:
   :show-inheritance:
   :exclude-members: model_config, model_post_init
   :member-order: bysource

.. autoclass:: funpaybotengine.types.requests.runner.ChatCounterRequestObject(*, runner_tag: str = ...)
   :members:
   :show-inheritance:
   :exclude-members: model_config, model_post_init
   :member-order: bysource

.. autoclass:: funpaybotengine.types.requests.runner.ChatBookmarksRequestObject(*, runner_tag: str = ..., data: list[tuple[int, int]] | Literal[False] = False)
   :members:
   :show-inheritance:
   :exclude-members: model_config, model_post_init
   :member-order: bysource

.. autoclass:: funpaybotengine.types.requests.runner.EventsRequestObject(*, runner_tag: str = '')
   :members:
   :show-inheritance:
   :exclude-members: model_config, model_post_init
   :member-order: bysource

.. autoclass:: funpaybotengine.types.requests.runner.CPURequestObject(*, id: int, runner_tag: str = ...)
   :members:
   :show-inheritance:
   :exclude-members: model_config, model_post_init
   :member-order: bysource

.. autoclass:: funpaybotengine.types.requests.runner.NodeRequestObject(*, chat_id: int | str, runner_tag: str = ..., data: RequestNodeInfo | Literal[False] = False)
   :members:
   :show-inheritance:
   :exclude-members: model_config, model_post_init
   :member-order: bysource

.. autoclass:: funpaybotengine.types.requests.runner.RequestNodeInfo
   :members:
   :show-inheritance:
   :exclude-members: model_config, model_post_init
   :member-order: bysource

.. autoclass:: funpaybotengine.types.requests.runner.Action
   :members:
   :show-inheritance:
   :exclude-members: model_config, model_post_init
   :member-order: bysource

.. autoclass:: funpaybotengine.types.requests.runner.SendMessageAction
   :members:
   :show-inheritance:
   :exclude-members: model_config, model_post_init
   :member-order: bysource

.. autoclass:: funpaybotengine.types.requests.runner.SendingMessageData
   :members:
   :show-inheritance:
   :exclude-members: model_config, model_post_init
   :member-order: bysource

Исходный код
------------

.. pysource:: funpaybotengine.types.requests.runner.RequestableObject

.. pysource:: funpaybotengine.types.requests.runner.OrdersCountersRequestObject

.. pysource:: funpaybotengine.types.requests.runner.ChatCounterRequestObject

.. pysource:: funpaybotengine.types.requests.runner.ChatBookmarksRequestObject

.. pysource:: funpaybotengine.types.requests.runner.EventsRequestObject

.. pysource:: funpaybotengine.types.requests.runner.CPURequestObject

.. pysource:: funpaybotengine.types.requests.runner.NodeRequestObject

.. pysource:: funpaybotengine.types.requests.runner.RequestNodeInfo

.. pysource:: funpaybotengine.types.requests.runner.Action

.. pysource:: funpaybotengine.types.requests.runner.SendMessageAction

.. pysource:: funpaybotengine.types.requests.runner.SendingMessageData
