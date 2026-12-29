from __future__ import annotations


__all__ = ('FunPayObject', 'FunPayMutableObject')

import json
from typing import Any

from pydantic import Field, BaseModel, ConfigDict, PrivateAttr, model_validator

from funpaybotengine.base import BindableObject


class FunPayObject(BindableObject, BaseModel):
    """Base class for all objects received from FunPay."""

    model_config = ConfigDict(
        validate_assignment=True,
        arbitrary_types_allowed=True,
        populate_by_name=True,
        validate_default=True,
        from_attributes=True,
    )

    raw_source: str = Field(default='')
    """Raw source of the object, an HTML or JSON string."""

    _cache_: dict[str, Any] = PrivateAttr(default_factory=dict)

    @model_validator(mode='before')
    @classmethod
    def _add_raw_source(cls, data: Any) -> Any:
        if isinstance(data, dict) and 'raw_source' not in data:
            try:
                data['raw_source'] = json.dumps(data)
            except Exception:
                data['raw_source'] = ''
        return data


class FunPayMutableObject(FunPayObject, BaseModel):
    """
    Base class for FunPay objects that are meant to be changed, such as
    :class:`~funpaybotengine.types.offers.OfferFields`.
    """

    model_config = ConfigDict(
        frozen=False,
        validate_assignment=True,
        arbitrary_types_allowed=True,
        populate_by_name=True,
    )
