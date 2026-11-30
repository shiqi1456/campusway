"""Validated HTTP input contracts. Unknown fields are rejected."""
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


class InputModel(BaseModel):
    model_config = ConfigDict(extra='forbid', populate_by_name=True, allow_inf_nan=False)


class RoutingPreferences(InputModel):
    avoid_stairs: bool = Field(default=False, alias='avoidStairs')
    prefer_elevators: bool = Field(default=False, alias='preferElevators')
    at_minute: int = Field(default=720, alias='atMinute', ge=0, le=1439)


class RouteRequest(InputModel):
    request_id: UUID = Field(alias='requestId')
    session_id: UUID | None = Field(default=None, alias='sessionId')
    expected_revision: int | None = Field(default=None, alias='expectedRevision', ge=0)
    origin: str = Field(min_length=1, max_length=100)
    destination: str = Field(min_length=1, max_length=100)
    description: str = Field(default='Navigation query', max_length=160)
    preferences: RoutingPreferences | None = None


class EdgeUpdate(InputModel):
    edge_id: str = Field(alias='edgeId', min_length=1, max_length=100)
    closed: bool | None = None
    delay_s: float | None = Field(default=None, alias='delayS', ge=0, le=86400)
    opening_hours: list[tuple[int, int]] | None = Field(default=None, alias='openingHours', max_length=8)

    @model_validator(mode='after')
    def needs_change(self):
        if self.closed is None and self.delay_s is None and self.opening_hours is None:
            raise ValueError('An edge update needs closed, delayS or openingHours.')
        if self.opening_hours is not None:
            for start, end in self.opening_hours:
                if not 0 <= start < end <= 1440:
                    raise ValueError('Opening intervals need 0 <= start < end <= 1440; split overnight intervals.')
        return self


class UpdateRequest(InputModel):
    request_id: UUID = Field(alias='requestId')
    session_id: UUID = Field(alias='sessionId')
    expected_revision: int = Field(alias='expectedRevision', ge=0)
    edge_updates: list[EdgeUpdate] = Field(default_factory=list, alias='edgeUpdates', max_length=1024)
    weather: Literal['clear', 'rain', 'snow'] | None = None
    outdoor_penalty: float | None = Field(default=None, alias='outdoorPenalty', ge=0, le=1000)
    reset: bool = False
    preferences: RoutingPreferences | None = None
    description: str = Field(default='Conditions updated', max_length=160)

    @model_validator(mode='after')
    def consistent_weather(self):
        if self.weather is not None and self.outdoor_penalty is not None:
            raise ValueError('Use weather or outdoorPenalty, not both.')
        ids = [edge.edge_id for edge in self.edge_updates]
        if len(ids) != len(set(ids)):
            raise ValueError('Duplicate edge IDs are not allowed.')
        return self


class TrialRequest(InputModel):
    request_id: UUID = Field(alias='requestId')
    seed: int = Field(default=7, ge=1, le=2147483647)
    size: int = Field(default=20, ge=2, le=40)
    updates: int = Field(default=40, ge=1, le=80)
