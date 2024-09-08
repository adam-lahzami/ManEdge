from beanie.odm.operators.update.general import Set
from fastapi import Path, HTTPException
from loguru import logger
from starlette import status

from models import Device, FirmwareUpdateRequest, FirmwareInfo


async def get_device_current_firmware_info(device_id: str = Path(..., description="Device ID")):
    device = await Device.find_one(Device.device_id == device_id)
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")
    if not device.current_firmware:
        raise HTTPException(status_code=404, detail="No firmware available")
    return device.current_firmware


async def get_device_latest_firmware_info(device_id: str = Path(..., description="Device ID")):
    device = await Device.find_one(Device.device_id == device_id)
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")
    if not device.latest_firmware:
        raise HTTPException(status_code=404, detail="No firmware available")
    return device.latest_firmware

async def on_firmware_upload(payload: FirmwareUpdateRequest):
    """check existing devices that require this firmware, assign it to them"""
    latest_firmware = FirmwareInfo(
        file_name=payload.file_name,
        signature=payload.signature,
        is_breaking=payload.is_breaking,
        version=payload.version,
    )
    devices = Device.find(Device.device_type == payload.device_type)
    await devices.update(Set({Device.latest_firmware: latest_firmware}))
    logger.info(f"{payload.device_type} latest firmware: {latest_firmware}")

async def on_firmware_deleted(payload: FirmwareUpdateRequest):
    """check existing devices that require this firmware, assign latest existing to them"""
    await on_firmware_upload(payload)
