from datetime import datetime, time

from beanie import Document, PydanticObjectId
from typing import List, Optional, Any, Union, Literal

from pydantic import BaseModel, Field, model_validator


class TimeTrigger(Document):
    trigger_time: int = Field(
        ..., description="The exact time when this subcondition is met."
    )
    weekday_mask: int = Field(
        ..., ge=0, le=127,
        description="Bitmask for weekdays (Sun=0b1, Mon=0b10, ..., Sat=0b1000000)"
    )
    repeat_until: Optional[datetime] = Field(
        None, description="The maximum date until the trigger repeats. If None, it repeats indefinitely."
    )
    scenario_id: PydanticObjectId = Field(...)

    class Settings:
        name = "time_triggers"


class TimePeriod(Document):
    start_time: int = Field(
        ..., description="The start time of the first period."
    )
    end_time: int = Field(
        ..., description="The end time of the period."
    )
    weekday_mask: int = Field(
        ..., ge=0, le=127,
        description="Bitmask for weekdays (Sun=0b1, Mon=0b10, ..., Sat=0b1000000)"
    )
    repeat_until: Optional[datetime] = Field(None)
    scenario_id: PydanticObjectId = Field(...)

    class Settings:
        name = "time_periods"

class DeviceStateCondition(Document):
    device_id: str = Field(
        ...,
        description="The unique identifier for the device (e.g., 'thermostat-01')."
    )
    state_key: str = Field(
        ...,
        description="The specific state key to check (e.g., 'is_on', 'temperature')."
    )
    expected_value: Any = Field(
        ...,
        description="The value the state should match (e.g., true, 25.5, 'open')."
    )
    scenario_id: PydanticObjectId = Field(
        ...,
        description="The ID of the parent scenario document."
    )

    class Settings:
        name = "device_state_conditions"


class DeviceAction(Document):
    device_id: str = Field(...,)
    state_key: str = Field(...,)
    expected_value: Any = Field(...,)
    scenario_id: PydanticObjectId = Field(...,)

    class Settings:
        name = "device_state_actions"


class Scenario(Document):
    name: str = Field(...,
                      description="The name of the scenario (e.g., 'Morning Routine')."
                      )
    trigger_type: str = Field(...,
                              description="The type of trigger for the scenario: 'TimeTrigger' or 'TimePeriod'."
                              )
    trigger_id: Optional[PydanticObjectId] = Field(...,
                                                   description="The ID of the main trigger document for this scenario."
                                                   )
    owner_id: PydanticObjectId = Field(...,
                                       description="The ID of the owner."
                                       )
    conditions: List[PydanticObjectId] = Field(...,
                                               description="A list of IDs of the device state condition documents for this scenario."
                                               )
    actions: List[PydanticObjectId] = Field(..., )

    class Settings:
        name = "scenarios"
