from typing import Optional

from beanie import Link
from beanie.odm.operators.find.comparison import In
from bson import DBRef
from fastapi import APIRouter, HTTPException, Depends, Query
from starlette import status

from manedge_user.config import settings
from manedge_user.utils.types import RoomId, SpaceId

from manedge_user.models import Device, Room, Space, RoomUpdate
from manedge_user.security import valid_user
from manedge_user.utils.types import UserId

router = APIRouter(prefix="/rooms", tags=[])

@router.post("/", response_model=Room,tags=["Insert"])
async def create_room(request_data: RoomUpdate,
                      space_id: SpaceId,
                      owner_id: UserId = Depends(valid_user),
                      ):
    space = await Space.get(space_id)
    if not space:
        raise HTTPException(status_code=404, detail="Space not found")
    elif space.owner_id != owner_id:
        raise HTTPException(status_code=403, detail="Parent Space does not belong to this user")

    space_link = Link(DBRef(collection=Space.get_collection_name(),
                            id=space.id,
                            database=settings.mongo_device_db),
                      Space)
    room = Room(name=request_data.name or "", owner_id=owner_id,
                color=request_data.color, icon_path=request_data.icon_path,
                parent_space=space_link)
    await room.insert()
    room_link = Link(DBRef(collection=Room.get_collection_name(),
                           id=room.id,
                           database=settings.mongo_device_db),
                     Room)
    space.rooms.append(room_link)
    await space.save()
    return room

@router.delete("/{room_id}",tags=["Remove"])
async def delete_room(room_id: RoomId,
                      owner_id: UserId = Depends(valid_user),
                      ):
    room = await Room.get(room_id)
    if not room or room.owner_id != owner_id:
        raise HTTPException(status_code=404, detail="Room not found")
    await room.delete()
    return {"status": "deleted"}

@router.get("/{room_id}", response_model=Room,tags=["Get"])
async def get_room(room_id: RoomId, user_id: UserId = Depends(valid_user)):
    room = await Room.get(room_id)
    if not room or not room.owner_id == user_id:
        raise HTTPException(status_code=404, detail="Space not found")
    return room.model_dump()

@router.put("/{room_id}/update", status_code=status.HTTP_204_NO_CONTENT, tags=["Update"])
async def update_user_room(room_id: SpaceId,
                            request_data: RoomUpdate,
                           user_id: UserId = Depends(valid_user)):
    await Room.find_one(Room.id == room_id, Room.owner_id == user_id).update(
        {"$set": request_data.model_dump(exclude_unset=True, exclude_none=True)}
    )

@router.put("/{room_id}/move", tags=["Move"])
async def move_room(room_id: RoomId, new_space_id: SpaceId, user_id: UserId = Depends(valid_user)):
    room = await Space.find_one(Room.id == room_id, Room.owner_id == user_id)

    new_space = await Space.get(new_space_id)
    if not room or not new_space or new_space != new_space.owner_id:
        raise HTTPException(status_code=404, detail="Room or Space not found")
    old_space = await Space.get(room.space.id)
    old_space.rooms = [r for r in old_space.rooms if r.ref.id != room.id]
    await old_space.save()
    room.space = new_space
    await room.save()

    room_link = Link(DBRef(collection=Room.get_collection_name(),
                           id=room.id,
                           database=settings.mongo_device_db),
                     Room)
    new_space.rooms.append(room_link)
    await new_space.save()
    return {"status": "moved"}

@router.get("/all/owned", response_model=list[Room], tags=["List"])
async def get_user_rooms(user_id: UserId = Depends(valid_user)):
    rooms = await Room.find(Room.owner_id == user_id, fetch_links=True).to_list()
    return rooms

@router.get("/{room_id}/content", tags=["List"])
async def get_room_content(room_id: RoomId, user_id: UserId = Depends(valid_user)):
    room = await Room.find_one(Room.id == room_id, Room.owner_id == user_id)
    if not room:
        raise HTTPException(status_code=404, detail="Romom not found")
    device_ids = [str(sid) for sid in await room.get_device_ids()]
    return {"devices": device_ids}