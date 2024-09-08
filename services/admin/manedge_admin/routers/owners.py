from typing import Optional

import httpx
from beanie import PydanticObjectId
from fastapi import APIRouter, Depends, HTTPException
from loguru import logger
from pydantic import BaseModel, EmailStr
from starlette import status
from starlette.requests import Request

from config import settings
from security import verify_token, extract_token_from_context

router = APIRouter(prefix="/owners")

@router.get("/all")
async def all_owners(request: Request, _: dict = Depends(verify_token)):
    token = extract_token_from_context(request)
    url = f"{settings.user_service_url}/user/admin/owner/all"

    headers = {
        "Authorization": f"Bearer {token}"
    }

    async with httpx.AsyncClient() as client:
        res = await client.get(url, headers=headers)
        if res.status_code != status.HTTP_200_OK:
            raise HTTPException(status_code=res.status_code, detail=res.text)
        return res.json()

@router.get("/{owner_id}/devices")
async def owner_devices(owner_id: PydanticObjectId, request: Request, _: dict = Depends(verify_token)):
    token = extract_token_from_context(request)  # however you store it
    url = f"{settings.user_service_url}/user/admin/{owner_id}/all/devices"

    headers = {
        "Authorization": f"Bearer {token}"
    }

    async with httpx.AsyncClient() as client:
        res = await client.get(url, headers=headers, params={})
        if res.status_code != status.HTTP_200_OK:
            raise HTTPException(status_code=res.status_code, detail=res.text)
        return res.json()