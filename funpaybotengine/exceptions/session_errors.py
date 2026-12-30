from __future__ import annotations


__all__ = (
    'FunPayRequestError',
    'NetworkError',
    'InvalidResponseError',
    'NewApiRequestError',
    'UnexpectedHTTPStatusError',
    'RateLimitExceededError',
    'ForbiddenError',
    'BadRequestError',
    'NotFoundError',
    'FunPayServerError',
)

from typing import TYPE_CHECKING, Any

from funpaybotengine.exceptions.base import FunPayBotEngineError


if TYPE_CHECKING:
    from funpaybotengine.methods.base import FunPayMethod
    from funpaybotengine.client.session.base import RawResponse


class FunPayRequestError(FunPayBotEngineError):
    """
    Base class for errors of requests that failed or returned an unexpected response.

    :param method: :class:`~funpaybotengine.methods.FunPayMethod` object that was executed.
    """

    def __init__(self, method: FunPayMethod[Any]) -> None:
        super().__init__(
            f'An unexpected error occurred while processing a request to {method.path!r}.',
            method,
        )
        self.method = method

    def __str__(self) -> str:
        return str(self.args[0])


class NetworkError(FunPayRequestError):
    """
    Request failed because of a connection error or a timeout.

    The original exception is in ``__cause__``.
    """

    def __str__(self) -> str:
        return f'Network error while requesting {self.method.path!r}: {self.__cause__!r}.'


class InvalidResponseError(FunPayRequestError):
    """
    Response cannot be converted to the result object.

    The original exception, if any, is in ``__cause__``.

    :param method: :class:`~funpaybotengine.methods.FunPayMethod` object that was executed.
    :param response: :class:`~funpaybotengine.client.session.base.RawResponse` object.
    """

    def __init__(self, method: FunPayMethod[Any], response: RawResponse[Any]) -> None:
        super().__init__(method=method)
        self.response = response

    def __str__(self) -> str:
        return f'Invalid response for {self.method.path!r}.'


class NewApiRequestError(InvalidResponseError):
    """
    Response of the new FunPay API is not successful or has no data.

    :param method: :class:`~funpaybotengine.methods.FunPayMethod` object that was executed.
    :param response: :class:`~funpaybotengine.client.session.base.RawResponse` object.
    :param status: Response status. ``None`` if the response does not have it.
    """

    def __init__(self, method: FunPayMethod[Any], response: RawResponse[Any], status: Any) -> None:
        super().__init__(method=method, response=response)
        self.status = status

    def __str__(self) -> str:
        return f'Unexpected response for {self.method.path!r} (status: {self.status!r}).'


class UnexpectedHTTPStatusError(FunPayRequestError):
    """
    Response has an unexpected status code.

    The expected ones are in
    :attr:`~funpaybotengine.methods.FunPayMethod.expected_status_codes` of the method.

    :param method: :class:`~funpaybotengine.methods.FunPayMethod` object that was executed.
    :param status: Status code of the response.
    """

    def __init__(self, method: FunPayMethod[Any], status: int):
        super().__init__(method=method)
        self.status = status
        self.expected_status_codes = method.expected_status_codes

    def __str__(self) -> str:
        return (
            f'Unexpected response status code {self.status} for {self.method.path!r} '
            f'(expected: {self.method.expected_status_codes!r})'
        )


class RateLimitExceededError(UnexpectedHTTPStatusError):
    """
    Too many requests were sent (status code 429).

    :param method: :class:`~funpaybotengine.methods.FunPayMethod` object that was executed.
    """

    def __init__(self, method: FunPayMethod[Any]):
        super().__init__(method=method, status=429)


class ForbiddenError(UnexpectedHTTPStatusError):
    """
    FunPay denied access (status code 403).

    :param method: :class:`~funpaybotengine.methods.FunPayMethod` object that was executed.
    """

    def __init__(self, method: FunPayMethod[Any]):
        super().__init__(method=method, status=403)


class BadRequestError(UnexpectedHTTPStatusError):
    """
    FunPay did not accept the request (status code 400).

    :param method: :class:`~funpaybotengine.methods.FunPayMethod` object that was executed.
    """

    def __init__(self, method: FunPayMethod[Any]):
        super().__init__(method=method, status=400)


class NotFoundError(UnexpectedHTTPStatusError):
    """
    Requested path or object does not exist (status code 404).

    :param method: :class:`~funpaybotengine.methods.FunPayMethod` object that was executed.
    """

    def __init__(self, method: FunPayMethod[Any]):
        super().__init__(method=method, status=404)


class FunPayServerError(UnexpectedHTTPStatusError):
    """
    Error on the side of FunPay (status code 500 or higher).

    :param method: :class:`~funpaybotengine.methods.FunPayMethod` object that was executed.
    :param status: Status code of the response. Defaults to ``500``.
    """

    def __init__(self, method: FunPayMethod[Any], status: int = 500):
        super().__init__(method=method, status=status)
