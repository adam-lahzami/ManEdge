from datetime import datetime
from enum import StrEnum

from beanie import Document, Indexed, PydanticObjectId
from pydantic import BaseModel, Field, HttpUrl, StringConstraints, model_validator
from typing import Optional, Annotated


class FirmwareInfo(BaseModel):
    file_name: str
    signature: str
    is_breaking: bool
    version: str


class DeviceTypeFirmwareInfo(BaseModel):
    current_firmware: FirmwareInfo
    latest_firmware: FirmwareInfo


class MqttCredentials(BaseModel):
    broker: str


class Credentials(BaseModel):
    mqtt: MqttCredentials
    api_key: str


class Configuration(BaseModel):
    polling_interval: int
    heartbeat_timeout: int


class Certificates(BaseModel):
    ca_cert: str
    client_cert: str


class DeviceStatus(StrEnum):
    registered = "registered"
    self_registered = "self_registered"
    blocked = "blocked"


class Device(Document):
    id: Optional[PydanticObjectId] = Field(
        default=None, description="MongoDB document ObjectID"
    )
    device_id: Indexed(str, unique=True)
    serial_number: str
    mac_address: Indexed(str, unique=True)
    device_type: str
    local_ip: Optional[str] = None
    owner_id: Optional[PydanticObjectId] = None
    latest_firmware: Optional[FirmwareInfo] = None
    current_firmware: Optional[FirmwareInfo] = None
    credentials: Optional[Credentials] = None
    configuration: Optional[Configuration] = None
    status: DeviceStatus = DeviceStatus.registered

    # class Config:
    #     extra = "allow"

    class Settings:
        name = "devices"


class DeviceSelfRegistrationInfo(BaseModel):
    firmware_presigned_url_get: str
    firmware_presigned_url_head: str
    device: Device


class AdminDeviceRegisterRequest(BaseModel):
    serial_number: str
    mac_address: str
    device_type: str


class DeviceRegisterRequest(BaseModel):
    mac_address: str
    expiry_seconds: int = 60 * 30  # 30 min


class SuccessfulRegistrationRequest(BaseModel):
    firmware: FirmwareInfo
    mac_address: str


class FirmwareUpdateRequest(BaseModel):
    device_type: str

    file_name: str
    signature: str = ""
    is_breaking: bool = False
    version: str


class DeviceUpdate(BaseModel):
    serial_number: Optional[str] = None
    mac_address: Optional[str] = None
    local_ip: Optional[str] = None
    configuration: Optional[Configuration] = None
    color: Optional[
        Annotated[
            str,
            StringConstraints(
                pattern=r"^#(?:[0-9a-fA-F]{3}){1,2}$"
            )
        ]
    ] = None

    updated_at: datetime = Field(default_factory=datetime.utcnow)

    @model_validator(mode="before")
    def ignore_user_updated_at(cls, values):
        values.pop("updated_at", None)
        return values
