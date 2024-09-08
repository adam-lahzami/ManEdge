from enum import StrEnum

from beanie import Document, Indexed, PydanticObjectId
from pydantic import EmailStr, Field, BaseModel
from datetime import datetime
from typing import Optional, Annotated, Union
from pydantic_extra_types.phone_numbers import PhoneNumber, PhoneNumberValidator

TunisianPhone = Annotated[
    Union[str, PhoneNumber],
    PhoneNumberValidator(supported_regions=["TN"], default_region="TN")
]


class UserRole(StrEnum):
    admin = "admin"
    super_admin = "super_admin"
    device_user = "device_user"


class Provider(StrEnum):
    local = "local"
    google = "google"
    apple = "apple"


class UserAccountStatus(StrEnum):
    blocked = "blocked"
    active = "active"
    pre_registered = "pre_registered"


class Gender(StrEnum):
    male = "male"
    female = "female"
    prefer_not_to_disclose = "no_disclosure"
    other = "other"


class TwoFaMethod(StrEnum):
    sms = "sms"
    email = "email"


class UserName(BaseModel):
    name: str = ""
    given_name: Optional[str] = None
    family_name: Optional[str] = None


class Location(BaseModel):
    city: Optional[str] = None  # Menzah (municipality)
    state: Optional[str] = None  # Ariana (governorate)

    zip_code: Optional[str] = None
    street: Optional[str] = None
    country: str = "Tunisia"


class User(Document):
    email: Indexed(EmailStr, unique=True)
    name: Optional[str] = None
    given_name: Optional[str] = None
    family_name: Optional[str] = None
    phone_number: Optional[PhoneNumber] = None  # TunisianPhone
    location: Location
    provider: str = "local"  # default for manually created accounts
    provider_id: Optional[str] = None
    role: UserRole = UserRole.admin

    account_state: UserAccountStatus = UserAccountStatus.pre_registered

    two_fa_method: Optional[TwoFaMethod] = None
    two_fa_code: Optional[str] = None
    two_fa_expires_at: Optional[datetime] = None

    hashed_password: Optional[str] = None

    gender: Optional[Gender] = None

    created_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        extra = "allow"

    class Settings:
        name = "users"


class UserConfirmationCode(Document):
    email: Indexed(EmailStr, unique=True)
    confirmation_code: Optional[str] = None
    confirmation_code_expires_at: Optional[datetime] = None


class UserCreate(BaseModel):
    email: EmailStr
    name: UserName
    phone_number: PhoneNumber  # TunisianPhone
    location: Location
    gender: Optional[Gender]
    # role: UserRole = UserRole.device_user
    password: str


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str
