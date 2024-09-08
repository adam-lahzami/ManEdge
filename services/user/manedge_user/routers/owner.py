import asyncio

from beanie import PydanticObjectId, Link
from bson import DBRef
from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Header
from loguru import logger
from starlette import status
from aiobotocore.session import get_session as botocore_get_session
from typing import List, Optional, Annotated

from starlette.requests import Request

from manedge_user.config import settings
from manedge_user.models import Device, Owner, OwnerUpdate, MqttCommand
from manedge_user.models import Room
from manedge_user.security import verify_token, valid_user
from manedge_user.utils.minio_manager import upload_file
from manedge_user.utils.mqtt_manager import publish_toggle, publish_dict
from manedge_user.utils.types import DeviceId, RoomId, UserId
from manedge_user.utils.urls import replace_url_base

router = APIRouter(prefix="/owner", tags=[])

MAX_SIZE_BYTES = 2 * 1024 * 1024  # 2MB

@router.post("/upload-image")
async def upload_firmware(image_file: UploadFile = File(...),
                          user_id: PydanticObjectId = Depends(valid_user),
                          content_length: Annotated[int | None, Header()] = None
                          ):
    allowed_types = {
        "image/jpeg": ".jpg",
        "image/png": ".png",
        "image/heic": ".heic",
        "image/heif": ".heif",
        "image/x-canon-cr2": ".cr2",  # optional RAW support
        "image/x-sony-arw": ".arw",
        "image/x-nikon-nef": ".nef"
    }

    ext = allowed_types.get(image_file.content_type)
    if not ext:
        raise HTTPException(
            status_code=400,
            detail="Unsupported image format. Allowed: jpg, png, heic, heif"
        )

    if content_length and content_length > MAX_SIZE_BYTES:
        raise HTTPException(status_code=413, detail="Image too large")

    owner = await Owner.get(user_id)
    if not owner :
        raise HTTPException(status_code=404, detail="Owner not found")

    new_filename = f"profile_photo/{user_id}{ext}"
    owner.profile_picture_key = new_filename
    await owner.save()
    await upload_file(image_file, new_filename)

@router.get("/me/profile-pic")
async def get_profile_pic(user_id: PydanticObjectId = Depends(valid_user)):
    user = await Owner.get(user_id)
    if not user or not user.profile_picture_key:
        raise HTTPException(status_code=404, detail="Profile picture not found")

    async with botocore_get_session().create_client(
        "s3",
        region_name="us-east-1",
        endpoint_url=str(settings.minio_internal_url),
        aws_secret_access_key=settings.minio_secret_key,
        aws_access_key_id=settings.minio_access_key,
    ) as s3_client:
        get_presigned_url = await s3_client.generate_presigned_url(
            "get_object",
            Params={"Bucket": settings.minio_bucket,
                    "Key": user.profile_picture_key,
                    "ResponseContentDisposition": f'inline; filename="0025{user.profile_picture_key.split("/")[-1]}"'
                    },
            ExpiresIn=3600
        )

    logger.info(f"Generated presigned URL: {get_presigned_url}")
    photo_url = ""
    if not get_presigned_url:
        raise HTTPException(status.HTTP_424_FAILED_DEPENDENCY,
                            detail=f"Owner service "
                                   f"failed to provide presigned URL {get_presigned_url}")
    else:
        photo_url = replace_url_base(get_presigned_url, str(settings.minio_external_url))
        logger.info(f"Generated photo URL: {photo_url}")

    return {"url": photo_url}

@router.get("/me", response_model=Owner, tags=["Get"])
async def get_current_owner(user_id: PydanticObjectId = Depends(valid_user)):
    owner = await Owner.get(user_id)
    if not owner:
        raise HTTPException(status_code=404, detail="Owner not found")
    return owner.model_dump()

@router.get("/{user_id}/all/devices", response_model=list[Device], tags=["List"])
async def get_user_devices(user_id: PydanticObjectId = Depends(valid_user)):
    return await Device.find(Device.owner_id == user_id).to_list()


@router.put("/update", status_code=status.HTTP_204_NO_CONTENT)
async def update_owner(update_req: OwnerUpdate,
                       user_id: PydanticObjectId = Depends(valid_user)):
    await Owner.find_one(Owner.id == user_id).update(
        {"$set": update_req.model_dump(exclude_unset=True)}
    )

@router.post("/publish/{device_id}/reboot", tags=["MQTT"])
async def reboot_owned_device(
        request:Request,
        device_id: DeviceId,
        value: dict,
        user_id: PydanticObjectId = Depends(valid_user)
):
    device = await Device.get(device_id)
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")
    if device.owner_id != user_id:
        raise HTTPException(status_code=403, detail="Unauthorized user")

    mqtt_client = request.app.state.mqtt_client
    await publish_dict(device.device_id, device.owner_id, device.device_type, "reboot",
                         value, mqtt_client)

    return {
        "mac_address": device.mac_address,
        "requested_by": str(user_id),
        "new_value": value,
        "mqtt_topic": f"device/{device.mac_address}/toggle"
    }

@router.post("/{device_id}/{command}", tags=["MQTT"])
async def change_device_state(
        request:Request,
        command: MqttCommand,
        device_id: DeviceId,
        value: float,
        user_id: PydanticObjectId = Depends(valid_user)
):
    device = await Device.get(device_id)
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")
    if device.owner_id != user_id:
        raise HTTPException(status_code=403, detail="Unauthorized")

    mqtt_client = request.app.state.mqtt_client
    await publish_toggle(device.device_id, device.owner_id, device.device_type, command,
                         value, mqtt_client)

    return {
        "mac_address": device.mac_address,
        "requested_by": str(user_id),
        "new_value": value,
        "mqtt_topic": f"device/{device.mac_address}/toggle"
    }

@router.post("/actions/{device_id}/{command}", tags=["MQTT"])
async def action_on_device_state(
        request:Request,
        command: MqttCommand,
        device_id: DeviceId,
        value: float,
):
    logger.info(f"Received command: {command}")
    device = await Device.get(device_id)
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")

    mqtt_client = request.app.state.mqtt_client
    await publish_toggle(device.device_id, device.owner_id, device.device_type, command,
                         value, mqtt_client)

    return {
        "mac_address": device.mac_address,
        "new_value": value,
        "mqtt_topic": f"device/{device.mac_address}/toggle"
    }


@router.post("/{device_id}/state_test", tags=["MQTT"])
async def test_publish(
        request: Request,
        mac_address: str,
        status: float,
):
    mqtt_client = request.app.state.mqtt_client

    await publish_toggle("", "", "", mac_address, status, mqtt_client)

    return {
        "mac_address": mac_address,
        "new_status": status,
        "mqtt_topic": f"device/{mac_address}/toggle"
    }
