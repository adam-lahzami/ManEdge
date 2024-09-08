import httpx
from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from loguru import logger
from typing import List
import uuid

from starlette import status

from models import Firmware
from utils.storage_manager import upload_file
from schemas import FirmwareInput, FirmwareOut
from minio_client import minio_client
from config import settings

from manedge_firmware.schemas import FirmwareUpdateRequest

router = APIRouter()

@router.post("/upload", response_model=FirmwareOut)
async def upload_firmware(data: FirmwareInput = Depends(), file: UploadFile = File(...)):
    # Create unique filename
    new_filename = f"{data.device_type}/{data.version}/uuid:{uuid.uuid4()}"
    await upload_file(data, file, new_filename)
    firmware = Firmware(
        device_type=data.device_type,
        version=data.version,
        file_name=new_filename,
    )

    await firmware.insert()

    firmware_update = FirmwareUpdateRequest(
        device_type=firmware.device_type,
        file_name=new_filename,
        version=firmware.version,
    )

    # checks existing devices that require this firmware, assign it to them
    async with httpx.AsyncClient() as client:
        res = await client.post(f"{settings.device_service_url}/device/firmware_upload",
                                json=firmware_update.model_dump())
        if res.status_code != status.HTTP_204_NO_CONTENT:
            logger.error("Latest firmware was not updated on device documents")
            raise HTTPException(status_code=res.status_code, detail=res.text)
    result = firmware.dict()
    return FirmwareOut(**result)

@router.post("/forget", status_code=status.HTTP_204_NO_CONTENT)
async def forget_firmware(data: FirmwareInput = Depends()):
    other_firmware = await Firmware.find(Firmware.device_type == data.device_type,
                                          Firmware.version != data.version).sort("-uploaded_at").first_or_none()
    if other_firmware is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                            detail="No other firmwares found, can't forget firmware/ or it might not exist")
    _f = await Firmware.find(Firmware.device_type == data.device_type,
                             Firmware.version == data.version).first_or_none()
    if _f is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                            detail=f"Firmware not found {data.device_type}/{data.version}")
    minio_filename = _f.file_name

    firmware_update = FirmwareUpdateRequest(
        device_type=other_firmware.device_type,
        file_name=other_firmware.file_name,
        version=other_firmware.version,
    )

    await _f.delete()
    async with httpx.AsyncClient() as client:
        res = await client.post(f"{settings.device_service_url}/device/firmware_deleted",
                               json=firmware_update.model_dump())
        if res.status_code != status.HTTP_204_NO_CONTENT:
            logger.error("Could not forget firmware on device documents")
            raise HTTPException(status_code=res.status_code, detail=res.text)

    minio_client.remove_object(settings.minio_bucket, minio_filename)

@router.get("/latest/{device_type}", response_model=FirmwareOut)
async def get_latest_firmware(device_type: str):
    firmware = await Firmware.find(Firmware.device_type == device_type).sort("-uploaded_at").first_or_none()
    if not firmware:
        raise HTTPException(status_code=404, detail="No firmware found")
    return FirmwareOut(**firmware.dict())

@router.get("/all", response_model=list[FirmwareOut])
async def get_all_firmware_info():
    _all: list[Firmware] = await Firmware.find_all().to_list()
    logger.info(f"All available firmware info {_all}")
    return [FirmwareOut(**firm.model_dump()) for firm in _all]

@router.get("/latest/{device_type}/info", status_code=status.HTTP_200_OK)
async def get_latest_firmware_info(device_type: str):
    firmware = await Firmware.find(Firmware.device_type == device_type).sort("-uploaded_at").first_or_none()
    logger.info(f"Firmware: {firmware} for device type {device_type}")
    if not firmware:
        raise HTTPException(status_code=404, detail="No firmware found")
    return firmware.model_dump()

@router.get("/list/{device_type}", response_model=List[FirmwareOut])
async def list_firmwares(device_type: str):
    firmwares = await Firmware.find(Firmware.device_type == device_type).sort("-uploaded_at").to_list()
    return [FirmwareOut(**f.dict()) for f in firmwares]