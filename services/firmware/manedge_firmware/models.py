import pymongo
from beanie import Document
from pydantic import Field
from datetime import datetime
from typing import Optional

from pymongo import IndexModel


class Firmware(Document):
    device_type: str
    version: str
    file_name: str
    bucket: str = "firmware"
    signature: str = ""
    is_breaking: bool = False

    uploaded_at: datetime = Field(default_factory=datetime.utcnow)

    class Settings:
        name: str = "firmware"
        indexes = [
            IndexModel([("device_type", pymongo.ASCENDING)],
                       name="device_type"),
            IndexModel([("device_type", pymongo.ASCENDING), ("version", pymongo.ASCENDING)],
                       name="device_type version",
                       unique=True)
        ]

