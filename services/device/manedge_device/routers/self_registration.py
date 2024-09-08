import httpx
from aiobotocore.session import get_session as botocore_get_session
from beanie.odm.operators.update.general import Set
from fastapi import HTTPException
from loguru import logger
from starlette import status

from config import settings
from models import DeviceRegisterRequest, Device, FirmwareInfo, FirmwareUpdateRequest, DeviceSelfRegistrationInfo, \
    SuccessfulRegistrationRequest
from utils.urls import replace_url_base


async def device_self_registration(payload: DeviceRegisterRequest):
    logger.info(f"Registering device {payload.mac_address}")
    device = await Device.find_one(Device.mac_address == payload.mac_address)
    if not device:
        raise HTTPException(status.HTTP_424_FAILED_DEPENDENCY,
                            detail=f"Device {payload.mac_address} must be registered by an administrator")

    async with httpx.AsyncClient() as client:
        res = await client.get(f"{settings.firmware_service_url}/latest/{device.device_type}/info",
                                params={"device_type": device.device_type})
        if res.status_code != status.HTTP_200_OK:
            raise HTTPException(status.HTTP_502_BAD_GATEWAY, detail="Firmware service failed")

        firmware_meta = res.json()
        firmware_key = firmware_meta["file_name"]

    async with botocore_get_session().create_client(
        "s3",
        region_name="us-east-1",
        endpoint_url=str(settings.minio_endpoint),
        aws_secret_access_key=settings.minio_secret_key,
        aws_access_key_id=settings.minio_access_key,
    ) as s3_client:
        get_presigned_url = await s3_client.generate_presigned_url(
            "get_object",
            Params={"Bucket": settings.minio_bucket, "Key": firmware_key},
            ExpiresIn=payload.expiry_seconds  # e.g. 3600 for 1 hour
        )
        head_presigned_url = await s3_client.generate_presigned_url(
            "head_object",
            Params={"Bucket": settings.minio_bucket, "Key": firmware_key},
            ExpiresIn=payload.expiry_seconds  # e.g. 3600 for 1 hour
        )

    logger.info(f"Generated presigned URL: {get_presigned_url}, {head_presigned_url}")
    device_firmware_url_get = ""
    device_firmware_url_head = ""
    if not (get_presigned_url or head_presigned_url):
        raise HTTPException(status.HTTP_424_FAILED_DEPENDENCY,
                            detail=f"Firmware service "
                                   f"failed to provide presigned URL {get_presigned_url} {head_presigned_url}")
    else:
        device_firmware_url_get = replace_url_base(get_presigned_url, str(settings.minio_external_url))
        device_firmware_url_head = replace_url_base(head_presigned_url, str(settings.minio_external_url))
        logger.info(f"Generated firmware URL: {device_firmware_url_get} {device_firmware_url_head}")

    return DeviceSelfRegistrationInfo(
        firmware_presigned_url_get=device_firmware_url_get,
        firmware_presigned_url_head=device_firmware_url_head,
        device=device.model_dump(),
    )


async def forget(device_id: str, payload: FirmwareUpdateRequest):
    raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail="self forget not impl")


async def on_self_registration_success(payload: SuccessfulRegistrationRequest):
    current_firmware = payload.firmware
    device = Device.find(Device.mac_address == payload.mac_address).first_or_none()
    device.current_firmware = current_firmware
    await device.save()
    logger.info(f"{payload.mac_address} current firmware: {current_firmware}")
