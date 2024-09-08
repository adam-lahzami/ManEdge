import asyncio
from typing import Optional

from beanie import PydanticObjectId, Link
from bson import DBRef
from fastapi import APIRouter, HTTPException, Depends, Query
from loguru import logger

from manedge_user.config import settings
from manedge_user.models import Device, Owner, DeviceUpdate, DeviceStatus
from manedge_user.models import Room
from manedge_user.security import verify_token, valid_user
from manedge_user.utils.types import DeviceId, RoomId, UserId

router = APIRouter(prefix="/devices", tags=[])


@router.post("/onboard", response_model=Device,tags=["Insert"])
async def onboard_device(mac_address: str, device_update: DeviceUpdate, room_id: Optional[RoomId] = Query(None),
                         user_id=Depends(valid_user)):
    device: Optional[Device] = await Device.find(Device.mac_address == mac_address,
                                                 Device.owner_id == None).first_or_none()
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")

    room, room_link = None, None
    if room_id:
        room = await Room.get(room_id)
        if not room:
            raise HTTPException(status_code=404, detail="Room not found")
        room_link = Link(DBRef(collection=Room.get_collection_name(),
                               id=room.id,
                               database=settings.mongo_device_db),
                         Room)
    device.room = room_link
    device.owner_id = user_id
    if device_update.name:
        device.name = device_update.name
    if device_update.color:
        device.color = device_update.color

    device.status = DeviceStatus.owned
    await device.save()
    device_link = Link(DBRef(collection=Device.get_collection_name(),
                             id=device.id,
                             database=settings.mongo_device_db),
                       Device)

    updated_owner = await Owner.find_one(Owner.id == user_id).inc({Owner.device_count: 1})
    logger.debug(f"updated_owner: {updated_owner}")
    if room:
        room.devices.append(device_link)
        await room.save()
    return device


@router.post("/{device_id}/offboard",tags=["Remove"])
async def offboard_device(device_id: str, user_id=Depends(valid_user)):
    device: Optional[Device] = await Device.find(Device.device_id == device_id,
                                                 Device.owner_id == user_id).first_or_none()
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")

    if device.room:
        room = await device.room.fetch()  # Fetch linked Room
        room.devices = [d for d in room.devices if d.ref.id != device.id]
        await room.save()
    device.status = DeviceStatus.registered

    updated_owner = await Owner.find_one(Owner.id == user_id).inc({Owner.device_count: -1})

    device.owner_id = None
    device.room = None
    await device.save()

    return {"status": "offboarded"}


@router.put("/{device_id}/move", tags=["Move"])
async def move_device(device_id: DeviceId, new_room_id: RoomId,
                      user_id=Depends(valid_user)):
    device: Optional[Device] = await Device.find(Device.device_id == device_id,
                                                 Device.owner_id == user_id).first_or_none()
    new_room: Optional[Room] = await Room.find(Room.id == new_room_id,
                                                 Room.owner_id == user_id).first_or_none()

    if not device or not new_room:
        raise HTTPException(status_code=404, detail="Device or Room not found")
    old_room = await Room.get(device.room.ref.id)
    old_room.devices = [d for d in old_room.devices if d.ref.id != device.id]
    await old_room.save()
    device.room = new_room
    await device.save()
    device_link = Link(DBRef(collection=Device.get_collection_name(),
                             id=device.id,
                             database=settings.mongo_device_db),
                       Device)
    new_room.devices.append(device_link)
    await new_room.save()
    return {"status": "moved"}


@router.get("/user_devices", response_model=list[Device], tags=["List"])
async def get_user_devices(user_id: PydanticObjectId=Depends(valid_user)):
    return await Device.find(Device.owner_id == user_id).to_list()


@router.get("/user_devices/{device_id}", response_model=Device, tags=["Get"])
async def get_user_device(device_id: DeviceId, user_id: PydanticObjectId=Depends(valid_user)):
    device = await Device.find(Device.id == device_id, Device.owner_id == user_id).first_or_none()
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")
    return device

