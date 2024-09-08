import httpx
from fastapi import APIRouter, Depends, HTTPException
from loguru import logger
from pydantic import BaseModel
from starlette.requests import Request

from config import settings
from security import verify_token, extract_token_from_context

router = APIRouter(prefix="/device_registration")

class DeviceRegisterRequest(BaseModel):
    serial_number: str
    mac_address: str
    device_type: str

@router.post("/register")
async def register_device(payload: DeviceRegisterRequest,
                          request: Request
                          , _: dict = Depends(verify_token)):
    token = extract_token_from_context(request)
    url = f"{settings.device_service_url}/device/add_new_device"

    headers = {
        "Authorization": f"Bearer {token}"
    }

    async with httpx.AsyncClient() as client:
        res = await client.post(url, headers=headers, json=payload.model_dump())
        if res.status_code != 201:
            raise HTTPException(status_code=res.status_code, detail=res.text)
        return res.json()

@router.post("/device_cert")
async def issue_certificate(device_id: str,
                            # _: dict = Depends(verify_token)
                            ):
    logger.info(f"device_id: {device_id}")
    common_name = f"device-{device_id}.manedge.app"
    payload = {
        "common_name": common_name,
        "ttl": str(24*365*10)+'h'  # 1 year
    }
    headers = {
        "X-Vault-Token": settings.openbao_token
    }
    # logger.error(f"Trying {device_id} {settings.openbao_url}, {settings.pki_role}")
    logger.error(f"Trying {payload} {headers}, ")

    async with httpx.AsyncClient() as client:
        response = await client.post(f"{settings.openbao_url}/v1/pki/issue/{settings.pki_role}",
                                     json=payload, headers=headers)

    if response.status_code != 200:
        logger.error(f"Failed to issue certificate for device {device_id} {response.status_code} {response.text}")
        raise HTTPException(status_code=500, detail=response.text)

    cert_data = response.json()["data"]
    return {
        "certificate": cert_data["certificate"],
        "private_key": cert_data["private_key"],
        "issuing_ca": cert_data["issuing_ca"]
    }

    async with httpx.AsyncClient() as client:
        res = await client.post(f"{settings.device_service_url}/device/new", json=payload.model_dump())
        if res.status_code != 201:
            raise HTTPException(status_code=res.status_code, detail=res.text)
        return res.json()

