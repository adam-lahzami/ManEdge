from typing import Optional, Annotated

import httpx
from beanie import PydanticObjectId
from fastapi import APIRouter, Depends, HTTPException
from loguru import logger
from pydantic import BaseModel, StringConstraints
from starlette import status
from starlette.requests import Request

from config import settings
from security import verify_token, extract_token_from_context

router = APIRouter(prefix="/devices")

@router.get("/all")
async def all_devices(request: Request, _: dict = Depends(verify_token)):
    token = extract_token_from_context(request)
    url = f"{settings.device_service_url}/device/admin/all"

    headers = {
        "Authorization": f"Bearer {token}"
    }

    async with httpx.AsyncClient() as client:
        res = await client.get(url, headers=headers)
        if res.status_code != status.HTTP_200_OK:
            raise HTTPException(status_code=res.status_code, detail=res.text)
        return res.json()

class DeviceUpdate(BaseModel):
    serial_number: Optional[str] = None
    mac_address: Optional[str] = None
    local_ip: Optional[str] = None
    owner_id: Optional[str] = None

@router.put("/{mac_address}")
async def update_device_info(request: Request,
                             mac_address: str,
                             payload: DeviceUpdate,
                             _: dict = Depends(verify_token)):
    token = extract_token_from_context(request)  # however you store it
    url = f"{settings.device_service_url}/admin/update/device/{mac_address}"
    headers = {
        "Authorization": f"Bearer {token}"
    }
    async with httpx.AsyncClient() as client:
        res = await client.put(url, headers=headers,
                               json=payload.model_dump(exclude_unset=True))
        if res.status_code != status.HTTP_204_NO_CONTENT:
            raise HTTPException(status_code=res.status_code, detail=res.text)
        return res.json()


@router.get("/by-mac/{mac_address}")
async def get_device_by_mac(mac_address: str, _: dict = Depends(verify_token)):
    async with httpx.AsyncClient() as client:
        res = await client.get(f"{settings.device_service_url}/device/by-mac/{mac_address}")
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.text)
        return res.json()

class FirmwareUpdateRequest(BaseModel):
    firmware_version: str

@router.put("/{device_id}/firmware")
async def update_firmware(device_id: str, payload: FirmwareUpdateRequest, _: dict = Depends(verify_token)):
    async with httpx.AsyncClient() as client:
        res = await client.put(f"{settings.device_service_url}/device/{device_id}/firmware", json=payload.model_dump())
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.text)
        return res.json()
