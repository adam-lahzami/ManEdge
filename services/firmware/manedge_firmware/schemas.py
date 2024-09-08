from beanie import PydanticObjectId
from pydantic import BaseModel
from datetime import datetime

class FirmwareInput(BaseModel):
    device_type: str
    version: str
    extension: str = ""

class FirmwareOut(BaseModel):
    id: PydanticObjectId
    device_type: str
    version: str
    file_name: str
    uploaded_at: datetime

class FirmwareUpdateRequest(BaseModel):
    device_type: str

    file_name: str
    signature: str = ""
    is_breaking: bool = False
    version: str