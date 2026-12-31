from __future__ import annotations


__all__ = (
    'MessageTextFilter',
    'MessageSenderUsernameFilter',
    'MessageSenderIDFilter',
    'MessageHasImageFilter',
    'MessageTypeFilter',
)


from typing import TYPE_CHECKING, Any

from funpaybotengine.types.enums import MessageType
from funpaybotengine.dispatching.events.builtin_events import NewMessage

from .base import Filter


if TYPE_CHECKING:
    from funpaybotengine.dispatching.events.base import Event


class BaseMessageFilter(Filter):
    """
    Base class for message filters.

    Passes :class:`~funpaybotengine.dispatching.events.NewMessage` and all its subclasses.
    Subclasses must call ``super().__call__(event)`` before they use the message.
    """

    async def __call__(self, event: Event[Any]) -> bool:
        return isinstance(event, NewMessage)


class MessageTextFilter(BaseMessageFilter):
    """
    Passes messages with exactly the given text.

    Events without a message do not pass.

    :param message_text: Message text. Case and whitespaces matter.
    """

    def __init__(self, message_text: str, /):
        super().__init__()
        self.message_text = message_text

    async def __call__(self, event: Event[Any]) -> bool:
        return await super().__call__(event) and self.message_text == event.object.text


class MessageSenderUsernameFilter(BaseMessageFilter):
    """
    Passes messages from the user with the given username.

    Events without a message do not pass.

    :param message_sender_username: Sender username. Case matters.
    """

    def __init__(self, message_sender_username: str, /):
        super().__init__()
        self.message_sender_username = message_sender_username

    async def __call__(self, event: Event[Any]) -> bool:
        return (
            await super().__call__(event)
            and self.message_sender_username == event.object.sender_username
        )


class MessageSenderIDFilter(BaseMessageFilter):
    """
    Passes messages from the user with the given ID.

    Events without a message do not pass.

    :param sender_id: Sender ID.
    """

    def __init__(self, sender_id: int, /):
        super().__init__()
        self.sender_id = sender_id

    async def __call__(self, event: Event[Any]) -> bool:
        return await super().__call__(event) and self.sender_id == event.object.sender_id


class MessageHasImageFilter(BaseMessageFilter):
    """
    Passes messages with an image or, if ``has_image`` is ``False``, without one.

    Events without a message do not pass.

    :param has_image: Whether the message must have an image. Defaults to ``True``.
    """

    def __init__(self, has_image: bool = True, /):
        super().__init__()
        self.has_image = has_image

    async def __call__(self, event: Event[Any]) -> bool:
        return await super().__call__(event) and bool(event.object.image_url) is self.has_image


class _MessageTypeFilter(BaseMessageFilter):
    def __init__(self, message_type: MessageType | str, /):
        super().__init__()
        self.message_type = (
            getattr(MessageType, message_type) if isinstance(message_type, str) else message_type
        )

    async def __call__(self, event: Event[Any]) -> bool:
        if not await super().__call__(event):
            return False

        message_type = event.object.meta.type
        # funpayparsers marks system messages that it does not recognize as NON_SYSTEM.
        if message_type is MessageType.NON_SYSTEM and event.object.sender_id == 0:
            message_type = MessageType.UNKNOWN_SYSTEM
        return message_type is self.message_type


class MessageTypeFilter(_MessageTypeFilter):
    """
    Passes messages of the given type.

    Events without a message do not pass. A system message that is not recognized has the type
    ``UNKNOWN_SYSTEM``.

    Every type has a ready-made filter, for example ``MessageTypeFilter.NEW_ORDER``.

    :param message_type: :class:`~funpaybotengine.types.enums.MessageType` or its name.
    """

    NON_SYSTEM = _MessageTypeFilter(MessageType.NON_SYSTEM)
    UNKNOWN_SYSTEM = _MessageTypeFilter(MessageType.UNKNOWN_SYSTEM)
    NEW_ORDER = _MessageTypeFilter(MessageType.NEW_ORDER)
    ORDER_CLOSED = _MessageTypeFilter(MessageType.ORDER_CLOSED)
    ORDER_CLOSED_BY_ADMIN = _MessageTypeFilter(MessageType.ORDER_CLOSED_BY_ADMIN)
    ORDER_REOPENED = _MessageTypeFilter(MessageType.ORDER_REOPENED)
    ORDER_REFUNDED = _MessageTypeFilter(MessageType.ORDER_REFUNDED)
    ORDER_PARTIALLY_REFUNDED = _MessageTypeFilter(MessageType.ORDER_PARTIALLY_REFUNDED)
    NEW_FEEDBACK = _MessageTypeFilter(MessageType.NEW_FEEDBACK)
    FEEDBACK_CHANGED = _MessageTypeFilter(MessageType.FEEDBACK_CHANGED)
    FEEDBACK_DELETED = _MessageTypeFilter(MessageType.FEEDBACK_DELETED)
    NEW_FEEDBACK_REPLY = _MessageTypeFilter(MessageType.NEW_FEEDBACK_REPLY)
    FEEDBACK_REPLY_CHANGED = _MessageTypeFilter(MessageType.FEEDBACK_REPLY_CHANGED)
    FEEDBACK_REPLY_DELETED = _MessageTypeFilter(MessageType.FEEDBACK_REPLY_DELETED)
