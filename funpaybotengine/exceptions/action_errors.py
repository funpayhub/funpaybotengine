from __future__ import annotations


__all__ = ['ActionError', 'RefundError', 'InvalidOfferFieldsError', 'RunnerActionError']


from typing import TYPE_CHECKING

from .base import FunPayBotEngineError


if TYPE_CHECKING:
    from funpaybotengine.types import RunnerResponse


class ActionError(FunPayBotEngineError):
    """Base class for errors of actions that FunPay did not perform."""


class RefundError(ActionError):
    """
    Order was not refunded.

    :param order_id: Order ID.
    :param message: Error text.
    """

    def __init__(self, order_id: str, message: str):
        super().__init__()
        self.order_id = order_id
        self.message = message

    def __str__(self) -> str:
        return self.message


class InvalidOfferFieldsError(ActionError):
    """
    FunPay did not accept the fields of an offer.

    :param message: Error text.
    :param fields: Error texts by field name, if any. Defaults to ``None``.
    """

    def __init__(self, message: str, fields: dict[str, str] | None = None):
        self.message = message
        self.fields = fields

    def __str__(self) -> str:
        return self.message


class RunnerActionError(ActionError):
    """
    Action of a runner request failed.

    :param runner_response: :class:`~funpaybotengine.types.updates.RunnerResponse` object with the
        error.
    """

    def __init__(self, runner_response: RunnerResponse):
        self.runner_response = runner_response

    def __str__(self) -> str:
        response = self.runner_response.response

        if not response or not response.error:
            return 'Unknown error'

        return response.error
