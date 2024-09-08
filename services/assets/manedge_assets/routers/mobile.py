from fastapi import APIRouter, HTTPException, Depends

from manedge_assets.config import settings
from manedge_assets.security import verify_token, valid_user

from fastapi.responses import FileResponse
import os
import hashlib

router = APIRouter(prefix="/manedge_mobile")

def generate_etag(file_path):
    with open(file_path, "rb") as f:
        return hashlib.md5(f.read()).hexdigest()

def safe_path(filename: str) -> str:
    full_path = os.path.abspath(os.path.join(settings.mobile_assets_dir, filename))
    if not full_path.startswith(settings.mobile_assets_dir):
        raise HTTPException(status_code=400, detail="Invalid file path")
    return full_path

@router.get("/icons/{filename}")
def get_icon(filename: str):
    file_path = safe_path(filename)
    etag = generate_etag(file_path)
    headers = {
        "ETag": etag,
        "Cache-Control": "public, max-age=86400"
    }
    return FileResponse(file_path, headers=headers)

@router.get("/all", response_model=list[str])
def get_all_icons():
    return [f'{settings.assets_service_external_url}/assets/static/{file_name}' for file_name in os.listdir(settings.mobile_assets_dir)]