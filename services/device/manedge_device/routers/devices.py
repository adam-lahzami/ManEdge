from beanie import PydanticObjectId
from fastapi import HTTPException, Depends

from models import Device, DeviceSelfRegistrationInfo, DeviceUpdate
from starlette import status

from routers import self_registration, registration
from routers.device_firmware import on_firmware_upload, on_firmware_deleted, \
    get_device_current_firmware_info, get_device_latest_firmware_info
from security import valid_user, valid_admin
from manedge_device.models import FirmwareInfo

def attach_routes(app):
    attach_self_registration_paths(app)

    app.add_api_route(
        path="/add_new_device",
        endpoint=registration.register_device,
        methods=["POST"],
        status_code=status.HTTP_201_CREATED,
        tags=["Device Admin Registration"],
    )

    app.add_api_route(
        path="/unregister_device",
        endpoint=registration.unregister_device,
        methods=["DELETE"],
        status_code=status.HTTP_204_NO_CONTENT,
        tags=["Device Admin Registration"],
    )

    app.add_api_route(
        path="/by-mac/{mac_address}",
        endpoint=get_device_by_mac,
        methods=["GET"],
        status_code=status.HTTP_200_OK,
        response_model=Device,
    )

    app.add_api_route(
        path="/admin/all",
        endpoint=all_devices,
        methods=["GET"],
        status_code=status.HTTP_200_OK,
        response_model=list[Device],
    )

    app.add_api_route(
        path="/update/device/{mac_address}",
        endpoint=update_device,
        methods=["PUT"],
        status_code=status.HTTP_204_NO_CONTENT,
    )


    app.add_api_route(
        path="/update/device/{device_id}/{local_ip}",
        endpoint=update_device_local_ip,
        methods=["PUT"],
        status_code=status.HTTP_204_NO_CONTENT,
        include_in_schema=False,
    )


    app.add_api_route(
        path="/admin/update/device/{mac_address}",
        endpoint=admin_update_device,
        methods=["PUT"],
        status_code=status.HTTP_204_NO_CONTENT,
    )

    attach_device_firmware_routes(app)


def attach_device_firmware_routes(app):
    app.add_api_route(
        path="/firmware_upload",
        endpoint=on_firmware_upload,
        methods=["POST"],
        status_code=status.HTTP_204_NO_CONTENT,
    )
    app.add_api_route(
        path="/firmware_deleted",
        endpoint=on_firmware_deleted,
        methods=["POST"],
        status_code=status.HTTP_204_NO_CONTENT,
    )

    app.add_api_route(
        path="/{device_id}/current_firmware_info",
        endpoint=get_device_current_firmware_info,
        methods=["GET"],
        status_code=status.HTTP_200_OK,
        response_model=FirmwareInfo
    )
    app.add_api_route(
        path="/{device_id}/latest_firmware_info",
        endpoint=get_device_latest_firmware_info,
        methods=["GET"],
        status_code=status.HTTP_200_OK,
        response_model=FirmwareInfo
    )


def attach_self_registration_paths(app):
    app.add_api_route(
        path="/new",
        endpoint=self_registration.device_self_registration,
        methods=["POST"],
        status_code=status.HTTP_201_CREATED,
        tags=["Device SELF-Registration"],
        response_model=DeviceSelfRegistrationInfo,
    )
    app.add_api_route(
        path="/forget_device/{mac_address}",
        endpoint=self_registration.forget,
        methods=["GET"],
        status_code=status.HTTP_200_OK,
        response_model=Device,
        tags=["Device SELF-Registration"],
    )
    app.add_api_route(
        path="/report_registration_status",
        endpoint=self_registration.on_self_registration_success,
        methods=["POST"],
        status_code=status.HTTP_204_NO_CONTENT,
        tags=["Device SELF-Registration"],
    )


async def get_device_by_mac(mac_address: str):
    device = await Device.find_one(Device.mac_address == mac_address)
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")
    return device.model_dump()


async def all_devices():
    devices = await Device.find_all().to_list()
    return devices

async def update_device(mac_address: str, update_req: DeviceUpdate, user_id: PydanticObjectId = Depends(valid_user)):
    await Device.find_one(Device.mac_address == mac_address).update(
        {"$set": update_req.model_dump(exclude_unset=True)}
    )

async def update_device_local_ip(device_id: PydanticObjectId, local_ip: str, ):
    await Device.find_one(Device.id == device_id).update(
        {"$set": {"local_ip": local_ip}}
    )

async def admin_update_device(mac_address: str,
                              update_req: DeviceUpdate,
                              admin_id: PydanticObjectId = Depends(valid_admin)):
    await Device.find_one(Device.mac_address == mac_address).update(
        {"$set": update_req.model_dump(exclude_unset=True)}
    )

