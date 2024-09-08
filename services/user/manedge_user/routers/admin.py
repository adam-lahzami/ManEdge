from beanie import PydanticObjectId
from fastapi import APIRouter, Depends
from starlette import status

from manedge_user.models import Device, Owner, OwnerUpdate
from manedge_user.security import valid_user, valid_admin

router = APIRouter(prefix="/admin", tags=[])


@router.get("/owner/all",
            status_code=status.HTTP_200_OK,
            response_model=list[Owner], tags=["List", "Admin"])
async def get_users(
        admin_id: PydanticObjectId = Depends(valid_admin)
):
    return await Owner.find_all().to_list()


@router.get("/{user_id}/all/devices",
            status_code=status.HTTP_200_OK,
            response_model=list[Device], tags=["List", "Admin"])
async def get_user_devices(user_id: PydanticObjectId,
                           admin_id: PydanticObjectId = Depends(valid_admin)):
    return await Device.find(Device.owner_id == user_id).to_list()
