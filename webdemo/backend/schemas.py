from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

DatasetId = Literal["beauty", "sports"]
Identifier = Annotated[str, Field(min_length=1, max_length=128)]


class InputModel(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class CreateSession(InputModel):
    dataset: DatasetId
    user_id: Annotated[str, Field(min_length=1, max_length=64)] | None = None


class CompareRequest(InputModel):
    session_id: Identifier
    k: Literal[5, 10, 20] = 10
    alpha_mode: Literal["auto", "manual"] = "auto"
    alpha: Annotated[float, Field(ge=0, le=1)] | None = None
    candidate_count: Annotated[int, Field(ge=20, le=500, strict=True)] = 200

    @model_validator(mode="after")
    def validate_options(self):
        if self.alpha_mode == "manual" and self.alpha is None:
            raise ValueError("Alpha is required in manual mode")
        if self.candidate_count < self.k:
            raise ValueError("candidate_count must be at least k")
        return self


class ClickEvent(InputModel):
    event_id: Identifier
    session_id: Identifier
    request_id: Identifier
    method: Literal["icsrec", "srs", "search"]
    item_id: Annotated[int, Field(ge=1, strict=True)]
    type: Literal["click"] = "click"


class ProductSearch(InputModel):
    session_id: Identifier
    query: Annotated[str, Field(max_length=200)] = ''
    cursor: Annotated[int, Field(ge=0, le=100000, strict=True)] = 0
    limit: Annotated[int, Field(ge=1, le=50, strict=True)] = 6
    record_history: bool = True
