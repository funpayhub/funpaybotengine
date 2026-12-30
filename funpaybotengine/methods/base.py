from __future__ import annotations


__all__ = ['FunPayMethod', 'FunPayJsonMethod']

import json
import inspect
from typing import TYPE_CHECKING, Any, Type, Union, Generic, TypeVar, ClassVar
from abc import ABC
from http import HTTPStatus
from email.utils import parsedate_to_datetime
from collections.abc import Callable, Sequence, Awaitable

from pydantic import BaseModel, ConfigDict, ValidationError
from funpayparsers.exceptions import ParsingError
from funpayparsers.parsers.base import ParsingOptions, FunPayObjectParser

from funpaybotengine.exceptions import InvalidResponseError
from funpaybotengine.types.enums import Language
from funpaybotengine.client.session.http_methods import HTTPMethod


if TYPE_CHECKING:
    from funpaybotengine.client.bot import Bot
    from funpaybotengine.client.session.base import Response, RawResponse


R = TypeVar('R')
MethodR = TypeVar('MethodR', bound=Any)
CallableField = Union[Callable[[Any, 'Bot'], Awaitable[R] | R], R]


_MISSING = object()


class FunPayMethod(BaseModel, Generic[MethodR], ABC):
    """
    Base class for all FunPay API methods.

    Subclasses must describe API requests and the objects that these requests return. They
    must define :attr:`~funpaybotengine.methods.FunPayMethod.path` and
    :attr:`~funpaybotengine.methods.FunPayMethod.method`. They must also override
    :attr:`~funpaybotengine.methods.FunPayMethod.model_to_build` or
    :meth:`~funpaybotengine.methods.FunPayMethod.transform_result`.

    :attr:`~funpaybotengine.methods.FunPayMethod.path`,
    :attr:`~funpaybotengine.methods.FunPayMethod.headers`,
    :attr:`~funpaybotengine.methods.FunPayMethod.data` and
    :attr:`~funpaybotengine.methods.FunPayMethod.context` may be a value or a function. The
    function may be sync or async. It must accept the method object and a
    :class:`~funpaybotengine.client.bot.Bot` object, and must return the value.
    """

    model_config = ConfigDict(validate_assignment=True, arbitrary_types_allowed=True)

    path: ClassVar[CallableField[str]]
    """URL of the method.

    It may be a path relative to ``https://funpay.com`` or an absolute URL.
    """

    method: ClassVar[HTTPMethod]
    """HTTP method of the request."""

    headers: ClassVar[CallableField[dict[str, str]]] = lambda *args: {}
    """Additional request headers.

    They override the default headers of the session.

    Defaults to an empty dict.
    """

    data: ClassVar[CallableField[dict[str, Any]]] = lambda *args: {}
    """Request data.

    A GET request sends it as query parameters. A POST request sends it as the body.

    Defaults to an empty dict.
    """

    expected_status_codes: ClassVar[Sequence[int | HTTPStatus]] = (HTTPStatus.OK,)
    """Status codes of a successful response.

    Any other status code raises an exception.

    Defaults to ``(HTTPStatus.OK,)``.
    """

    allow_anonymous: ClassVar[bool] = False
    """Whether an anonymous bot can execute this method.

    Defaults to ``False``.
    """

    allow_uninitialized: ClassVar[bool] = False
    """Whether an uninitialized bot can execute this method.

    Defaults to ``False``.
    """

    ignore_locale: ClassVar[bool] = False
    """Whether to ignore the locale of the method and the bot.

    If ``True``, the URL does not get a language path, such as ``/en/`` or ``/uk/``.

    Defaults to ``False``.
    """

    parser_cls: ClassVar[type[FunPayObjectParser] | None] = None  # type: ignore[type-arg]
    # unsupported by pydantic
    """Parser class for the raw response.

    It must be a class, not an instance.

    If ``None``, the raw response is not parsed.

    Defaults to ``None``.
    """

    context: ClassVar[CallableField[dict[str, Any]]] = lambda *args: {}
    """Additional validation context for the result object.

    Defaults to an empty dict.
    """

    parser_options: ParsingOptions | None = None
    """Options for the parser from :attr:`~funpaybotengine.methods.FunPayMethod.parser_cls`.

    If ``None``, the parser uses its default options.

    Defaults to ``None``.
    """

    locale: Language | None = None
    """Locale of the request.

    It overrides the locale of the bot. It has no effect if
    :attr:`~funpaybotengine.methods.FunPayMethod.ignore_locale` is ``True`` or if the method
    URL is absolute.

    Defaults to ``None``.
    """

    timeout: int | float = 10.0
    """Total request timeout in seconds.

    Defaults to ``10.0``.
    """

    send_data_as_json: ClassVar[bool] = False
    """Whether to send :attr:`~funpaybotengine.methods.FunPayMethod.data` as a JSON body
    instead of a form.

    Affects POST requests only. A JSON body does not include the CSRF token of the bot.

    Defaults to ``False``.
    """

    model_to_build: ClassVar[Type[BaseModel] | None] = None
    """Model class of the result object.

    If ``None``, subclasses must override
    :meth:`~funpaybotengine.methods.FunPayMethod.transform_result`.

    Defaults to ``None``.
    """

    @classmethod
    def __pydantic_init_subclass__(cls, **kwargs: Any) -> None:
        for i in cls.__class_vars__:
            val = getattr(cls, i, None)
            if inspect.isfunction(val):
                setattr(cls, i, staticmethod(val))

    def get_parser_options(self) -> ParsingOptions | None:
        """
        Get the options for the parser.

        :return: :attr:`~funpaybotengine.methods.FunPayMethod.parser_options`, or the
            default options of :attr:`~funpaybotengine.methods.FunPayMethod.parser_cls`.
            ``None`` if both are not set.
        """
        if self.parser_options is not None:
            return self.parser_options
        if self.parser_cls:
            return self.parser_cls.get_options_cls()()  # type: ignore[no-any-return]
            # not any
        return None

    async def parse_result(self, response: RawResponse[Any]) -> Any:
        """
        Parse the raw response with
        :attr:`~funpaybotengine.methods.FunPayMethod.parser_cls`.

        Subclasses may override this method to parse the response in a different way.

        :param response: :class:`~funpaybotengine.client.session.base.RawResponse` object.
        :return: Parser result, or the response text if
            :attr:`~funpaybotengine.methods.FunPayMethod.parser_cls` is ``None``.
        """
        if self.parser_cls is None:
            return response.raw_response

        return self.parser_cls(response.raw_response, options=self.get_parser_options()).parse()

    async def transform_result(self, parsing_result: Any, response: RawResponse[Any]) -> MethodR:
        """
        Convert the result of :meth:`~funpaybotengine.methods.FunPayMethod.parse_result` to
        the final result object.

        Subclasses must override this method if the result is not a
        :attr:`~funpaybotengine.methods.FunPayMethod.model_to_build` object.

        :param parsing_result: Result of
            :meth:`~funpaybotengine.methods.FunPayMethod.parse_result`.
        :param response: :class:`~funpaybotengine.client.session.base.RawResponse` object.
        :return: :attr:`~funpaybotengine.methods.FunPayMethod.model_to_build` object.
        :raises NotImplementedError: If
            :attr:`~funpaybotengine.methods.FunPayMethod.model_to_build` is not a subclass
            of :class:`~pydantic.BaseModel`.
        """
        if self.model_to_build is not None and issubclass(self.model_to_build, BaseModel):
            return self.model_to_build.model_validate(
                parsing_result,
                context=await self.get_full_context(response),
            )  # type: ignore[return-value]  # not any base model

        raise NotImplementedError(
            f"{self.__class__.__name__} must either define a BaseModel in 'model_to_build' "
            f"or override 'transform_result'. "
            f"Currently, 'model_to_build' is {self.model_to_build}, and "
            f"'transform_result' has not been overridden.",
        )

    async def to_obj(self, response: RawResponse[Any]) -> MethodR:
        """
        Convert the raw response to the final result object.

        :param response: :class:`~funpaybotengine.client.session.base.RawResponse` object.
        :return: Result of :meth:`~funpaybotengine.methods.FunPayMethod.transform_result`.
        :raises ~funpaybotengine.exceptions.session_errors.InvalidResponseError: If the
            response cannot be converted.
        """
        try:
            parsing_result = await self.parse_result(response)
            return await self.transform_result(parsing_result, response)
        except (json.JSONDecodeError, ParsingError, ValidationError) as e:
            raise InvalidResponseError(method=self, response=response) from e

    async def get_full_context(
        self,
        response: RawResponse[Any],
        context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """
        Get the full validation context for the result object.

        It includes the method context, the response timestamp
        and the :class:`~funpaybotengine.client.bot.Bot` object.

        :param response: :class:`~funpaybotengine.client.session.base.RawResponse` object.
        :param context: Extra values. They override the method context and the timestamp.
        :return: Merged context.
        """
        context = context or {}
        context_from_response: dict[str, Any] = {}
        self_context = await self.get_context(response.executed_as)

        if 'date' in response.headers:
            context_from_response['response_timestamp'] = parsedate_to_datetime(
                response.headers['date'],
            ).timestamp()

        return self_context | context_from_response | context | {'bot': response.executed_as}

    async def _resolve_callable_field_value(self, value: CallableField[R] | R, bot: Bot) -> R:
        if not callable(value):
            return value

        result = value(self, bot)
        return (await result) if inspect.iscoroutine(result) else result  # type: ignore[return-value]  # not any

    async def get_path(self, bot: Bot) -> str:
        """
        Get the path of the method.

        :param bot: :class:`~funpaybotengine.client.bot.Bot` that executes the method.
        :return: Value of :attr:`~funpaybotengine.methods.FunPayMethod.path`, without the
            locale and the domain added.
        """
        return await self._resolve_callable_field_value(type(self).path, bot)

    async def get_headers(self, bot: Bot) -> dict[str, str]:
        """
        Get the additional request headers.

        :param bot: :class:`~funpaybotengine.client.bot.Bot` that executes the method.
        :return: Value of :attr:`~funpaybotengine.methods.FunPayMethod.headers`.
        """
        return await self._resolve_callable_field_value(type(self).headers, bot)

    async def get_data(self, bot: Bot) -> dict[str, Any]:
        """
        Get the request data.

        :param bot: :class:`~funpaybotengine.client.bot.Bot` that executes the method.
        :return: Value of :attr:`~funpaybotengine.methods.FunPayMethod.data`.
        """
        return await self._resolve_callable_field_value(type(self).data, bot)

    async def get_context(self, bot: Bot) -> dict[str, Any]:
        """
        Get the additional validation context.

        :param bot: :class:`~funpaybotengine.client.bot.Bot` that executes the method.
        :return: Value of :attr:`~funpaybotengine.methods.FunPayMethod.context`.
        """
        return await self._resolve_callable_field_value(type(self).context, bot)

    async def execute(self, as_: Bot) -> Response[MethodR]:
        """
        Execute the method as the given bot.

        :param as_: :class:`~funpaybotengine.client.bot.Bot` that executes the method.
        :return: :class:`~funpaybotengine.client.session.base.Response` with the result
            object in :attr:`~funpaybotengine.client.session.base.Response.response_obj`.
        """
        return await as_.make_request(self)


class FunPayJsonMethod(FunPayMethod[MethodR], Generic[MethodR], ABC):
    """
    Base class for FunPay API methods that return JSON.

    It does not use :attr:`~funpaybotengine.methods.FunPayMethod.parser_cls` and
    :attr:`~funpaybotengine.methods.FunPayMethod.parser_options`.
    """

    async def parse_result(self, response: RawResponse[Any]) -> Any:
        """
        Decode the JSON response.

        :param response: :class:`~funpaybotengine.client.session.base.RawResponse` object.
        :return: Decoded JSON.
        :raises json.JSONDecodeError: If the response is not valid JSON.
        """
        return json.loads(response.raw_response)
