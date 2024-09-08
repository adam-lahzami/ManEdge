from typing import Optional, cast

from beanie import PydanticObjectId, Link
from bson import DBRef
from fastapi import APIRouter, HTTPException, Depends, Query
from starlette import status

from manedge_user.config import settings
from manedge_user.models import Space, Device, Room, SpaceUpdate
from manedge_user.security import valid_user
from manedge_user.utils.types import SpaceId, UserId

router = APIRouter(prefix="/spaces", tags=[])

@router.post("/", response_model=Space, status_code=status.HTTP_201_CREATED, tags=["Insert"])
async def create_space(request_data: SpaceUpdate,
                       parent_space_id: Optional[PydanticObjectId] = Query(None),
                       owner_id: UserId = Depends(valid_user),
                       ):
    depth = None
    if parent_space_id is None:
        depth=0
    else:
        parent_space = await Space.get(parent_space_id)
        if parent_space is None:
            raise HTTPException(status_code=404, detail="parent Space not found")
        elif parent_space.owner_id != owner_id:
            raise HTTPException(status_code=403, detail="Parent Space does not belong to this user")
        depth=cast(Space, parent_space).depth + 1

    space = Space(name=request_data.name or "" , owner_id=owner_id,
                  color=request_data.color, icon_path=request_data.icon_path,
                  parent_space_id=parent_space_id, depth=depth)
    space = await space.insert()

    if parent_space_id is not None:
        space_link = Link(DBRef(collection=Space.get_collection_name(),
                                id=space.id,
                                database=settings.mongo_device_db),
                          Space)
        parent_space.spaces.append(space_link)
        await parent_space.save()

    return space

@router.delete("/{space_id}", status_code=status.HTTP_204_NO_CONTENT,tags=["Remove"])
async def delete_space(space_id: SpaceId, user_id: UserId = Depends(valid_user)):
    space = await Space.get(space_id)
    if not space or not space.owner_id == user_id:
        raise HTTPException(status_code=404, detail="Space not found")
    # elif space.depth == 0:
    #     raise HTTPException(status_code=404, detail="Can't delete root space")
    await space.delete()
    return {"status": "deleted"}

@router.get("/{space_id}", response_model=Space,tags=["Get"])
async def get_space(space_id: SpaceId, user_id: UserId = Depends(valid_user)):
    space = await Space.get(space_id)
    if not space or not space.owner_id == user_id:
        raise HTTPException(status_code=404, detail="Space not found")
    return space.model_dump()

@router.get("/all/owned", response_model=list[Space], tags=["List"])
async def get_user_spaces(user_id: UserId = Depends(valid_user)):
    spaces = await Space.find(Space.owner_id == user_id, fetch_links=False).to_list()
    for space in spaces:
        space.rooms = await Link.fetch_list(space.rooms)

    return spaces

@router.put("/{space_id}/update", status_code=status.HTTP_204_NO_CONTENT, tags=["Update"])
async def update_user_space(space_id: SpaceId,
                            request_data: SpaceUpdate, user_id: UserId = Depends(valid_user)):
    await Space.find_one(Space.id == space_id, Space.owner_id == user_id).update(
        {"$set": request_data.model_dump(exclude_unset=True, exclude_none=True)}
    )

@router.get("/{space_id}/content", tags=["List"])
async def get_space_content(space_id: SpaceId, user_id: UserId = Depends(valid_user)):
    space = await Space.find_one(Space.id == space_id, Space.owner_id == user_id)
    if not space:
        raise HTTPException(status_code=404, detail="Space not found")
    space_ids = [str(sid) for sid in await space.get_space_ids()]
    room_ids = [str(rid) for rid in await space.get_room_ids()]

    return {"spaces": space_ids, "rooms": room_ids}

@router.put("/{space_id}/move", tags=["Move"])
async def move_space(space_id: PydanticObjectId, new_parent_id: PydanticObjectId,
                     user_id: UserId = Depends(valid_user)):
    space = await Space.find_one(Space.id == space_id, Space.owner_id == user_id)
    new_parent = await Space.get(new_parent_id)
    if not space or not new_parent:
        raise HTTPException(status_code=404, detail="Space not found")
    try:
        await space.move_under(new_parent)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"status": "moved", "new_depth": space.depth}
