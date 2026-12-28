from __future__ import annotations


__all__ = ['FunPayMethod', 'FunPayJsonMethod']

import json
import inspect
from typing import TYPE_CHECKING, Any, Type, Union, Generic, TypeVar, ClassVar
from abc import ABC
from http import HTTPStatus
from email.utils import parsedate_to_datetime
from collections.abc import Callable, Sequence, Awaitable

from pydantic import BaseModel, ConfigDict
from funpayparsers.parsers.base import ParsingOptions, FunPayObjectParser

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

    A subclass describes one request and the object that the request returns.
    It must define ``path`` and ``method``. It must also define ``model_to_build``
    or override ``transform_result``.

    ``path``, ``headers``, ``data`` and ``context`` accept a value or a function.
    The function can be sync or async. It takes the method object and the bot,
    and returns the value.
    """

    model_config = ConfigDict(validate_assignment=True, arbitrary_types_allowed=True)

    path: ClassVar[CallableField[str]]
    """URL of the method.

    Can be a path relative to ``https://funpay.com`` or an absolute URL.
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
    """Parser class (not an instance) for the raw response.

    If ``None``, the raw response is not parsed.

    Defaults to ``None``.
    """

    context: ClassVar[CallableField[dict[str, Any]]] = lambda *args: {}
    """Additional validation context for the result object.

    Defaults to an empty dict.
    """

    parser_options: ParsingOptions | None = None
    """Options for the parser from ``parser_cls``.

    If ``None``, the parser uses its default options.

    Defaults to ``None``.
    """

    locale: Language | None = None
    """Locale of the request.

    It overrides the locale of the bot. It has no effect if ``ignore_locale``
    is ``True`` or if the method URL is absolute.

    Defaults to ``None``.
    """

    timeout: int | float = 10.0
    """Total request timeout in seconds.

    Defaults to ``10.0``.
    """

    send_data_as_json: ClassVar[bool] = False
    """Whether to send ``data`` as a JSON body instead of a form.

    Affects POST requests only. A JSON body does not include the CSRF token of the bot.

    Defaults to ``False``.
    """

    model_to_build: ClassVar[Type[BaseModel] | None] = None
    """Model class of the result object.

    If ``None``, the subclass must override ``transform_result``.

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

        :return: ``parser_options``, or the default options of ``parser_cls``.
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
        Parse the raw response with ``parser_cls``.

        Override this method to parse the response in a different way.

        :param response: Raw response object.
        :return: Parser result, or the response text if ``parser_cls`` is ``None``.
        """
        if self.parser_cls is None:
            return response.raw_response

        return self.parser_cls(response.raw_response, options=self.get_parser_options()).parse()

    async def transform_result(self, parsing_result: Any, response: RawResponse[Any]) -> MethodR:
        """
        Convert the result of ``parse_result`` to the final result object.

        Override this method if the result is not a ``model_to_build`` object.

        :param parsing_result: Result of ``parse_result``.
        :param response: Raw response object.
        :return: ``model_to_build`` object.
        :raises NotImplementedError: If ``model_to_build`` is not a pydantic model class.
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

        :param response: Raw response object.
        :return: Result of ``transform_result``.
        """
        parsing_result = await self.parse_result(response)
        return await self.transform_result(parsing_result, response)

    async def get_full_context(
        self,
        response: RawResponse[Any],
        context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """
        Get the full validation context for the result object.

        It includes the method context, the response timestamp and the bot.

        :param response: Raw response object.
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

        :param bot: Bot that executes the method.
        :return: Value of ``path``, without the locale and the domain added.
        """
        return await self._resolve_callable_field_value(type(self).path, bot)

    async def get_headers(self, bot: Bot) -> dict[str, str]:
        """
        Get the additional request headers.

        :param bot: Bot that executes the method.
        :return: Value of ``headers``.
        """
        return await self._resolve_callable_field_value(type(self).headers, bot)

    async def get_data(self, bot: Bot) -> dict[str, Any]:
        """
        Get the request data.

        :param bot: Bot that executes the method.
        :return: Value of ``data``.
        """
        return await self._resolve_callable_field_value(type(self).data, bot)

    async def get_context(self, bot: Bot) -> dict[str, Any]:
        """
        Get the additional validation context.

        :param bot: Bot that executes the method.
        :return: Value of ``context``.
        """
        return await self._resolve_callable_field_value(type(self).context, bot)

    async def execute(self, as_: Bot) -> Response[MethodR]:
        """
        Execute the method as the given bot.

        :param as_: Bot that executes the method.
        :return: Response with the result object in ``response_obj``.
        """
        return await as_.make_request(self)


class FunPayJsonMethod(FunPayMethod[MethodR], Generic[MethodR], ABC):
    """
    Base class for FunPay API methods that return JSON.

    It does not use ``parser_cls`` and ``parser_options``.
    """

    async def parse_result(self, response: RawResponse[Any]) -> Any:
        """
        Decode the JSON response.

        :param response: Raw response object.
        :return: Decoded JSON.
        :raises json.JSONDecodeError: If the response is not valid JSON.
        """
        return json.loads(response.raw_response)
