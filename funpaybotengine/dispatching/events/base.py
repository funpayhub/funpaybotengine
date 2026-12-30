from __future__ import annotations


__all__ = (
    'Event',
    'RunnerEvent',
    'BotEngineEvent',
    'ExceptionEvent',
    'BotUnauthenticatedEvent',
    'BotAuthenticatedEvent',
)

from typing import Any, Generic, TypeVar
from types import MappingProxyType

from pydantic import Field, PrivateAttr
from eventry.asyncio import (
    Event as EventryEvent,
    DispatchingContext,
)

from funpaybotengine.base import BindableObject
from funpaybotengine.exceptions import UnauthenticatedError


EventObject = TypeVar('EventObject')


# Not inheriting from ExtendedEvent, cz __iter__ conflict is pydantic BaseModel.
class Event(EventryEvent, BindableObject, Generic[EventObject], event_name='event'):
    """Base class for all events."""

    model_config = {
        'arbitrary_types_allowed': True,
    }
    object: EventObject = Field(frozen=True)
    """Object of the event. Its type depends on the event."""

    _data: dict[Any, Any] = PrivateAttr(default_factory=dict)
    _flags: set[Any] = PrivateAttr(default_factory=set)

    def context_injection(self) -> dict[str, Any]:
        """Return the data that handlers, filters and middlewares can take by argument name."""
        return {'object': self.object}

    def __hash__(self) -> int:
        return id(self)

    def __setitem__(self, key: Any, value: Any) -> None:
        self._data[key] = value

    def __getitem__(self, key: Any) -> Any:
        return self._data[key]

    def __contains__(self, key: Any) -> bool:
        return key in self._data

    def set_flag(self, flag: Any) -> None:
        """Add a flag to the event."""
        self._flags.add(flag)

    def set_flags(self, *flags: Any) -> None:
        """Add flags to the event."""
        self._flags.update(flags)

    def unset_flag(self, flag: Any) -> None:
        """Remove a flag from the event, if it is set."""
        if flag in self._flags:
            self._flags.remove(flag)

    def unset_flags(self, *flags: Any) -> None:
        """Remove flags from the event, if they are set."""
        self._flags.difference_update(flags)

    def has_flag(self, flag: Any) -> bool:
        """Whether the event has a flag."""
        return flag in self._flags

    @property
    def flags(self) -> frozenset[Any]:
        """Flags of the event."""
        return frozenset(self._flags)

    @property
    def data(self) -> MappingProxyType[Any, Any]:
        """Read-only view of the data stored in the event with ``event[key] = value``."""
        return MappingProxyType(self._data)


class RunnerEvent(Event[EventObject], event_name='runner'):
    """Base class for events created from FunPay updates."""

    tag: str | None
    """Runner tag of the update, if any."""

    def context_injection(self) -> dict[str, Any]:
        return super().context_injection() | {'tag': self.tag}


class BotEngineEvent(Event[EventObject], event_name='funpaybotengine'):
    """Base class for events created by funpaybotengine itself."""


class ExceptionEvent(BotEngineEvent[Exception], event_name='error'):
    """
    Occurs when an exception is raised while another event is being handled.

    :attr:`Router.on_error <funpaybotengine.Router.on_error>` listens to this event.
    """

    context: DispatchingContext
    """Context in which the exception was raised."""

    @property
    def exception(self) -> Exception:
        """Raised exception."""
        return self.object

    def context_injection(self) -> dict[str, Any]:
        return super().context_injection() | {
            'exception': self.object,
            'event_context': self.context,
        }


class BotUnauthenticatedEvent(BotEngineEvent[UnauthenticatedError], event_name='unauthorized'):
    """
    Occurs when the golden key is invalid or expired.

    It occurs once, and not again until
    :class:`~funpaybotengine.dispatching.events.BotAuthenticatedEvent`.

    :attr:`Router.on_unauthenticated <funpaybotengine.Router.on_unauthenticated>` listens to this
    event.
    """

    @property
    def exception(self) -> UnauthenticatedError:
        """Exception raised when getting updates."""
        return self.object

    def context_injection(self) -> dict[str, Any]:
        return super().context_injection() | {'exception': self.object}


class BotAuthenticatedEvent(BotEngineEvent[None], event_name='authorized'):
    """
    Occurs once when the golden key works again after
    :class:`~funpaybotengine.dispatching.events.BotUnauthenticatedEvent`.

    :attr:`Router.on_authenticated <funpaybotengine.Router.on_authenticated>` listens to this
    event.
    """
