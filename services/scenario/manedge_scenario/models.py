from datetime import datetime, time

from beanie import Document, PydanticObjectId
from typing import List, Optional, Any, Union, Literal

from pydantic import BaseModel, Field, model_validator

MqttCommand = Literal["on", "off", "toggle", "set_level", "increase", "decrease", "stop", "reset", "calibrate"]

class TimeTrigger(Document):
    trigger_time: int = Field(
        ..., ge=0, le=1439, description="The exact time when this subcondition is met."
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
        ..., ge=0, le=1439, description="The start time of the first period."
    )
    end_time: int = Field(
        ..., ge=0, le=1439, description="The end time of the period."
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


class TimeTriggerInput(BaseModel):
    trigger_time: int = Field(..., ge=0, le=1439, description="Minutes since midnight")
    weekday_mask: int = Field(..., ge=0, le=127, description="Bitmask for weekdays (Sun=0b1, Mon=0b10, ..., Sat=0b1000000)")
    repeat_until: Optional[datetime] = None


class TimePeriodInput(BaseModel):
    start_time: int = Field(..., ge=0, le=1439, description="Minutes since midnight")
    end_time: int = Field(..., ge=0, le=1439, description="Minutes since midnight")

    weekday_mask: int = Field(..., ge=0, le=127, description="Bitmask for weekdays (Sun=0b1, Mon=0b10, ..., Sat=0b1000000)")
    repeat_until: Optional[datetime] = None

    @model_validator(mode="after")
    def check_time_order(self) -> "TimePeriodInput":
        if self.end_time <= self.start_time:
            raise ValueError("end_time must be later than start_time")
        return self


class DeviceStateConditionInput(BaseModel):
    """A model for receiving device state condition data via the API."""
    device_id: str
    state_key: str
    expected_value: Any


class DeviceActionInput(BaseModel):
    """A model for receiving device state condition data via the API."""
    device_id: str
    state_key: MqttCommand
    expected_value: Any


class ScenarioInput(BaseModel):
    """A model for receiving complete scenario data via the API."""
    name: str
    trigger: Union[TimeTriggerInput, TimePeriodInput] = Field(
        ...,
        description="The scenario's trigger, which can be a TimeTrigger or a TimePeriod."
    )
    conditions: list[DeviceStateConditionInput]
    actions: list[DeviceActionInput]

    @property
    def trigger_type(self
                     ) -> Literal["TimeTrigger", "TimePeriod", "None"]:
        match self.trigger:
            case TimeTriggerInput():
                return "TimeTrigger"
            case TimePeriodInput():
                return "TimePeriod"
            case _:
                return "None"
                # raise RuntimeError(f"Unknown trigger type: {self.trigger}")
