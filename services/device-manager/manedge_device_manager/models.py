from typing import Optional

from pydantic import BaseModel


class PublishedHeartBeat(BaseModel):
    ip_address: str

class PublishedEnergy(BaseModel):
    current_ma: Optional[int] = None
    voltage_mv: Optional[int] = None
    power_w: Optional[float] = None
    energy_kwh: float
    timestamp: Optional[int] = None


class PublishedStatus(BaseModel):
    relay_state: Optional[bool] = None
    auto_off_enabled: Optional[bool] = None
    state: Optional[str] = None
    auto_off_remaining_ms: Optional[int] = None
    power: Optional[float] = None
    voltage: Optional[int] = None
    current: Optional[int] = None
    free_heap: Optional[int] = None
    energy: Optional[int] = None
    uptime: Optional[int] = None
    timestamp: Optional[int] = None
    button_press_count: Optional[int] = None
