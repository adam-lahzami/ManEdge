from datetime import datetime
from enum import StrEnum
from http.client import HTTPException
from pathlib import Path

from beanie import Document, Link, PydanticObjectId, Indexed
from typing import List, Optional, Annotated, Literal

from bson import DBRef
from pydantic import BaseModel, EmailStr, Field, Extra, constr, StringConstraints, field_validator
from pydantic_extra_types.phone_numbers import PhoneNumber, PhoneNumberValidator

from manedge_user.config import settings
from manedge_user.utils.paths import safe_path


class Location(BaseModel):
    city: Optional[str] = None  # Menzah (municipality)
    state: Optional[str] = None  # Ariana (governorate)

    zip_code: Optional[str] = None
    street: Optional[str] = None
    country: str = "Tunisia"


class UserRole(StrEnum):
    admin = "admin"
    super_admin = "super_admin"
    device_user = "device_user"


class Gender(StrEnum):
    male = "male"
    female = "female"
    prefer_not_to_disclose = "no_disclosure"
    other = "other"


class DeviceStatus(StrEnum):
    registered = "registered"
    self_registered = "self_registered"
    blocked = "blocked"
    owned = "owned"

class Owner(Document):
    email: Indexed(EmailStr, unique=True)
    name: Optional[str] = None
    given_name: Optional[str] = None
    family_name: Optional[str] = None
    phone_number: Optional[PhoneNumber] = None  # TunisianPhone
    location: Location
    provider: str = "local"  # default for manually created accounts
    provider_id: Optional[str] = None
    role: UserRole = UserRole.admin
    device_count: int = 0
    gender: Optional[Gender] = None

    profile_picture_key: Optional[str] = None

    created_at: datetime = Field(default_factory=datetime.utcnow)

    class Settings:
        name = "users"



class Device(Document):
    device_id: Indexed(str, unique=True)
    serial_number: str
    mac_address: Indexed(str, unique=True)
    device_type: str
    local_ip: Optional[str] = None
    owner_id: Optional[PydanticObjectId] = None
    room: Optional["Link[Room]"] = None
    name: Optional[str] = None
    status: DeviceStatus = DeviceStatus.owned
    color: Optional[
        Annotated[
            str,
            StringConstraints(
                pattern=r"^#(?:[0-9a-fA-F]{3}){1,2}$"
            )
        ]
    ] = None

    class Config:
        extra = "allow"

    class Settings:
        name = "devices"

class Room(Document):
    name: str
    parent_space: "Link[Space]"
    devices: List[Link[Device]] = []
    owner_id: Optional[PydanticObjectId] = None

    icon_path: Optional[str] = None
    color: Optional[
        Annotated[
            str,
            StringConstraints(
                pattern=r"^#(?:[0-9a-fA-F]{3}){1,2}$"
            )
        ]
    ] = None

    _db = "device_container_db"

    async def get_device_ids(self) -> list[PydanticObjectId]:
        rooms: list[PydanticObjectId] = [s.ref.id for s in self.rooms]
        return rooms


class Space(Document):
    name: str
    rooms: list[Link[Room]] = []
    spaces: list["Link[Space]"] = []
    parent_space_id: Optional[PydanticObjectId] = None
    depth: int = 0
    owner_id: Optional[PydanticObjectId] = None

    icon_path: Optional[str] = None
    color: Optional[
        Annotated[
            str,
            StringConstraints(
                pattern=r"^#(?:[0-9a-fA-F]{3}){1,2}$"
            )
        ]
    ] = None

    _db = "device_container_db"

    async def get_space_ids(self) -> list[PydanticObjectId]:
        spaces: list[PydanticObjectId] = [s.ref.id for s in self.spaces]
        return spaces

    async def get_room_ids(self) -> list[PydanticObjectId]:
        rooms: list[PydanticObjectId] = [s.ref.id for s in self.rooms]
        return rooms

    async def move_under(self, new_parent: "Space"):
        # Prevent circular nesting
        if new_parent is None:
            raise HTTPException(status_code=404, detail="Space not found")

        if self.id == new_parent.id:
            raise ValueError("Cannot move a space under itself")

        # Optional: check for indirect cycles
        ancestor = new_parent
        while ancestor.parent_space_id:
            ancestor = self.get(ancestor.parent_space_id)
            if ancestor and ancestor.id == self.id:
                raise ValueError("Circular nesting detected")

        old_parent: Space = await Space.get(self.parent_space_id)

        self.parent_space_id = new_parent.id
        self.depth = new_parent.depth + 1

        if old_parent:
            old_parent.spaces = [_space for _space in old_parent.spaces if _space.ref.id != self.id]
            await old_parent.save()

        space_link = Link(DBRef(collection=Space.get_collection_name(),
                                id=self.id,
                                database=settings.mongo_device_db),
                          Space)
        new_parent.spaces.append(space_link)
        await new_parent.save()


        await self.save()


class OwnerUpdate(BaseModel):
    name: Optional[str] = None
    given_name: Optional[str] = None
    family_name: Optional[str] = None


class SpaceUpdate(BaseModel):
    name: Optional[str] = None
    icon_path: Optional[str] = None
    color: Optional[
        Annotated[
            str,
            StringConstraints(
                pattern=r"^#(?:[0-9a-fA-F]{3}){1,2}$"
            )
        ]
    ] = None


class DeviceUpdate(BaseModel):
    name: Optional[str] = None
    color: Optional[
        Annotated[
            str,
            StringConstraints(
                pattern=r"^#(?:[0-9a-fA-F]{3}){1,2}$"
            )
        ]
    ] = None

class RoomUpdate(BaseModel):
    name: Optional[str] = None
    icon_path: Optional[str] = None
    color: Optional[
        Annotated[
            str,
            StringConstraints(
                pattern=r"^#(?:[0-9a-fA-F]{3}){1,2}$"
            )
        ]
    ] = None

    # @field_validator("icon_path")
    # @classmethod
    # def validate_icon_path(cls, v):
    #     if v is None:
    #         return v
    #
    #     full_path: Path = safe_path(settings.mobile_assets_dir, v)
    #     if not full_path.exists():
    #         raise ValueError(f"Icon file not found: {full_path}")
    #     if not full_path.is_file():
    #         raise ValueError(f"Icon path must point to a file: {full_path}")
    #
    #     return v

MqttCommand = Literal["on", "off", "toggle", "set_level", "increase", "decrease", "stop", "reset", "calibrate"]
Device.model_rebuild()
Room.model_rebuild()
Space.model_rebuild()
