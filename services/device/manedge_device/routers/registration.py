import httpx
from beanie import PydanticObjectId
from bson import ObjectId
from fastapi import HTTPException, Depends
from loguru import logger
from starlette import status

from config import settings
from models import AdminDeviceRegisterRequest, Device, FirmwareInfo, FirmwareUpdateRequest
from security import valid_admin


async def register_device(payload: AdminDeviceRegisterRequest,
                          admin_id: PydanticObjectId = Depends(valid_admin)):
    logger.info(f"Admin registering device {payload.mac_address}")
    existing = await Device.find_one(Device.mac_address == payload.mac_address)
    if existing:
        return existing

    info = None
    async with httpx.AsyncClient() as client:
        res = await client.get(f"{settings.firmware_service_url}/latest/{payload.device_type}/info",
                                params={"device_type": payload.device_type})
        if res.status_code == status.HTTP_200_OK:
            firmware_info = res.json()
            logger.info(f"Available firmware: {firmware_info}")
            info = FirmwareInfo(
                file_name=firmware_info.get("file_name"),
                signature=firmware_info.get("signature"),
                is_breaking=firmware_info.get("is_breaking"),
                version=firmware_info.get("version"),
            )
        else:
            raise HTTPException(status_code=status.HTTP_406_NOT_ACCEPTABLE,
                                detail=f"Device type {payload.device_type} not found (no firmware available)")

    logger.info(f"New device {payload.mac_address}, firmware: {info}")
    device_id = PydanticObjectId()
    device = Device(
        id=device_id,
        device_id=str(device_id),
        serial_number=payload.serial_number,
        mac_address=payload.mac_address,
        device_type=payload.device_type,
        latest_firmware=info.model_dump()
    )
    await device.insert()

    return device


async def unregister_device(device_id: str, admin_id: PydanticObjectId = Depends(valid_admin), ):
    device = await Device.find_one(Device.device_id == device_id)
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")

    await device.delete()
